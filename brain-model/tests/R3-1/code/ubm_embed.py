"""Shared UBM embedding harness for R3-1: band-envelope arrays -> frozen UBM small/eeg features."""
import numpy as np, mne, torch
import universal_brain as ub

CH = ["F3", "F4", "C3", "C4", "Pz"]
_ENC = {}
_PROC = None

def get_encoder(kind="real"):
    """kind='real' (pretrained) or 'perm' (weights permuted within each tensor, seed 7)."""
    if kind not in _ENC:
        enc = ub.load_encoder("small", device="eeg", progress=False).eval()
        if kind == "perm":
            g = torch.Generator().manual_seed(7)
            with torch.no_grad():
                for p in enc.parameters():
                    flat = p.data.view(-1)
                    flat.copy_(flat[torch.randperm(flat.numel(), generator=g)])
        _ENC[kind] = enc
    return _ENC[kind]

def get_processor():
    global _PROC
    if _PROC is None:
        _PROC = ub.load_processor("small", device="eeg")
    return _PROC

def robust_scale(win):
    """per-window, per-channel robust scaling (median / MAD) -> EEG-like volts (20 uV MAD)."""
    med = np.median(win, axis=-1, keepdims=True)
    mad = np.median(np.abs(win - med), axis=-1, keepdims=True) + 1e-12
    return (win - med) / mad * 20e-6

def windows_to_x(wins, sfreq=200.0, ch=CH):
    """wins: (n, ch, 1600) already robust-scaled. Run each through the processor as one Raw
    (concatenated) and cut back out; returns x (n, ch, 1600)."""
    n, c, t = wins.shape
    data = np.concatenate(list(wins), axis=-1)
    info = mne.create_info(list(ch[:c]), sfreq, "eeg")
    raw = mne.io.RawArray(data, info, verbose=False)
    raw.set_montage("standard_1020", verbose=False)
    proc = get_processor()
    starts = [i * t / sfreq for i in range(n)]
    return proc(raw, starts=starts, duration=t / sfreq)

def embed(inputs, kind="real"):
    enc = get_encoder(kind)
    with torch.no_grad():
        tok = enc(**inputs)
    if isinstance(tok, (tuple, list)):
        tok = tok[0]
    tok = tok.float()
    # tokens (n, 16*ch, 384) -> mean and std over tokens -> 768-d
    return torch.cat([tok.mean(1), tok.std(1)], 1).numpy()
