"""Shared machinery for #89 (hypnosis reads as N1?). Adapted from round 1 code/common.py:
same official UBM processor, mean-token embedding, PERM (permuted weights), HAND features, probe."""
import copy, logging, os, warnings
import numpy as np
warnings.filterwarnings("ignore")
import mne, torch
from scipy import signal, stats
mne.set_log_level("ERROR")
logging.getLogger("neuralset").setLevel(logging.ERROR)
torch.set_num_threads(int(os.environ.get("UBM_THREADS", "4")))

CH = ["F3", "F4", "C3", "C4", "O1", "O2"]   # the 6 scalp channels shared by BOAS, ds004572, ds006437
WIN = 8.0                                     # seconds per window (UBM small default; round 1/2)
STAGES = ["W", "N1", "N2", "N3", "R"]
_PROC, _ENC = {}, {}

def processor(size="small"):
    from universal_brain import load_processor
    if size not in _PROC:
        _PROC[size] = load_processor(size, device="eeg")
    return _PROC[size]

def permuted(enc, seed):
    """PERM control: same architecture, every parameter tensor's entries randomly permuted."""
    e = copy.deepcopy(enc)
    g = torch.Generator().manual_seed(seed)
    with torch.no_grad():
        for p in e.parameters():
            flat = p.data.view(-1)
            p.data.copy_(flat[torch.randperm(flat.numel(), generator=g)].view_as(p))
    return e.eval()

def encoder(size="small", perm=None):
    from universal_brain import load_encoder
    if (size, None) not in _ENC:
        _ENC[(size, None)] = load_encoder(size, device="eeg", progress=False).eval()
    if (size, perm) not in _ENC:
        _ENC[(size, perm)] = permuted(_ENC[(size, None)], perm)
    return _ENC[(size, perm)]

def car(data):
    """Common average over the 6 shared channels: makes mastoid-, FCz- and average-referenced data equivalent."""
    return data - data.mean(0, keepdims=True)

def make_raw(data_uV, sfreq, ch_names=CH):
    raw = mne.io.RawArray(np.asarray(data_uV, dtype=np.float64) * 1e-6, mne.create_info(list(ch_names), sfreq, "eeg"))
    raw.set_montage("standard_1020")
    return raw

def preprocess(raw, starts, size="small"):
    """Official UBM preprocessing -> dict(x=(W,C,1600) at 200 Hz, channel_positions=(W,C,3))."""
    return processor(size)(raw, starts=list(starts), duration=WIN)

@torch.no_grad()
def embed(inputs, size="small", perm=None, batch=64):
    enc = encoder(size, perm)
    out = []
    for i in range(0, len(inputs["x"]), batch):
        tok = enc(x=inputs["x"][i:i + batch], channel_positions=inputs["channel_positions"][i:i + batch])
        out.append(tok.mean(dim=1).float().numpy())
    return np.concatenate(out) if out else np.zeros((0, 0), np.float32)

def hand_features(x, sfreq=200.0):
    """Round-1 HAND (9 features, channel-averaged) + sleep-specific band ratios
    (theta/alpha, (delta+theta)/(alpha+beta), occipital alpha, spindle-sigma). x: (W,C,T) preprocessed."""
    x = np.asarray(x, dtype=np.float64)
    f, p = signal.welch(x, fs=sfreq, nperseg=min(400, x.shape[-1]), axis=-1)
    def bp(lo, hi): return p[..., (f >= lo) & (f < hi)].sum(-1) + 1e-12
    tot = bp(0.5, 75)
    bands = [(0.5, 4), (4, 8), (8, 13), (13, 30), (30, 75)]
    feats = [np.log(bp(lo, hi) / tot) for lo, hi in bands]
    feats += [np.log(x.var(-1) + 1e-12), np.log(np.abs(np.diff(x, axis=-1)).mean(-1) + 1e-12),
              stats.skew(x, axis=-1), stats.kurtosis(x, axis=-1)]
    base = np.nan_to_num(np.stack(feats, -1).mean(1))                       # (W, 9)
    d, t, a, b, s = bp(0.5, 4), bp(4, 8), bp(8, 13), bp(13, 30), bp(11, 16)
    extra = np.stack([np.log(t / a).mean(1), np.log((d + t) / (a + b)).mean(1),
                      np.log(a[:, 4:6] / tot[:, 4:6]).mean(1), np.log(s / tot).mean(1)], -1)
    return np.nan_to_num(np.concatenate([base, extra], 1)).astype(np.float32)   # (W, 13)

def theta_alpha(x, sfreq=200.0):
    """Single pre-registered HAND scalar: log theta/alpha power, channel-averaged."""
    f, p = signal.welch(np.asarray(x, np.float64), fs=sfreq, nperseg=400, axis=-1)
    t = p[..., (f >= 4) & (f < 8)].sum(-1); a = p[..., (f >= 8) & (f < 13)].sum(-1)
    return np.log((t + 1e-12) / (a + 1e-12)).mean(1)

def atomic_save(path, **arrs):
    tmp = path + ".tmp.npz"
    np.savez(tmp, **arrs)
    os.replace(tmp, path)
