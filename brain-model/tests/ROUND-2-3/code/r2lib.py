"""Shared machinery for round 2 (see docs/04_preregistration.md).
PERM, HAND, holm and the probe setup are reused from round 1's code/common.py, adapted for group-wise CV and zero-shot use."""
import copy, logging, os, warnings
import mne, numpy as np, torch
from scipy import signal, stats
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GridSearchCV, GroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

warnings.filterwarnings("ignore"); mne.set_log_level("ERROR")
for n in ("neuralset", "universal_brain"): logging.getLogger(n).setLevel(logging.ERROR)
torch.set_num_threads(4)
from universal_brain import load_encoder, load_processor  # noqa: E402

DATA = os.environ.get("DATA", "DATA_DIR/data")
WORK = os.environ.get("WORK", "DATA_DIR/data/work"); os.makedirs(WORK, exist_ok=True)
CH = "Fp1"
CGRID = [1e-3, 1e-2, 1e-1, 1, 10, 100]
_P, _E = {}, {}


def processor(size="small"):
    if size not in _P: _P[size] = load_processor(size, device="eeg")
    return _P[size]


def permuted(enc, seed):
    """PERM control (round 1): every parameter tensor's entries randomly permuted."""
    e = copy.deepcopy(enc); g = torch.Generator().manual_seed(seed)
    with torch.no_grad():
        for p in e.parameters():
            f = p.data.view(-1); p.data.copy_(f[torch.randperm(f.numel(), generator=g)].view_as(p))
    return e.eval()


def encoder(size="small", perm=None):
    k = (size, perm)
    if k not in _E:
        base = _E.get((size, None)) or load_encoder(size, device="eeg", progress=False).eval()
        _E[(size, None)] = base
        _E[k] = base if perm is None else permuted(base, perm)
    return _E[k]


def preprocess_1ch(sig, sfreq, starts, ch=CH):
    """One channel -> official UBM preprocessing. Returns x (W,1,1600) float32 and positions (W,1,3)."""
    raw = mne.io.RawArray(np.asarray(sig, np.float64)[None], mne.create_info([ch], float(sfreq), "eeg"))
    raw.set_montage("standard_1020")
    out = processor()(raw, starts=[float(s) for s in starts], duration=8.0)
    return out["x"].numpy().astype(np.float32), out["channel_positions"].numpy().astype(np.float32)


@torch.no_grad()
def embed(x, pos, size="small", perm=None, batch=128):
    enc = encoder(size, perm); out = []
    for i in range(0, len(x), batch):
        tok = enc(x=torch.from_numpy(x[i:i + batch]), channel_positions=torch.from_numpy(pos[i:i + batch]))
        out.append(tok.mean(dim=1).float().numpy())
    return np.concatenate(out) if out else np.zeros((0, 1))


def hand_features(x, sfreq=200.0):
    """Round-1 HAND: 5 log relative band powers, log var, line length, skew, kurtosis, averaged over channels."""
    x = np.asarray(x, np.float64)
    f, p = signal.welch(x, fs=sfreq, nperseg=min(400, x.shape[-1]), axis=-1)
    bands = [(0.5, 4), (4, 8), (8, 13), (13, 30), (30, 75)]
    tot = p[..., (f >= 0.5) & (f <= 75)].sum(-1) + 1e-12
    feats = [np.log(p[..., (f >= lo) & (f < hi)].sum(-1) / tot + 1e-12) for lo, hi in bands]
    feats += [np.log(x.var(-1) + 1e-12), np.log(np.abs(np.diff(x, axis=-1)).mean(-1) + 1e-12),
              stats.skew(x, axis=-1), stats.kurtosis(x, axis=-1)]
    return np.nan_to_num(np.stack(feats, -1).mean(1))


def phase_randomise(x, seed=0):
    """Same amplitude spectrum per window and channel, random phases (K3)."""
    rng = np.random.default_rng(seed)
    F = np.fft.rfft(x, axis=-1)
    ph = rng.uniform(0, 2 * np.pi, F.shape)
    ph[..., 0] = np.angle(F[..., 0])
    if x.shape[-1] % 2 == 0: ph[..., -1] = np.angle(F[..., -1])
    return np.fft.irfft(np.abs(F) * np.exp(1j * ph), n=x.shape[-1], axis=-1).astype(np.float32)


def probe(C=None):
    lr = LogisticRegression(class_weight="balanced", max_iter=3000)
    pipe = make_pipeline(StandardScaler(), lr)
    if C is not None:
        pipe.set_params(logisticregression__C=C); return pipe
    return pipe


def fit_probe(X, y, groups):
    """C chosen by GroupKFold(5) over human subjects (macro OvR AUC), then refit on all humans."""
    gs = GridSearchCV(probe(), {"logisticregression__C": CGRID}, cv=GroupKFold(5), scoring="roc_auc_ovr", n_jobs=4)
    gs.fit(X, y, groups=groups)
    return gs.best_estimator_, gs.best_params_["logisticregression__C"]


def per_animal_auc(y, s, groups, pos, neg, min_n=10):
    """Mean over animals of AUC(pos vs neg); returns (mean, dict animal->auc)."""
    res = {}
    for g in np.unique(groups):
        m = (groups == g) & np.isin(y, [pos, neg])
        yy = (y[m] == pos).astype(int)
        if yy.sum() >= min_n and (1 - yy).sum() >= min_n:
            res[g] = roc_auc_score(yy, s[m])
    return (float(np.mean(list(res.values()))) if res else float("nan")), res


def boot_diff(a, b, n=2000, seed=0):
    """Paired bootstrap over animals of mean(a) - mean(b). a, b: dicts animal->auc (b may be scalar 0.5)."""
    rng = np.random.default_rng(seed)
    keys = sorted(a) if isinstance(b, float) else sorted(set(a) & set(b))
    A = np.array([a[k] for k in keys]); B = np.full(len(keys), b) if isinstance(b, float) else np.array([b[k] for k in keys])
    d = A - B; obs = float(d.mean())
    bs = np.array([d[rng.integers(0, len(d), len(d))].mean() for _ in range(n)])
    p = max(float((bs <= 0).mean()), 1.0 / n)
    return dict(diff=obs, ci=[float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))], p=p, n_animals=len(d))


def holm(pvals):
    p = np.asarray(pvals, float); order = np.argsort(p); adj = np.empty_like(p); run = 0
    for r, i in enumerate(order):
        run = max(run, (len(p) - r) * p[i]); adj[i] = min(1.0, run)
    return adj
