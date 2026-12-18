"""Shared machinery for the home-turf scorecard: UBM/PERM embedding, HAND features, models, stats."""
import copy
import logging
import os
import warnings

import numpy as np
from scipy import signal, stats

warnings.filterwarnings("ignore")
logging.getLogger("neuralset").setLevel(logging.ERROR)
os.environ.setdefault("LOGURU_LEVEL", "ERROR")

DATA = "DATA_DIR/data"
WORK = f"{DATA}/work_check"
ROOT = "DATA_DIR/check"
FS = 200.0
os.makedirs(WORK, exist_ok=True)

TEN20 = ["Fp1", "Fp2", "F7", "F3", "Fz", "F4", "F8", "T7", "C3", "Cz", "C4", "T8",
         "P7", "P3", "Pz", "P4", "P8", "O1", "O2"]
MI_CH = ["FC5", "FC3", "FC1", "FCz", "FC2", "FC4", "FC6", "C5", "C3", "C1", "Cz", "C2", "C4", "C6",
         "CP5", "CP3", "CP1", "CPz", "CP2", "CP4", "CP6"]
SLEEP_CH = ["F3", "F4", "C3", "C4", "O1", "O2"]
HOMOLOGOUS = [("F3", "F4"), ("C3", "C4"), ("P3", "P4"), ("O1", "O2"), ("F7", "F8"), ("T7", "T8"),
              ("P7", "P8"), ("FC3", "FC4"), ("CP3", "CP4")]
BANDS = {"delta": (1, 4), "theta": (4, 8), "alpha": (8, 13), "sigma": (11, 16), "beta": (13, 30), "gamma": (30, 45)}
COH_BANDS = ["delta", "theta", "alpha", "beta", "gamma"]
T7_POS = np.array([-0.08416110277175903, -0.016018718481063843, -0.009345999918878078], np.float32)

_PROC, _ENC = {}, {}


# ---------------- UBM ----------------
def processor():
    if "p" not in _PROC:
        import universal_brain as ub
        _PROC["p"] = ub.load_processor("small", device="eeg")
    return _PROC["p"]


def permuted(enc, seed):
    """PERM control (round 1): every parameter tensor's entries randomly permuted."""
    import torch
    e = copy.deepcopy(enc)
    g = torch.Generator().manual_seed(seed)
    with torch.no_grad():
        for p in e.parameters():
            flat = p.data.view(-1)
            p.data.copy_(flat[torch.randperm(flat.numel(), generator=g)].view_as(p))
    return e


def encoder(perm=None):
    import torch
    torch.set_num_threads(int(os.environ.get("NTHREADS", "4")))
    if perm not in _ENC:
        if None not in _ENC:
            import universal_brain as ub
            _ENC[None] = ub.load_encoder("small", device="eeg", progress=False).eval()
        if perm is not None:
            _ENC[perm] = permuted(_ENC[None], perm).eval()
    return _ENC[perm]


def ubm_inputs(raw, starts, duration):
    """Official UBM preprocessing of an mne Raw -> x (W, C, T) float32, pos (C, 3)."""
    out = processor()(raw, starts=[float(s) for s in starts], duration=duration)
    return out["x"].numpy().astype(np.float32), out["channel_positions"][0].numpy().astype(np.float32)


def embed(x, pos, perm=None, batch=32):
    """x (N, C, T) processor windows, pos (C, 3) -> (N, 384) mean over all tokens."""
    import torch
    enc = encoder(perm)
    out = []
    with torch.no_grad():
        for i in range(0, len(x), batch):
            xb = torch.tensor(np.asarray(x[i:i + batch], np.float32))
            pb = torch.tensor(np.broadcast_to(pos, (len(xb),) + pos.shape).copy())
            out.append(enc(x=xb, channel_positions=pb).mean(1).float().numpy())
    return np.concatenate(out) if out else np.zeros((0, 384), np.float32)


def embed_single(x, perm=None, pos=T7_POS, batch=256):
    """x (N, T) single-channel windows -> (N, 384), all at one position (as in W2 #70)."""
    return embed(np.asarray(x)[:, None, :], np.asarray(pos, np.float32)[None, :], perm, batch)


# ---------------- signal prep for HAND ----------------
def hand_signal(raw):
    """µV, 0.5 Hz high-pass, 50+60 Hz notch, 200 Hz. Returns (C, T) float64."""
    r = raw.copy().load_data()
    r.filter(0.5, None, verbose=False)
    r.notch_filter([50.0, 60.0], verbose=False) if r.info["sfreq"] > 125 else None
    r.resample(FS, verbose=False)
    return r.get_data() * 1e6


def cut(sig, starts, duration):
    n = int(round(duration * FS))
    idx = [int(round(s * FS)) for s in starts]
    return np.stack([sig[:, i:i + n] for i in idx])


# ---------------- HAND ----------------
PER_CH = ([f"logpow_{b}" for b in BANDS] + [f"rel_{b}" for b in BANDS]
          + ["slope", "offset", "hj_act", "hj_mob", "hj_comp", "log_linelen", "spec_ent", "sef90", "paf",
             "skew", "kurt"])


def per_channel(x):
    """x (N, C, T) µV -> (N, C, len(PER_CH))."""
    x = np.asarray(x, np.float64)
    N, C, T = x.shape
    nper = min(int(2 * FS), T)
    f, p = signal.welch(x, fs=FS, nperseg=nper, axis=-1)
    df = f[1] - f[0]
    tot_m = (f >= 1) & (f <= 45)
    tot = p[..., tot_m].sum(-1) * df + 1e-20
    feats = []
    for lo, hi in BANDS.values():
        m = (f >= lo) & (f < hi)
        bp = p[..., m].sum(-1) * df + 1e-20
        feats.append(np.log(bp))
    for lo, hi in BANDS.values():
        m = (f >= lo) & (f < hi)
        feats.append(np.log(p[..., m].sum(-1) * df / tot + 1e-12))
    m = (f >= 2) & (f <= 40)
    lf, lp = np.log10(f[m]), np.log10(p[..., m] + 1e-20)
    A = np.vstack([lf, np.ones_like(lf)]).T
    coef = np.linalg.lstsq(A, lp.reshape(-1, m.sum()).T, rcond=None)[0]
    feats += [coef[0].reshape(N, C), coef[1].reshape(N, C)]
    d1, d2 = np.diff(x, axis=-1), np.diff(x, n=2, axis=-1)
    v0, v1, v2 = x.var(-1) + 1e-20, d1.var(-1) + 1e-20, d2.var(-1) + 1e-20
    mob = np.sqrt(v1 / v0)
    feats += [np.log(v0), mob, np.sqrt(v2 / v1) / mob, np.log(np.abs(d1).mean(-1) + 1e-12)]
    pn = p[..., tot_m] / (p[..., tot_m].sum(-1, keepdims=True) + 1e-20)
    feats.append(-(pn * np.log(pn + 1e-20)).sum(-1) / np.log(pn.shape[-1]))
    fsel = f[tot_m]
    cum = np.cumsum(pn, -1)
    feats.append(fsel[np.minimum((cum < 0.9).sum(-1), len(fsel) - 1)])
    am = (f >= 7) & (f <= 14)
    feats.append((p[..., am] * f[am]).sum(-1) / (p[..., am].sum(-1) + 1e-20))
    feats += [stats.skew(x, axis=-1), stats.kurtosis(x, axis=-1)]
    return np.nan_to_num(np.stack(feats, -1)).astype(np.float32)


def coherence(x, ch_names, pairs_all=True):
    """Magnitude-squared coherence per band: mean over all pairs + listed homologous pairs.
    x (N, C, T) -> (N, F), names."""
    x = np.asarray(x, np.float64)
    N, C, T = x.shape
    nper = min(int(2 * FS), T // 2 if T >= 2 * FS else T)
    nper = max(nper, int(FS // 2))
    f, _, S = _csd_all(x, nper)
    idx = {c: i for i, c in enumerate(ch_names)}
    out, names = [], []
    iu = np.triu_indices(C, 1)
    for b in COH_BANDS:
        lo, hi = BANDS[b]
        m = (f >= lo) & (f < hi)
        Sb = S[..., m].mean(-1)  # (N, C, C) complex
        P = np.real(np.einsum("nii->ni", Sb))
        coh = np.abs(Sb) ** 2 / (P[:, :, None] * P[:, None, :] + 1e-30)
        if pairs_all and C > 1:
            out.append(coh[:, iu[0], iu[1]].mean(-1)); names.append(f"coh_all_{b}")
        for a, c in HOMOLOGOUS:
            if a in idx and c in idx:
                out.append(coh[:, idx[a], idx[c]]); names.append(f"coh_{a}{c}_{b}")
    return np.stack(out, -1).astype(np.float32), names


def _csd_all(x, nper):
    """Welch cross-spectral matrices: (N, C, C, F)."""
    step = nper // 2
    win = signal.get_window("hann", nper)
    N, C, T = x.shape
    segs = [x[..., s:s + nper] for s in range(0, T - nper + 1, step)]
    acc = None
    for s in segs:
        s = signal.detrend(s, axis=-1) * win
        F = np.fft.rfft(s, axis=-1)  # (N, C, F)
        cs = np.einsum("nif,njf->nijf", F, np.conj(F))
        acc = cs if acc is None else acc + cs
    f = np.fft.rfftfreq(nper, 1 / FS)
    return f, None, acc / max(len(segs), 1)


def hand_general(x, ch_names):
    """Standard lab feature set: per-channel block flattened + coherence. x (N, C, T) µV."""
    pc = per_channel(x)
    coh, cn = coherence(x, ch_names)
    names = [f"{c}_{n}" for c in ch_names for n in PER_CH] + cn
    return np.concatenate([pc.reshape(len(x), -1), coh], 1), names


def hand_ieeg(x):
    """iEEG, arbitrary channels: per-channel features aggregated by mean, SD, max + all-pair coherence."""
    pc = per_channel(x)
    coh, cn = coherence(x, [f"c{i}" for i in range(x.shape[1])])
    agg = np.concatenate([pc.mean(1), pc.std(1), pc.max(1)], 1)
    names = [f"{a}_{n}" for a in ("mean", "sd", "max") for n in PER_CH] + cn
    return np.concatenate([agg, coh], 1), names


def band_cov(x, lo, hi):
    """Per-trial spatial covariance of band-passed x (N, C, T) -> (N, C, C)."""
    b, a = signal.butter(4, [lo, hi], btype="band", fs=FS)
    y = signal.filtfilt(b, a, x, axis=-1)
    y = y - y.mean(-1, keepdims=True)
    return np.einsum("nct,ndt->ncd", y, y) / y.shape[-1]


# ---------------- models ----------------
GRID_C = [1e-3, 1e-2, 1e-1, 1, 10, 100]
GRID_HGB = [dict(learning_rate=lr, max_leaf_nodes=ml, l2_regularization=l2)
            for lr in (0.05, 0.1) for ml in (15, 31) for l2 in (0.0, 1.0)]


def make_lin(kind, c):
    from sklearn.linear_model import LogisticRegression, Ridge
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    if kind == "reg":
        return make_pipeline(StandardScaler(), Ridge(alpha=1.0 / c))
    return make_pipeline(StandardScaler(), LogisticRegression(C=c, class_weight="balanced", max_iter=3000))


def make_hgb(kind, prm, seed=0):
    from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
    kw = dict(max_iter=300, early_stopping=True, validation_fraction=0.1, n_iter_no_change=20, random_state=seed, **prm)
    if kind == "reg":
        return HistGradientBoostingRegressor(**kw)
    return HistGradientBoostingClassifier(class_weight="balanced", **kw)


def predict(model, X, kind):
    if kind == "reg":
        return model.predict(X)
    p = model.predict_proba(X)
    return p[:, 1] if p.shape[1] == 2 else p


def score(y, s, kind, metric):
    from sklearn.metrics import cohen_kappa_score, mean_absolute_error, roc_auc_score, r2_score
    if metric == "auc":
        return float(roc_auc_score(y, s))
    if metric == "kappa":
        return float(cohen_kappa_score(y, np.argmax(s, 1)))
    if metric == "mae":
        return float(-mean_absolute_error(y, s))  # higher = better
    if metric == "r2":
        return float(r2_score(y, s))
    raise ValueError(metric)


def group_folds(g, k, seed=0):
    from sklearn.model_selection import GroupKFold
    ug = np.unique(g)
    k = min(k, len(ug))
    rng = np.random.default_rng(seed)
    perm = {u: i for i, u in enumerate(rng.permutation(ug))}
    gi = np.array([perm[u] for u in g])
    return list(GroupKFold(k).split(np.zeros(len(g)), groups=gi))


def fit_tuned(X, y, g, kind, metric, family, inner_k=3, transform=None):
    """Tune on inner GroupKFold over training groups, refit on all. Returns (model, param).
    transform: optional callable(Xtr, ytr) -> (fn applied to X) for fold-internal features (CSP)."""
    folds = group_folds(g, inner_k, seed=1)
    grid = GRID_C if family == "lin" else GRID_HGB
    best, bp = -np.inf, grid[0]
    for prm in grid:
        sc = np.zeros(len(y)) if kind == "reg" or metric != "kappa" else np.zeros((len(y), len(np.unique(y))))
        for tr, te in folds:
            Xtr, Xte = X[tr], X[te]
            if transform is not None:
                fn = transform(tr)
                Xtr, Xte = fn(tr), fn(te)
            m = make_lin(kind, prm) if family == "lin" else make_hgb(kind, prm)
            m.fit(Xtr, y[tr])
            sc[te] = predict(m, Xte, kind)
        s = score(y, sc, kind, metric)
        if s > best:
            best, bp = s, prm
    return bp


def holm(pvals):
    p = np.asarray(pvals, float)
    order = np.argsort(p)
    adj = np.empty_like(p)
    running = 0
    for rank, i in enumerate(order):
        running = max(running, (len(p) - rank) * p[i])
        adj[i] = min(1.0, running)
    return adj


def atomic_savez(path, **kw):
    tmp = path + ".tmp.npz"
    np.savez(tmp, **kw)
    os.replace(tmp, path)
