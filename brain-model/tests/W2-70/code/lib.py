"""Shared machinery for W2 #70 (chaos vs seizure). Reuses round-1 common.py logic (PERM, probe, bootstrap, Holm)."""
import copy
import logging
import os
import warnings

import numpy as np
from scipy import signal, stats

warnings.filterwarnings("ignore")
logging.getLogger("neuralset").setLevel(logging.ERROR)

DATA = "DATA_DIR/data"
WORK = f"{DATA}/work"
W2 = "DATA_DIR/w2"
FS = 200.0
os.makedirs(WORK, exist_ok=True)

_PROC, _ENC = {}, {}
T7_POS = np.array([-0.08416110277175903, -0.016018718481063843, -0.009345999918878078], np.float32)
CZ_POS = None  # filled lazily from the processor
DUMMY = ["Fp1", "Fp2", "F3", "F4", "C3", "C4", "P3", "P4", "O1", "O2", "F7", "F8"]


def processor():
    if "p" not in _PROC:
        import universal_brain as ub
        _PROC["p"] = ub.load_processor("small", device="eeg")
    return _PROC["p"]


def permuted(enc, seed):
    """Round-1 PERM control: every parameter tensor's entries randomly permuted."""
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
    torch.set_num_threads(4)
    if perm not in _ENC:
        if None not in _ENC:
            import universal_brain as ub
            _ENC[None] = ub.load_encoder("small", device="eeg", progress=False).eval()
        if perm is not None:
            _ENC[perm] = permuted(_ENC[None], perm).eval()
    return _ENC[perm]


def make_raw(data, names=None):
    import mne
    mne.set_log_level("ERROR")
    data = np.atleast_2d(np.asarray(data, np.float64))
    names = names or DUMMY[:len(data)]
    raw = mne.io.RawArray(data, mne.create_info(names, FS, "eeg"), verbose=False)
    raw.set_montage("standard_1020")
    return raw


def preprocess(raw, starts, duration=8.0):
    """Official UBM preprocessing -> x (W, C, 1600) float32 numpy."""
    out = processor()(raw, starts=[float(s) for s in starts], duration=duration)
    return out["x"].numpy().astype(np.float32)


def embed_single(x, perm=None, pos=T7_POS, batch=512):
    """x: (N, 1600) single-channel windows -> (N, 384) mean-pooled tokens, all at one position."""
    import torch
    enc = encoder(perm)
    out = []
    P = torch.tensor(np.broadcast_to(pos, (batch, 1, 3)).copy())
    with torch.no_grad():
        for i in range(0, len(x), batch):
            xb = torch.tensor(np.asarray(x[i:i + batch], np.float32)[:, None, :])
            tok = enc(x=xb, channel_positions=P[:len(xb)])
            out.append(tok.mean(1).float().numpy())
    return np.concatenate(out) if out else np.zeros((0, 384), np.float32)


# ---------------- surrogates ----------------
def ft_surrogate(x, rng):
    """Phase randomisation along last axis (keeps amplitude spectrum, Gaussianises)."""
    X = np.fft.rfft(x, axis=-1)
    ph = rng.uniform(0, 2 * np.pi, X.shape)
    ph[..., 0] = 0
    if x.shape[-1] % 2 == 0:
        ph[..., -1] = 0
    return np.fft.irfft(np.abs(X) * np.exp(1j * ph), n=x.shape[-1], axis=-1).astype(np.float32)


def iaaft(x, rng, n_iter=100):
    """IAAFT surrogate per row of x (N, T): keeps amplitude spectrum and amplitude distribution."""
    x = np.asarray(x, np.float64)
    amp = np.abs(np.fft.rfft(x, axis=-1))
    srt = np.sort(x, axis=-1)
    y = np.take_along_axis(x, np.argsort(rng.random(x.shape), axis=-1), axis=-1)  # random shuffle start
    for _ in range(n_iter):
        Y = np.fft.rfft(y, axis=-1)
        y = np.fft.irfft(amp * np.exp(1j * np.angle(Y)), n=x.shape[-1], axis=-1)
        rank = np.argsort(np.argsort(y, axis=-1), axis=-1)
        y = np.take_along_axis(srt, rank, axis=-1)
    return y.astype(np.float32)


def shuffle_surrogate(x, rng):
    return np.take_along_axis(x, np.argsort(rng.random(x.shape), axis=-1), axis=-1).astype(np.float32)


def powerlaw_noise(n, slope, rng, size=None):
    """Gaussian noise with PSD ∝ f^slope (slope negative for 1/f)."""
    shape = (size, n) if size else (n,)
    f = np.fft.rfftfreq(n, 1 / FS)
    f[0] = f[1]
    X = (rng.standard_normal(shape[:-1] + (len(f),)) + 1j * rng.standard_normal(shape[:-1] + (len(f),)))
    X *= f ** (slope / 2)
    X[..., 0] = 0
    return np.fft.irfft(X, n=n, axis=-1)


def fooof_slope(x):
    """1/f slope and offset: log-log linear fit of Welch PSD, 2-40 Hz. x (N, T) -> (N,), (N,)."""
    f, p = signal.welch(x, fs=FS, nperseg=400, axis=-1)
    m = (f >= 2) & (f <= 40)
    lf, lp = np.log10(f[m]), np.log10(p[..., m] + 1e-20)
    A = np.vstack([lf, np.ones_like(lf)]).T
    coef = np.linalg.lstsq(A, lp.T, rcond=None)[0]
    return coef[0], coef[1]


# ---------------- HAND ----------------
def _perm_entropy(x, m, tau):
    N, T = x.shape
    L = T - (m - 1) * tau
    emb = np.stack([x[:, i * tau:i * tau + L] for i in range(m)], -1)  # (N, L, m)
    pat = np.argsort(emb, axis=-1)
    code = (pat * (m ** np.arange(m))).sum(-1)
    H = np.zeros(N)
    for i in range(N):
        _, c = np.unique(code[i], return_counts=True)
        p = c / c.sum()
        H[i] = -(p * np.log(p)).sum() / np.log(float(np.prod(np.arange(1, m + 1))))
    return H


def _acf(x, maxlag):
    x = x - x.mean(-1, keepdims=True)
    n = x.shape[-1]
    F = np.fft.rfft(x, n=2 * n, axis=-1)
    ac = np.fft.irfft(F * np.conj(F), axis=-1)[..., :maxlag + 1]
    return ac / (ac[..., :1] + 1e-20)


HAND_NAMES = (["log_linelen", "hj_activity", "hj_mobility", "hj_complexity", "acf_decay_s", "acf_zero_s",
               "acf_10ms", "acf_25ms", "acf_50ms", "acf_100ms", "pe3", "pe4", "pe5", "pe4_t2", "pe4_t4"]
              + [f"rel_{b}" for b in ["delta", "theta", "alpha", "beta", "lgamma", "hgamma"]]
              + ["log_totpow", "slope", "offset", "sef90", "spec_entropy", "skew", "kurt", "zcr",
                 "trev1", "trev5", "maxabs_iqr"])


def hand_features(x):
    """x: (N, 1600) preprocessed single-channel windows -> (N, 33) expert features."""
    x = np.asarray(x, np.float64)
    N, T = x.shape
    d1, d2 = np.diff(x, axis=-1), np.diff(x, n=2, axis=-1)
    v0, v1, v2 = x.var(-1) + 1e-20, d1.var(-1) + 1e-20, d2.var(-1) + 1e-20
    mob = np.sqrt(v1 / v0)
    comp = np.sqrt(v2 / v1) / mob
    ac = _acf(x, 200)
    below = ac < 1 / np.e
    decay = np.where(below.any(-1), below.argmax(-1), 200) / FS
    zc = ac <= 0
    zero = np.where(zc.any(-1), zc.argmax(-1), 200) / FS
    f, p = signal.welch(x, fs=FS, nperseg=400, axis=-1)
    tot = p[:, (f >= 0.5) & (f <= 90)].sum(-1) + 1e-20
    bands = [(0.5, 4), (4, 8), (8, 13), (13, 30), (30, 50), (50, 90)]
    rel = [np.log(p[:, (f >= lo) & (f < hi)].sum(-1) / tot + 1e-12) for lo, hi in bands]
    slope, off = fooof_slope(x)
    pn = p[:, (f >= 0.5) & (f <= 90)] / tot[:, None]
    cum = np.cumsum(pn, -1)
    fsel = f[(f >= 0.5) & (f <= 90)]
    sef = fsel[np.minimum((cum < 0.9).sum(-1), len(fsel) - 1)]
    sent = -(pn * np.log(pn + 1e-20)).sum(-1) / np.log(pn.shape[-1])
    sd = np.sqrt(v0)

    def trev(t):
        dd = x[:, t:] - x[:, :-t]
        return (dd ** 3).mean(-1) / ((dd ** 2).mean(-1) ** 1.5 + 1e-20)
    iqr = np.subtract(*np.percentile(x, [75, 25], axis=-1)) + 1e-12
    feats = [np.log(np.abs(d1).mean(-1) + 1e-12), np.log(v0), mob, comp, decay, zero,
             ac[:, 2], ac[:, 5], ac[:, 10], ac[:, 20],
             _perm_entropy(x, 3, 1), _perm_entropy(x, 4, 1), _perm_entropy(x, 5, 1),
             _perm_entropy(x, 4, 2), _perm_entropy(x, 4, 4)] + rel + [
        np.log(tot), slope, off, sef, sent, stats.skew(x, axis=-1), stats.kurtosis(x, axis=-1),
        (np.diff(np.sign(x - x.mean(-1, keepdims=True)), axis=-1) != 0).mean(-1),
        trev(1), trev(5), np.abs(x - np.median(x, -1, keepdims=True)).max(-1) / iqr]
    return np.nan_to_num(np.stack(feats, -1)).astype(np.float32)


# ---------------- probes and stats ----------------
def make_probe(C=None, groups_cv=5, seed=0):
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    return make_pipeline(StandardScaler(), LogisticRegression(class_weight="balanced", max_iter=3000,
                                                              C=1.0 if C is None else C))


def choose_C(X, y, g, grid=(1e-3, 1e-2, 1e-1, 1, 10), seed=0):
    """Inner GroupKFold over patients, AUC."""
    from sklearn.metrics import roc_auc_score
    from sklearn.model_selection import GroupKFold
    best, bestC = -1, 1.0
    for C in grid:
        s = np.zeros(len(y))
        for tr, te in GroupKFold(min(5, len(np.unique(g)))).split(X, y, g):
            s[te] = make_probe(C).fit(X[tr], y[tr]).decision_function(X[te])
        a = roc_auc_score(y, s)
        if a > best:
            best, bestC = a, C
    return bestC


def auc(y, s):
    from sklearn.metrics import roc_auc_score
    return float(roc_auc_score(y, s))


def cluster_bootstrap_diff(y, s_a, s_b, groups, n=2000, seed=0):
    rng = np.random.default_rng(seed)
    groups = np.asarray(groups)
    ug = np.unique(groups)
    idx = {g: np.where(groups == g)[0] for g in ug}
    obs = auc(y, s_a) - auc(y, s_b)
    d = []
    for _ in range(n):
        ii = np.concatenate([idx[g] for g in rng.choice(ug, len(ug), replace=True)])
        if len(np.unique(y[ii])) < 2:
            continue
        d.append(auc(y[ii], s_a[ii]) - auc(y[ii], s_b[ii]))
    d = np.array(d)
    return dict(diff=obs, ci95=[float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))],
                p_one_sided=float((d <= 0).mean()))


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
