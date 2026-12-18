"""W6 music-listening matching: shared helpers.
HAND per-channel block copied from W4/W5 common.py (CHECK home-turf lib.per_channel).
UBM encoder/PERM code follows W4 common.py (PERM = every tensor permuted, seed 7)."""
import copy, os, json, logging, warnings
import numpy as np
from scipy import signal, stats
warnings.filterwarnings("ignore")
logging.getLogger("neuralset").setLevel(logging.ERROR)
os.environ.setdefault("LOGURU_LEVEL", "ERROR")

DATA = "DATA_DIR/w6data/ds003774"
CACHE = "DATA_DIR/w6data/cache"
FS = 200.0
WIN, HOP = 8.0, 4.0
PERM_SEED = 7
NAMES32 = "Fp1 AF3 F7 F3 FC1 FC5 T7 C3 CP1 CP5 P7 P3 Pz PO3 O1 Oz O2 PO4 P4 P8 CP6 CP2 C4 T8 FC6 FC2 F4 F8 AF4 Fp2 Fz Cz".split()
FRONTO_TEMPORAL = "Fp1 Fp2 AF3 AF4 F7 F8 T7 T8 FC5 FC6 CP5 CP6 P7 P8".split()  # K3 removal set
BANDS = {"delta": (1, 4), "theta": (4, 8), "alpha": (8, 13), "sigma": (11, 16), "beta": (13, 30), "gamma": (30, 45)}
os.makedirs(CACHE, exist_ok=True)


def atomic_savez(path, **kw):
    tmp = path + ".tmp.npz"; np.savez(tmp, **kw); os.replace(tmp, path)


def atomic_json(path, obj):
    tmp = path + ".tmp"; json.dump(obj, open(tmp, "w"), indent=1, default=float); os.replace(tmp, path)


def gsn_pick32(raw):
    """Unique nearest GSN-HydroCel electrode (by direction) to each of 32 10-20 sites (Hungarian)."""
    import mne
    from scipy.optimize import linear_sum_assignment
    mont = mne.channels.make_standard_montage("standard_1020").get_positions()["ch_pos"]
    gsn = raw.get_montage().get_positions()["ch_pos"]
    G = np.array([gsn[c] for c in raw.ch_names]); G /= np.linalg.norm(G, axis=1, keepdims=True)
    P = np.array([mont[n] for n in NAMES32]); P /= np.linalg.norm(P, axis=1, keepdims=True)
    _, ci = linear_sum_assignment(-(P @ G.T))
    return [raw.ch_names[c] for c in ci]


# ---------------- UBM ----------------
_ENC, _PROC = {}, {}
def processor():
    if "p" not in _PROC:
        import universal_brain as ub
        _PROC["p"] = ub.load_processor("small", device="eeg")
    return _PROC["p"]


def encoder(size="base", perm=None):
    import torch, universal_brain as ub
    torch.set_num_threads(int(os.environ.get("UBM_THREADS", "4")))
    if (size, None) not in _ENC:
        _ENC[(size, None)] = ub.load_encoder(size, device="eeg", progress=False).eval()
    if (size, perm) not in _ENC:
        e = copy.deepcopy(_ENC[(size, None)]); g = torch.Generator().manual_seed(perm)
        with torch.no_grad():
            for p in e.parameters():
                flat = p.data.view(-1); p.data.copy_(flat[torch.randperm(flat.numel(), generator=g)].view_as(p))
        _ENC[(size, perm)] = e.eval()
    return _ENC[(size, perm)]


def ubm_embed(x, pos, size, perm=None, batch=16):
    """x (N,C,1600) -> dict: mean (N,D), t4 (N,4,D) channel-mean in 2-s groups, h1 (N,D) first-4-s mean."""
    import torch
    enc = encoder(size, perm); N, C = x.shape[:2]
    out = {"mean": [], "t4": [], "h1": []}
    with torch.no_grad():
        for i in range(0, N, batch):
            xb = torch.as_tensor(x[i:i + batch]); pb = torch.as_tensor(np.broadcast_to(pos, (len(xb),) + pos.shape).copy())
            t = enc(x=xb, channel_positions=pb).float()  # (n, C*16, D) channel-major
            n, T, D = t.shape; P = T // C
            t = t.reshape(n, C, P, D)
            out["mean"].append(t.mean((1, 2)).numpy())
            out["t4"].append(t.reshape(n, C, 4, P // 4, D).mean((1, 3)).numpy())
            out["h1"].append(t[:, :, : P // 2].mean((1, 2)).numpy())
    return {k: np.concatenate(v).astype(np.float32) for k, v in out.items()}


# ---------------- HAND ----------------
PER_CH = ([f"logpow_{b}" for b in BANDS] + [f"rel_{b}" for b in BANDS]
          + ["slope", "offset", "hj_act", "hj_mob", "hj_comp", "log_linelen", "spec_ent", "sef90", "paf", "skew", "kurt"])


def per_channel(x):
    """(N,C,T) uV at 200 Hz -> (N,C,23). Same as home-turf lib.per_channel."""
    x = np.asarray(x, np.float64); N, C, T = x.shape
    f, p = signal.welch(x, fs=FS, nperseg=int(2 * FS), axis=-1); df = f[1] - f[0]
    tot_m = (f >= 1) & (f <= 45); tot = p[..., tot_m].sum(-1) * df + 1e-20
    feats = []
    for lo, hi in BANDS.values():
        m = (f >= lo) & (f < hi); feats.append(np.log(p[..., m].sum(-1) * df + 1e-20))
    for lo, hi in BANDS.values():
        m = (f >= lo) & (f < hi); feats.append(np.log(p[..., m].sum(-1) * df / tot + 1e-12))
    m = (f >= 2) & (f <= 40); lf, lp = np.log10(f[m]), np.log10(p[..., m] + 1e-20)
    A = np.vstack([lf, np.ones_like(lf)]).T
    coef = np.linalg.lstsq(A, lp.reshape(-1, m.sum()).T, rcond=None)[0]
    feats += [coef[0].reshape(N, C), coef[1].reshape(N, C)]
    d1, d2 = np.diff(x, axis=-1), np.diff(x, n=2, axis=-1)
    v0, v1, v2 = x.var(-1) + 1e-20, d1.var(-1) + 1e-20, d2.var(-1) + 1e-20; mob = np.sqrt(v1 / v0)
    feats += [np.log(v0), mob, np.sqrt(v2 / v1) / mob, np.log(np.abs(d1).mean(-1) + 1e-12)]
    pn = p[..., tot_m] / (p[..., tot_m].sum(-1, keepdims=True) + 1e-20)
    feats.append(-(pn * np.log(pn + 1e-20)).sum(-1) / np.log(pn.shape[-1]))
    fsel = f[tot_m]; cum = np.cumsum(pn, -1)
    feats.append(fsel[np.minimum((cum < 0.9).sum(-1), len(fsel) - 1)])
    am = (f >= 7) & (f <= 14)
    feats.append((p[..., am] * f[am]).sum(-1) / (p[..., am].sum(-1) + 1e-20))
    feats += [stats.skew(x, axis=-1), stats.kurtosis(x, axis=-1)]
    return np.nan_to_num(np.stack(feats, -1)).astype(np.float32)


def emg_block(x):
    """(N,C,T) uV at 200 Hz -> (N,C,2) log power 30-45 Hz and 55-95 Hz (K3 muscle / audio-leak arm)."""
    f, p = signal.welch(np.asarray(x, np.float64), fs=FS, nperseg=int(FS), axis=-1)
    out = [np.log(p[..., (f >= lo) & (f < hi)].sum(-1) + 1e-20) for lo, hi in ((30, 45), (55, 95))]
    return np.stack(out, -1).astype(np.float32)


def bp(x, lo, hi, fs, order=4):
    b, a = signal.butter(order, [lo, hi], btype="band", fs=fs); return signal.filtfilt(b, a, x, axis=-1)


def zscore_by(X, groups):
    """Label-free z-score of rows within each group (all windows of the group)."""
    X = X.astype(np.float32).copy()
    for g in np.unique(groups):
        m = groups == g; mu = X[m].mean(0); sd = X[m].std(0) + 1e-6; X[m] = (X[m] - mu) / sd
    return X
