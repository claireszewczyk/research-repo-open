import numpy as np
from scipy.signal import welch, detrend

BANDS = [(0.5, 4), (4, 8), (8, 12), (12, 16), (16, 30), (30, 45)]
FS = 500

def cut(x, starts, dur=2.0, fs=FS):
    n = int(round(dur * fs)); idx = np.round(np.asarray(starts) * fs).astype(int)
    return np.stack([x[:, i:i + n] for i in idx])

def prep(w):
    """per-window per-channel demean + linear detrend (pre-reg section 1)"""
    return detrend(w, axis=-1, type="linear")

def hand(w):
    """w: (n, ch, samples) prepped windows -> (n, ch*9) HAND features"""
    f, p = welch(w, fs=FS, nperseg=FS, axis=-1)
    feats = []
    for lo, hi in BANDS:
        m = (f >= lo) & (f < hi)
        feats.append(np.log10(p[..., m].mean(-1) + 1e-30))
    m = (f >= 2) & (f <= 40)
    lf, lp = np.log10(f[m]), np.log10(p[..., m] + 1e-30)
    lfc = lf - lf.mean()
    slope = ((lp - lp.mean(-1, keepdims=True)) * lfc).sum(-1) / (lfc ** 2).sum()
    feats.append(slope)
    feats.append(np.log10(np.abs(np.diff(w, axis=-1)).sum(-1) + 1e-30))
    feats.append(np.log10(np.ptp(w, axis=-1) + 1e-30))
    return np.concatenate(feats, axis=1)

def delta_power(w):
    f, p = welch(w, fs=FS, nperseg=FS, axis=-1)
    m = (f >= 0.5) & (f < 4)
    return np.log10(p[..., m].mean(-1) + 1e-30).mean(-1)

def ptp_ok(w, lim=500e-6):
    return np.ptp(w, axis=-1).max(-1) <= lim
