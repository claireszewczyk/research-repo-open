"""Generic (model-free) features used for D_in / D_proc and leak checks."""
import numpy as np
from scipy import signal, stats

def generic(X):
    """X (N, C, T') at 200 Hz -> generic feature matrix."""
    X = np.asarray(X, np.float64); N_, C, Tn = X.shape
    f, p = signal.welch(X, fs=200, nperseg=min(256, Tn), axis=-1)
    nb = p.shape[-1]; edges = np.linspace(0, nb, 34).astype(int)
    pb = np.stack([p[..., a:b].mean(-1) for a, b in zip(edges[:-1], edges[1:])], -1)
    lp = np.log(pb + 1e-20)
    if C > 1:
        spec = lp.mean(1); chan = np.concatenate([X.mean(-1), X.std(-1)], 1); xs = X.mean(1)
    else:
        spec = lp[:, 0]; chan = np.zeros((N_, 0)); xs = X[:, 0]
    tt = np.linspace(-1, 1, Tn)
    def ac(v, l): a = v - v.mean(1, keepdims=True); return (a[:, l:] * a[:, :-l]).mean(1) / (a.var(1) + 1e-20)
    st = np.column_stack([xs.mean(1), xs.std(1), stats.skew(xs, 1), stats.kurtosis(xs, 1), (xs * tt).mean(1) / (tt ** 2).mean(),
                          np.percentile(xs, [5, 25, 50, 75, 95], axis=1).T, ac(xs, 1), ac(xs, 10)])
    return np.nan_to_num(np.hstack([spec, chan, st]))

