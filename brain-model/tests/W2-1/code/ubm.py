"""UBM harness (frozen small/eeg encoder; PERM = weights permuted within each tensor, seed 7).

Follows the round 1 / R3 convention: arrays wrapped as MNE Raw with 10-20 names, robust-scaled per
window and channel to EEG-like volts, passed through universal_brain's own processor, token mean+SD.
"""
import numpy as np, mne, torch
import universal_brain as ub

CH_B = ["F3", "F4", "C3", "C4", "Pz"]
CH_A = ["Cz"]
_ENC, _PROC = {}, [None]
torch.set_num_threads(1)


def get_encoder(kind="real"):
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
    if _PROC[0] is None:
        _PROC[0] = ub.load_processor("small", device="eeg")
    return _PROC[0]


def robust_scale(win):
    med = np.median(win, axis=-1, keepdims=True)
    mad = np.median(np.abs(win - med), axis=-1, keepdims=True) + 1e-12
    return (win - med) / mad * 20e-6


def phase_randomise(win, rng):
    """Independent random phases per channel (keeps each channel's amplitude spectrum)."""
    F = np.fft.rfft(win, axis=-1)
    ph = rng.uniform(0, 2 * np.pi, F.shape)
    ph[..., 0] = 0
    if win.shape[-1] % 2 == 0:
        ph[..., -1] = 0
    return np.fft.irfft(np.abs(F) * np.exp(1j * ph), n=win.shape[-1], axis=-1)


def to_inputs(wins, sfreq, ch):
    n, c, t = wins.shape
    data = np.concatenate(list(wins), axis=-1)
    info = mne.create_info(list(ch[:c]), sfreq, "eeg")
    raw = mne.io.RawArray(data, info, verbose=False)
    raw.set_montage("standard_1020", verbose=False)
    starts = [i * t / sfreq for i in range(n)]
    return get_processor()(raw, starts=starts, duration=t / sfreq)


def embed(inputs, kind="real"):
    enc = get_encoder(kind)
    with torch.no_grad():
        tok = enc(**inputs)
    if isinstance(tok, (tuple, list)):
        tok = tok[0]
    tok = tok.float()
    return torch.cat([tok.mean(1), tok.std(1)], 1).numpy()


def env_windows(env):
    """env (5, 12000) at 200 Hz -> 7 windows of 8 s (2-58 s): (7, 5, 1600)."""
    return np.stack([env[:, 400 + 1600 * i: 400 + 1600 * (i + 1)] for i in range(7)]).astype(np.float64)
