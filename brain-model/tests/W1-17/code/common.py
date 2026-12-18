"""Shared machinery for the three pre-registered experiments (see docs/04_preregistration.md)."""
import copy
import logging
import os
import warnings

import mne
import numpy as np
import torch
from scipy import signal, stats
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GridSearchCV, StratifiedKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

warnings.filterwarnings("ignore")
mne.set_log_level("ERROR")
logging.getLogger("neuralset").setLevel(logging.ERROR)
torch.set_num_threads(int(os.environ.get("UBM_THREADS", 4)))

from universal_brain import load_encoder, load_processor  # noqa: E402

CACHE = os.environ.get("UBM_CACHE", "DATA_DIR/data/cache")
os.makedirs(CACHE, exist_ok=True)
_PROC = {}
_ENC = {}


def processor(size="small"):
    if size not in _PROC:
        _PROC[size] = load_processor(size, device="eeg")
    return _PROC[size]


def permuted(enc, seed):
    """Same architecture, every parameter tensor's entries randomly permuted (PERM control)."""
    e = copy.deepcopy(enc)
    g = torch.Generator().manual_seed(seed)
    with torch.no_grad():
        for p in e.parameters():
            flat = p.data.view(-1)
            p.data.copy_(flat[torch.randperm(flat.numel(), generator=g)].view_as(p))
    return e


def encoder(size="small", perm=None):
    key = (size, perm)
    if key not in _ENC:
        base = _ENC.get((size, None)) or load_encoder(size, device="eeg", progress=False).eval()
        _ENC[(size, None)] = base
        _ENC[key] = base if perm is None else permuted(base, perm).eval()
    return _ENC[key]


def make_raw(data, sfreq, ch_names):
    """data: (channels, samples) in arbitrary units -> MNE RawArray typed as EEG with 10-20 montage."""
    raw = mne.io.RawArray(np.asarray(data, dtype=np.float64), mne.create_info(list(ch_names), sfreq, "eeg"))
    raw.set_montage("standard_1020")
    return raw


def preprocess(raw, starts, duration=8.0, size="small"):
    """Official UBM preprocessing; returns dict(x=(W,C,1600), channel_positions=(W,C,3))."""
    return processor(size)(raw, starts=list(starts), duration=duration)


@torch.no_grad()
def embed(inputs, size="small", perm=None, batch=64, cache_key=None):
    if cache_key:
        path = f"{CACHE}/emb_{cache_key}_{size}_{perm}.npy"
        if os.path.exists(path):
            return np.load(path)
        out = embed(inputs, size, perm, batch)
        np.save(path, out)
        return out
    enc = encoder(size, perm)
    out = []
    for i in range(0, len(inputs["x"]), batch):
        tok = enc(x=inputs["x"][i:i + batch], channel_positions=inputs["channel_positions"][i:i + batch])
        out.append(tok.mean(dim=1).float().numpy())
    return np.concatenate(out)


def hand_features(x, sfreq=200.0):
    """x: (W, C, T) preprocessed windows -> (W, 9) channel-averaged handcrafted features."""
    x = np.asarray(x, dtype=np.float64)
    f, p = signal.welch(x, fs=sfreq, nperseg=min(400, x.shape[-1]), axis=-1)
    bands = [(0.5, 4), (4, 8), (8, 13), (13, 30), (30, 75)]
    tot = p[..., (f >= 0.5) & (f <= 75)].sum(-1) + 1e-12
    feats = [np.log(p[..., (f >= lo) & (f < hi)].sum(-1) / tot + 1e-12) for lo, hi in bands]
    feats += [np.log(x.var(-1) + 1e-12), np.log(np.abs(np.diff(x, axis=-1)).mean(-1) + 1e-12),
              stats.skew(x, axis=-1), stats.kurtosis(x, axis=-1)]
    return np.nan_to_num(np.stack(feats, -1).mean(1))


def make_probe(seed=0):
    return GridSearchCV(
        make_pipeline(StandardScaler(), LogisticRegression(class_weight="balanced", max_iter=2000)),
        {"logisticregression__C": [1e-3, 1e-2, 1e-1, 1, 10, 100]},
        cv=StratifiedKFold(5, shuffle=True, random_state=seed), scoring="roc_auc_ovr", n_jobs=4)


def auc(y, s):
    """Binary: s is P(class 1). Multiclass: s is (n, K) probabilities, macro one-vs-rest."""
    y = np.asarray(y)
    if s.ndim == 1:
        return roc_auc_score(y, s)
    return roc_auc_score(y, s, multi_class="ovr", average="macro", labels=np.arange(s.shape[1]))


def fit_predict(Xtr, ytr, Xte, seed=0):
    m = make_probe(seed).fit(Xtr, ytr)
    p = m.predict_proba(Xte)
    return p[:, 1] if p.shape[1] == 2 else p


def cluster_bootstrap_diff(y, s_a, s_b, groups, n=2000, seed=0):
    """AUC(a) - AUC(b), resampling groups with replacement. Returns (diff, ci_lo, ci_hi, one-sided p for diff<=0)."""
    rng = np.random.default_rng(seed)
    groups = np.asarray(groups)
    ug = np.unique(groups)
    idx = {g: np.where(groups == g)[0] for g in ug}
    obs = auc(y, s_a) - auc(y, s_b)
    d = []
    for _ in range(n):
        ii = np.concatenate([idx[g] for g in rng.choice(ug, len(ug), replace=True)])
        if len(np.unique(y[ii])) < len(np.unique(y)):
            continue
        d.append(auc(y[ii], s_a[ii]) - auc(y[ii], s_b[ii]))
    d = np.array(d)
    return obs, np.percentile(d, 2.5), np.percentile(d, 97.5), float((d <= 0).mean())


def holm(pvals):
    p = np.asarray(pvals, float)
    order = np.argsort(p)
    adj = np.empty_like(p)
    running = 0
    for rank, i in enumerate(order):
        running = max(running, (len(p) - rank) * p[i])
        adj[i] = min(1.0, running)
    return adj
