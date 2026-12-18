"""Shared helpers for R3-61: encoder loading (real + PERM), MNE wrapping, robust scaling,
token-mean features and HAND features. CPU only."""
import os
import warnings

import numpy as np
import torch
import mne

warnings.filterwarnings("ignore")
mne.set_log_level("ERROR")
torch.set_num_threads(int(os.environ.get("UB_THREADS", "1")))

ELECTRODES = ["C3", "C4", "F3", "F4", "O1", "O2"]  # L, fixed by prereg rule + D1
SCALE_V = 20e-6

_ENC = {}


def load(kind="real"):
    """kind: 'real' or 'perm' (every parameter tensor permuted in place, torch seed 7)."""
    import universal_brain as ub
    if "proc" not in _ENC:
        _ENC["proc"] = ub.load_processor("small", device="eeg")
    if kind not in _ENC:
        enc = ub.load_encoder("small", device="eeg", progress=False)
        enc.eval()
        if kind == "perm":
            g = torch.Generator().manual_seed(7)
            with torch.no_grad():
                for _, p in sorted(enc.named_parameters(), key=lambda kv: kv[0]):
                    flat = p.data.reshape(-1)
                    idx = torch.randperm(flat.numel(), generator=g)
                    p.data.copy_(flat[idx].reshape(p.shape))
        _ENC[kind] = enc
    return _ENC["proc"], _ENC[kind]


def robust_scale(x, axis=-1):
    """(x - median) / (1.4826 MAD) * 20 uV, per row."""
    med = np.nanmedian(x, axis=axis, keepdims=True)
    mad = np.nanmedian(np.abs(x - med), axis=axis, keepdims=True) * 1.4826
    mad[~np.isfinite(mad) | (mad == 0)] = 1.0
    return (x - med) / mad * SCALE_V


def make_raw(data, ch_names, sfreq):
    info = mne.create_info(list(ch_names), float(sfreq), ch_types="eeg")
    raw = mne.io.RawArray(np.asarray(data, dtype=np.float64), info, verbose=False)
    raw.set_montage("standard_1020", on_missing="ignore", verbose=False)
    return raw


def process(raw, starts, duration=8.0):
    proc, _ = load("real")
    return proc(raw, starts=list(map(float, starts)), duration=duration)


@torch.no_grad()
def token_mean(inputs, kind="real", batch=64):
    _, enc = load(kind)
    out = []
    n = inputs["x"].shape[0]
    for i in range(0, n, batch):
        sub = {k: v[i:i + batch] for k, v in inputs.items()}
        tok = enc(**sub)
        if isinstance(tok, (tuple, list)):
            tok = tok[0]
        if isinstance(tok, dict):
            tok = tok.get("tokens", next(iter(tok.values())))
        out.append(tok.float().mean(dim=1).cpu().numpy())
    return np.concatenate(out, 0)


def hand_features(x, sfreq=200.0):
    """x: (windows, channels, samples) processed signal. Returns (windows, 10), channel-averaged."""
    from scipy.signal import welch
    x = np.asarray(x, dtype=np.float64)
    f, pxx = welch(x, fs=sfreq, nperseg=int(2 * sfreq), axis=-1)
    bands = [(0.5, 4), (4, 8), (8, 12), (12, 15), (15, 30)]
    feats = []
    for lo, hi in bands:
        m = (f >= lo) & (f < hi)
        feats.append(np.log(pxx[..., m].mean(-1) + 1e-30))
    m = (f >= 1) & (f <= 30)
    lf, lp = np.log(f[m]), np.log(pxx[..., m] + 1e-30)
    lfc = lf - lf.mean()
    slope = ((lp - lp.mean(-1, keepdims=True)) * lfc).sum(-1) / (lfc ** 2).sum()
    feats.append(slope)
    var = x.var(-1)
    feats.append(np.log(var + 1e-30))
    feats.append(np.log(np.abs(np.diff(x, axis=-1)).sum(-1) + 1e-30))
    d1 = np.diff(x, axis=-1)
    d2 = np.diff(d1, axis=-1)
    mob = np.sqrt(d1.var(-1) / (var + 1e-30))
    comp = np.sqrt(d2.var(-1) / (d1.var(-1) + 1e-30)) / (mob + 1e-30)
    feats += [mob, comp]
    F = np.stack(feats, -1)  # (w, ch, 10)
    return F.mean(1)


def embed_all(raw, starts, duration=8.0):
    """Returns dict with real/perm token means and HAND features for windows at starts."""
    inp = process(raw, starts, duration)
    res = {"real": token_mean(inp, "real"), "perm": token_mean(inp, "perm"),
           "hand": hand_features(inp["x"].numpy())}
    return res


def atomic_save_npz(path, **arrs):
    tmp = path + ".tmp.npz"
    np.savez(tmp, **arrs)
    os.replace(tmp, path)
