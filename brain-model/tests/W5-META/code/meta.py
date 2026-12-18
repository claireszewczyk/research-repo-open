"""Random-effects meta-analysis: DerSimonian-Laird tau^2, HKSJ and DL-z intervals."""
import numpy as np
from scipy import stats
def dl(y, v, level=0.95):
    y, v = np.asarray(y, float), np.maximum(np.asarray(v, float), 1e-8); k = len(y)
    w = 1 / v; mu_f = (w * y).sum() / w.sum()
    Q = (w * (y - mu_f) ** 2).sum(); C = w.sum() - (w ** 2).sum() / w.sum()
    tau2 = max(0.0, (Q - (k - 1)) / C) if k > 1 else 0.0
    ws = 1 / (v + tau2); mu = (ws * y).sum() / ws.sum(); se = np.sqrt(1 / ws.sum())
    q = (ws * (y - mu) ** 2).sum() / (k - 1) if k > 1 else 1.0
    se_hk = np.sqrt(max(q, 1e-12) / ws.sum())  # HKSJ (untruncated)
    a = 1 - level
    t = stats.t.ppf(1 - a / 2, k - 1) if k > 1 else np.inf
    z = stats.norm.ppf(1 - a / 2)
    I2 = max(0.0, (Q - (k - 1)) / Q) if Q > 0 else 0.0
    p_hk = 2 * stats.t.sf(abs(mu / se_hk), k - 1) if k > 1 else np.nan
    return dict(k=k, mu=mu, se_dl=se, ci_dl=(mu - z * se, mu + z * se), se_hk=se_hk, ci_hk=(mu - t * se_hk, mu + t * se_hk),
                p_hk=p_hk, Q=Q, I2=I2, tau2=tau2, weights=(ws / ws.sum()).tolist())
