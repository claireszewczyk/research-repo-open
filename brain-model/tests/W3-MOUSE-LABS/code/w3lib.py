"""W3 mouse sleep across labs: shared machinery.
PERM (every parameter tensor's entries permuted, seed 7), processor/encoder loading and Holm are reused from
round 1 code/common.py and round 2 code/r2lib.py. HAND is a new expert rodent sleep-scoring set (see preregistration)."""
import copy, logging, os, warnings
import numpy as np
from scipy import signal, stats

warnings.filterwarnings("ignore")
for n in ("neuralset", "universal_brain", "vector_quantize_pytorch"): logging.getLogger(n).setLevel(logging.ERROR)

DATA = os.environ.get("DATA", "DATA_DIR/data")
WORK = os.environ.get("WORK", "DATA_DIR/data/w3work"); os.makedirs(WORK, exist_ok=True)
POS_PRIMARY = "Cz"                      # pre-registered declared position for the mouse/rat EEG channel
POS_EMG = "Iz"                          # pre-registered declared position for the EMG channel (secondary readout only)
SWEEP = ["Fp1", "Fz", "Cz", "Pz", "Oz", "C3", "T7", "O1"]  # round 3 audit positions
PERM_SEED = 7
_P, _E = {}, {}


def _torch():
    import torch
    torch.set_num_threads(int(os.environ.get("NTHREADS", "4")))
    return torch


def processor(size="small"):
    if size not in _P:
        from universal_brain import load_processor
        _P[size] = load_processor(size, device="eeg")
    return _P[size]


def permuted(enc, seed):
    """PERM control (round 1): every parameter tensor's entries randomly permuted within the tensor."""
    torch = _torch()
    e = copy.deepcopy(enc); g = torch.Generator().manual_seed(seed)
    with torch.no_grad():
        for p in e.parameters():
            f = p.data.view(-1); p.data.copy_(f[torch.randperm(f.numel(), generator=g)].view_as(p))
    return e.eval()


def encoder(size="small", perm=None):
    k = (size, perm)
    if k not in _E:
        from universal_brain import load_encoder
        base = _E.get((size, None)) or load_encoder(size, device="eeg", progress=False).eval()
        _E[(size, None)] = base
        _E[k] = base if perm is None else permuted(base, perm)
    return _E[k]


def preprocess(sigs, sfreq, starts, chs):
    """One real recording (all its samples) -> official UBM preprocessing (scaling is per recording).
    sigs: (C, T) volts. Returns x (W, C, 1600) float32 and positions (W, C, 3)."""
    import mne
    mne.set_log_level("ERROR")
    raw = mne.io.RawArray(np.asarray(sigs, np.float64), mne.create_info(list(chs), float(sfreq), "eeg"))
    raw.set_montage("standard_1020")
    out = processor()(raw, starts=[float(s) for s in starts], duration=8.0)
    return out["x"].numpy().astype(np.float32), out["channel_positions"].numpy().astype(np.float32)


def posvec(chs, n):
    """Declared 3-D positions for channel names chs, repeated for n windows (positions only; signal unchanged)."""
    import mne
    mont = mne.channels.make_standard_montage("standard_1020").get_positions()["ch_pos"]
    # use the processor once to get its exact coordinate convention
    rng = np.random.default_rng(1)
    _, p = preprocess(rng.standard_normal((len(chs), 128 * 40)) * 1e-5, 128, [0.0], chs)
    return np.repeat(p[:1], n, 0)


def embed(x, pos, perm=None, batch=256, per_channel=False):
    """Token-mean readout (primary). per_channel=True: per-channel token means concatenated (secondary)."""
    torch = _torch()
    enc = encoder("small", perm); out = []
    with torch.no_grad():
        for i in range(0, len(x), batch):
            tok = enc(x=torch.from_numpy(x[i:i + batch]), channel_positions=torch.from_numpy(pos[i:i + batch]))
            if per_channel:
                C = x.shape[1]; B, T, D = tok.shape
                out.append(tok.reshape(B, C, T // C, D).mean(2).reshape(B, C * D).float().numpy())
            else:
                out.append(tok.mean(dim=1).float().numpy())
    return np.concatenate(out)


# ---------------- HAND: expert rodent sleep-scoring features ----------------
BANDS = {"delta": (0.5, 4), "theta": (5, 9), "sigma": (9, 15), "beta": (15, 30), "gamma": (30, 45)}
HAND_EEG_NAMES = ([f"eeg_logabs_{b}" for b in BANDS] + [f"eeg_logrel_{b}" for b in BANDS] +
                  ["eeg_log_theta_delta", "eeg_log_total", "eeg_sef95", "eeg_sef50", "eeg_spec_entropy",
                   "eeg_theta_peak_hz", "eeg_log_linelength", "eeg_log_var", "eeg_skew", "eeg_kurt"])
HAND_EMG_NAMES = ["emg_log_rms", "emg_log_hi_power", "emg_log_hi_lo_ratio"]


def _spec(x, sf):
    f, p = signal.welch(x, fs=sf, nperseg=int(2 * sf), axis=-1)  # 2-s segments, 0.5 Hz resolution
    return f, p


def hand_eeg(x, sf):
    """x: (W, T) EEG in microvolts."""
    x = np.asarray(x, np.float64)
    f, p = _spec(x, sf)
    tot_m = (f >= 0.5) & (f <= 45)
    tot = p[:, tot_m].sum(1) + 1e-12
    bp = {b: p[:, (f >= lo) & (f < hi)].sum(1) + 1e-12 for b, (lo, hi) in BANDS.items()}
    feats = [np.log(bp[b]) for b in BANDS] + [np.log(bp[b] / tot) for b in BANDS]
    feats += [np.log(bp["theta"] / bp["delta"]), np.log(tot)]
    cs = np.cumsum(p[:, tot_m], 1) / tot[:, None]; ff = f[tot_m]
    feats += [ff[np.argmax(cs >= 0.95, 1)], ff[np.argmax(cs >= 0.5, 1)]]
    pn = p[:, tot_m] / tot[:, None]
    feats += [-(pn * np.log(pn + 1e-12)).sum(1) / np.log(pn.shape[1])]
    tm = (f >= 4) & (f <= 10); feats += [f[tm][np.argmax(p[:, tm], 1)]]
    feats += [np.log(np.abs(np.diff(x, axis=1)).mean(1) + 1e-12), np.log(x.var(1) + 1e-12),
              stats.skew(x, axis=1), stats.kurtosis(x, axis=1)]
    return np.nan_to_num(np.stack(feats, 1))


def hand_emg(x, sf):
    x = np.asarray(x, np.float64); x = x - x.mean(1, keepdims=True)
    f, p = _spec(x, sf)
    hi = p[:, (f >= 10) & (f <= 45)].sum(1) + 1e-12; lo = p[:, (f >= 0.5) & (f < 10)].sum(1) + 1e-12
    return np.nan_to_num(np.stack([np.log(np.sqrt((x ** 2).mean(1)) + 1e-12), np.log(hi), np.log(hi / lo)], 1))


def zscore_by(F, rec):
    """Per-recording z-score (label-free; uses only that recording's own sampled windows)."""
    Z = np.zeros_like(F)
    for r in np.unique(rec):
        m = rec == r; mu = F[m].mean(0); sd = F[m].std(0) + 1e-9
        Z[m] = (F[m] - mu) / sd
    return Z


def holm(pvals):
    p = np.asarray(pvals, float); order = np.argsort(p); adj = np.empty_like(p); run = 0
    for r, i in enumerate(order):
        run = max(run, (len(p) - r) * p[i]); adj[i] = min(1.0, run)
    return adj
