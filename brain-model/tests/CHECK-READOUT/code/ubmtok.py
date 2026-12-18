"""Shared CHECK helpers: encoders (small/base, PERM), token extraction to fp16 memmaps, pooled readouts."""
import copy, os, logging, warnings
import numpy as np
warnings.filterwarnings("ignore")
logging.getLogger("neuralset").setLevel(logging.ERROR)
_ENC = {}

def encoder(size="small", perm=None):
    import torch, universal_brain as ub
    torch.set_num_threads(int(os.environ.get("UBM_THREADS", "4")))
    if (size, None) not in _ENC:
        _ENC[(size, None)] = ub.load_encoder(size, device="eeg", progress=False).eval()
    if (size, perm) not in _ENC:
        e = copy.deepcopy(_ENC[(size, None)]); g = torch.Generator().manual_seed(perm)
        with torch.no_grad():   # same PERM control as round 1 / all past runs
            for p in e.parameters():
                flat = p.data.view(-1); p.data.copy_(flat[torch.randperm(flat.numel(), generator=g)].view_as(p))
        _ENC[(size, perm)] = e.eval()
    return _ENC[(size, perm)]

def tokens_to_memmap(x, pos, path, size="small", perm=None, batch=64):
    """x (N,C,T) float, pos (N,C,3) -> fp16 .npy memmap of tokens (N, C*P, D). Atomic, skip if exists."""
    import torch
    if os.path.exists(path):
        return np.load(path, mmap_mode="r")
    enc = encoder(size, perm); N = len(x)
    with torch.no_grad():
        t0 = enc(x=torch.as_tensor(np.asarray(x[:1], np.float32)), channel_positions=torch.as_tensor(np.asarray(pos[:1], np.float32)))
    tmp = path + ".tmp.npy"
    mm = np.lib.format.open_memmap(tmp, mode="w+", dtype=np.float16, shape=(N,) + tuple(t0.shape[1:]))
    with torch.no_grad():
        for i in range(0, N, batch):
            tok = enc(x=torch.as_tensor(np.asarray(x[i:i + batch], np.float32)),
                      channel_positions=torch.as_tensor(np.asarray(pos[i:i + batch], np.float32)))
            mm[i:i + len(tok)] = tok.float().numpy().astype(np.float16)
    mm.flush(); del mm; os.replace(tmp, path)
    return np.load(path, mmap_mode="r")

def pooled(tok, n_ch, chunk=2048):
    """tok (N, C*P, D) fp16 memmap -> dict of float32 pooled readouts: mean, std, max, chmean (C*D)."""
    N, T, D = tok.shape; P = T // n_ch
    out = {k: [] for k in ("mean", "std", "max", "chmean")}
    for i in range(0, N, chunk):
        t = np.asarray(tok[i:i + chunk], np.float32)
        out["mean"].append(t.mean(1)); out["std"].append(t.std(1)); out["max"].append(t.max(1))
        out["chmean"].append(t.reshape(len(t), n_ch, P, D).mean(2).reshape(len(t), -1))
    return {k: np.concatenate(v) for k, v in out.items()}

def atomic_savez(path, **kw):
    tmp = path + ".tmp.npz"; np.savez(tmp, **kw); os.replace(tmp, path)
