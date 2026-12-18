"""Transparent re-implementation of universal_brain's EEG processor (small/eeg), with each step switchable.
Official order (neuralset MneRaw._preprocess_raw + _get_timed_array):
  pick eeg -> notch 50,60 (+harmonics < Nyquist, <=300) zero-phase FIR -> band-pass FIR 0.1-75 Hz
  -> resample to 200 Hz (only if sfreq != 200) -> sklearn RobustScaler fit on the WHOLE recording per channel
  -> store float16 -> cut windows -> clamp +-20.
Config knobs: notch, hp (0.1 or None), lp (75 or None), scaler ('robust_rec','robust_win','none','fixed'),
clamp (20 or None), f16 (True/False)."""
import numpy as np, mne, warnings
from sklearn.preprocessing import RobustScaler
warnings.filterwarnings("ignore"); mne.set_log_level("ERROR")

DEFAULT = dict(notch=True, hp=0.1, lp=75.0, scaler="robust_rec", clamp=20.0, f16=True)

def _notch_freqs(sf):
    out = []
    for f in (50.0, 60.0):
        for h in np.arange(f, min(sf / 2, 301), f):
            if h * 1.0025 + 0.5 < sf / 2: out.append(float(h))
    return out

def filter_rec(data, sf, cfg):
    """data (ch, T) one continuous recording -> filtered, resampled to 200 Hz (ch, T')."""
    info = mne.create_info(data.shape[0], sf, "eeg")
    raw = mne.io.RawArray(np.asarray(data, np.float64), info, verbose=False)
    if cfg.get("notch", True):
        nf = _notch_freqs(sf)
        if nf: raw.notch_filter(nf, picks="all", phase="zero", filter_length="auto", verbose=False)
    lo, hi = cfg.get("hp", 0.1), cfg.get("lp", 75.0)
    if hi is not None and hi >= sf / 2: hi = None
    if lo is not None or hi is not None:
        raw.filter(lo, hi, picks="all", verbose=False)
    if sf != 200.0:
        raw.resample(200.0, verbose=False)
    return raw.get_data()

def fixed_stats(data, sf, cfg):
    """Dataset-level per-channel median and IQR of the filtered, resampled input (variant V4)."""
    d = filter_rec(data, sf, cfg)
    q = np.percentile(d, [25, 50, 75], axis=1)
    return q[1][:, None], (q[2] - q[0] + 1e-12)[:, None]

def scale_and_cut(d, starts, n, cfg, fixed=None):
    sc = cfg.get("scaler", "robust_rec")
    if sc == "robust_rec":
        d = RobustScaler().fit_transform(d.T).T
    elif sc == "fixed":            # dataset-level centre/scale given in `fixed` (ch,1),(ch,1)
        d = (d - fixed[0]) / fixed[1]
    if cfg.get("f16", True):
        d = d.astype(np.float16).astype(np.float32)
    W = np.stack([d[:, s:s + n] for s in starts]).astype(np.float32)
    if sc == "robust_win":
        med = np.median(W, -1, keepdims=True); q = np.percentile(W, [25, 75], axis=-1)
        W = (W - med) / (q[1] - q[0] + 1e-12)[..., None]
    if cfg.get("clamp", 20.0) is not None:
        W = np.clip(W, -cfg["clamp"], cfg["clamp"])
    return W

VARIANTS = {"V0": {}, "V1": {"notch": False}, "V2": {"hp": None}, "V3": {"scaler": "robust_win"},
            "V4": {"scaler": "fixed"}, "V5": {"clamp": None},
            "V6": {"notch": False, "hp": None, "scaler": "fixed", "clamp": None}}

def process(wins, sf, variant, harness="cat"):
    cfg = VARIANTS[variant]
    return process_concat(wins, sf, cfg) if harness == "cat" else process_isolated(wins, sf, cfg)

def process_concat(wins, sf=200.0, cfg=None, chunk=300, seed=7, fixed=None):
    """Past-run harness (orca/reef): label-blind random order, chunks of `chunk` windows concatenated
    into one recording, processed, cut back out. wins (N, ch, T) at sf."""
    cfg = {**DEFAULT, **(cfg or {})}
    N, C, T = wins.shape
    if cfg["scaler"] == "fixed" and fixed is None:
        fixed = fixed_stats(np.concatenate(list(wins), -1), sf, cfg)
    order = np.random.default_rng(seed).permutation(N)
    bounds = list(range(0, N, chunk))
    if len(bounds) > 1 and N - bounds[-1] < 20: bounds = bounds[:-1]
    bounds.append(N)
    n200 = int(round(T * 200.0 / sf))
    out = np.empty((N, C, n200), np.float32)
    for a, b in zip(bounds[:-1], bounds[1:]):
        idx = order[a:b]
        d = filter_rec(np.concatenate(list(wins[idx]), -1), sf, cfg)
        out[idx] = scale_and_cut(d, [i * n200 for i in range(b - a)], n200, cfg, fixed)
    return out

def process_isolated(wins, sf=200.0, cfg=None, pad_s=16.0, fixed=None):
    """Battery harness: each window alone, mirror-padded pad_s each side, processed, centre cut."""
    cfg = {**DEFAULT, **(cfg or {})}
    N, C, T = wins.shape
    if cfg["scaler"] == "fixed" and fixed is None:
        fixed = fixed_stats(np.concatenate(list(wins), -1), sf, cfg)
    p = int(round(pad_s * sf)); n200 = int(round(T * 200.0 / sf)); p200 = int(round(pad_s * 200))
    out = np.empty((N, C, n200), np.float32)
    for i in range(N):
        d = filter_rec(np.pad(wins[i], ((0, 0), (p, p)), mode="symmetric"), sf, cfg)
        out[i] = scale_and_cut(d, [p200], n200, cfg, fixed)[0]
    return out

_POS = {}
def positions(ch_names):
    key = tuple(ch_names)
    if key not in _POS:
        import universal_brain as ub
        proc = ub.load_processor("small", device="eeg")
        raw = mne.io.RawArray(np.random.default_rng(0).standard_normal((len(ch_names), 200 * 40)) * 1e-5,
                              mne.create_info(list(ch_names), 200.0, "eeg"), verbose=False)
        raw.set_montage("standard_1020", verbose=False)
        _POS[key] = proc(raw, starts=[0.0], duration=2.0)["channel_positions"][0].numpy()
    return _POS[key]

_ENC = {}
def encoder(perm=None):
    import torch, copy, universal_brain as ub
    if None not in _ENC:
        _ENC[None] = ub.load_encoder("small", device="eeg", progress=False).eval()
    if perm not in _ENC:
        e = copy.deepcopy(_ENC[None]); g = torch.Generator().manual_seed(perm)
        with torch.no_grad():
            for p in e.parameters():
                flat = p.data.view(-1); p.data.copy_(flat[torch.randperm(flat.numel(), generator=g)].view_as(p))
        _ENC[perm] = e.eval()
    return _ENC[perm]

def embed(X, ch_names, perm=None, batch=128, stats="meanstd"):
    """X (N, ch, T) processed. Token-mean (+std) pooled features."""
    import torch
    enc = encoder(perm); pos = torch.from_numpy(positions(ch_names)).float()
    out = []
    with torch.no_grad():
        for i in range(0, len(X), batch):
            xb = torch.from_numpy(np.ascontiguousarray(X[i:i + batch])).float()
            tok = enc(x=xb, channel_positions=pos.expand(len(xb), -1, -1)).float()
            f = tok.mean(1) if stats == "mean" else torch.cat([tok.mean(1), tok.std(1)], 1)
            out.append(f.numpy())
    return np.concatenate(out)
