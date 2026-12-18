"""ftlib: light fine-tuning helpers for UBM (W5 light fine-tuning sleep).
Strategy: the frozen part of the encoder (tokenizer + blocks 0..K-1) is run once per window and its output
tokens are cached; training then runs only blocks K..L-1 + final RMSNorm + mean-pool + linear head.
This is mathematically identical to fine-tuning the last L-K blocks with the rest frozen (no dropout in UBM)."""
import math
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F


def transformer_of(enc):
    return enc.model.encoder


class Capture:
    """Forward pre-hook on the Transformer: captures its (B, n, D) input and mask."""
    def __init__(self, tr):
        self.x = None
        self.h = tr.register_forward_pre_hook(self.hook, with_kwargs=True)

    def hook(self, mod, args, kwargs):
        x = args[0] if args else kwargs["x"]
        m = args[1] if len(args) > 1 else kwargs.get("mask")
        self.x, self.mask = x.detach(), (None if m is None else m.detach())

    def remove(self):
        self.h.remove()


def _meta(tr, B, n, device):
    from torchtitan.models.attention import VarlenMetadata
    from torchtitan.models.llama3.model import model as llama
    valid = torch.ones(B, n, dtype=torch.bool, device=device)
    index = valid.flatten().nonzero().squeeze(1)
    cu = F.pad(valid.sum(1).cumsum(0), (1, 0)).to(torch.int32)
    meta = VarlenMetadata(cu, cu, n, n)
    positions = (index % n)[None]
    freqs_cis = None
    if tr.pos_embed == "rotary":
        hd = tr.args.dim // tr.args.n_heads
        freqs_cis = llama.precompute_freqs_cis(hd, n, tr.args.rope_theta).to(device)
    return meta, positions, freqs_cis


def run_layers(tr, x, lo, hi, add_pos=True):
    """x (B, n, D) Transformer input (lo == 0) or hidden after layer lo-1 -> hidden after layer hi-1 (B,n,D).
    Assumes no padding mask (all tokens valid), which holds for our fixed 4-channel 8-s windows."""
    B, n, D = x.shape
    meta, positions, freqs_cis = _meta(tr, B, n, x.device)
    t = x.reshape(1, B * n, D)
    if lo == 0 and add_pos and tr.pos_embed == "sinusoidal":
        freqs = torch.arange(0, D, 2, device=x.device) * -math.log(1e4) / D
        ang = positions[0, :, None] * freqs.exp()
        t = t + torch.stack([ang.sin(), ang.cos()], -1).flatten(1)[:, :D].to(t.dtype)
    keys = list(tr.layers.keys())
    for k in keys[lo:hi]:
        t = tr.layers[k](t, freqs_cis, meta, positions)
    return t.reshape(B, n, D)


def final_norm(tr, h):
    return tr.norm(h)


@torch.no_grad()
def cache_hidden(enc, x, pos, K, batch=32):
    """Raw processor windows x (N,C,T) -> transformer input tokens -> hidden after block K-1 (N, n, D) fp16,
    plus the frozen full-encoder output token mean (N, D) for the frozen-probe arm."""
    tr = transformer_of(enc)
    L = len(tr.layers)
    hid, fm = [], []
    for i in range(0, len(x), batch):
        xb = torch.as_tensor(np.asarray(x[i:i + batch], np.float32))
        pb = torch.as_tensor(np.broadcast_to(pos, (len(xb),) + pos.shape).copy())
        cap = Capture(tr)
        y = enc(x=xb, channel_positions=pb).float()
        cap.remove()
        assert cap.mask is None or bool(cap.mask.all())
        h = run_layers(tr, cap.x.float(), 0, K)
        # sanity: running the tail on the cached hidden must reproduce the encoder's tokens
        if i == 0:
            full = final_norm(tr, run_layers(tr, h, K, L))
            full = full[:, :y.shape[1]]  # register tokens are appended at the end and dropped by the encoder
            err = (full - y).abs().max().item() if full.shape == y.shape else float("nan")
            assert full.shape == y.shape and err < 1e-3 * (y.abs().max().item() + 1), (full.shape, y.shape, err)
        hid.append(h.half().numpy()); fm.append(y.mean(1).numpy())
    return np.concatenate(hid), np.concatenate(fm)


class Tail(nn.Module):
    """Unfrozen top blocks (copied from an encoder) + final RMSNorm + mean pool + linear head."""
    def __init__(self, enc, K, n_out=5):
        super().__init__()
        import copy
        tr = transformer_of(enc)
        self.tr = copy.deepcopy(tr)
        keys = list(self.tr.layers.keys())
        self.K, self.L = K, len(keys)
        rt = enc.model.register_tokens
        self.n_reg = 0 if rt is None else int(rt.shape[0])
        for k in keys[:K]:  # drop frozen layers from the copy (they live in the cache)
            del self.tr.layers[k]
        self.keys = keys[K:]
        D = self.tr.args.dim
        self.head = nn.Linear(D, n_out)

    def features(self, h):
        B, n, D = h.shape
        meta, positions, freqs_cis = _meta(self.tr, B, n, h.device)
        t = h.reshape(1, B * n, D)
        for k in self.keys:
            t = self.tr.layers[k](t, freqs_cis, meta, positions)
        t = self.tr.norm(t).reshape(B, n, D)
        return t[:, :n - self.n_reg].mean(1)  # mean over data tokens; trailing register tokens excluded

    def forward(self, h):
        return self.head(self.features(h))


class SmallCNN(nn.Module):
    """Scratch twin: 1-D CNN on the same processor windows (C=4, 1600 samples @200 Hz), width chosen so trainable
    params match the fine-tuned tail."""
    def __init__(self, width, n_in=4, n_out=5):
        super().__init__()
        w = width
        def blk(i, o, k, s):
            return nn.Sequential(nn.Conv1d(i, o, k, s, k // 2), nn.GroupNorm(8, o), nn.GELU())
        self.net = nn.Sequential(blk(n_in, w, 9, 5), blk(w, w, 7, 4), blk(w, w, 5, 2), blk(w, w, 3, 2),
                                 blk(w, w, 3, 2), blk(w, w, 3, 1))
        self.head = nn.Linear(2 * w, n_out)

    def features(self, x):
        z = self.net(x)
        return torch.cat([z.mean(-1), z.amax(-1)], 1)

    def forward(self, x):
        return self.head(self.features(x))


def n_params(m):
    return sum(p.numel() for p in m.parameters() if p.requires_grad)
