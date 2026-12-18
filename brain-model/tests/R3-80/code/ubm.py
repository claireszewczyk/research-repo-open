"""UBM / PERM embedding of continuous 5-channel 500 Hz arrays at given window starts."""
import numpy as np, torch, mne
import universal_brain as ub

MONT = ["F3", "F4", "C3", "C4", "O1"]
_proc = None
_enc = {}

def processor():
    global _proc
    if _proc is None:
        _proc = ub.load_processor("small", device="eeg")
    return _proc

def encoder(kind="UBM"):
    if kind not in _enc:
        e = ub.load_encoder("small", device="eeg", progress=False)
        e.eval()
        if kind == "PERM":
            g = torch.Generator().manual_seed(7)
            with torch.no_grad():
                for p in e.parameters():
                    flat = p.data.view(-1)
                    flat.copy_(flat[torch.randperm(flat.numel(), generator=g)])
        _enc[kind] = e
    return _enc[kind]

def to_raw(x, fs=500.0):
    info = mne.create_info(MONT, fs, "eeg")
    raw = mne.io.RawArray(x.astype(np.float64), info, verbose="ERROR")
    raw.set_montage("standard_1020", verbose="ERROR")
    return raw

def inputs(x, starts, dur=2.0):
    return processor()(to_raw(x), list(map(float, starts)), dur)

@torch.no_grad()
def embed(inp, kinds=("UBM", "PERM"), bs=64):
    out = {}
    n = inp["x"].shape[0]
    for k in kinds:
        e = encoder(k); feats = []
        for i in range(0, n, bs):
            sub = {kk: v[i:i + bs] for kk, v in inp.items()}
            t = e(**sub)
            if isinstance(t, (tuple, list)): t = t[0]
            if isinstance(t, dict): t = t.get("tokens", next(iter(t.values())))
            feats.append(t.float().mean(1).numpy())
        out[k] = np.concatenate(feats)
    return out
