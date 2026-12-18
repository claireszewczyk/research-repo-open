"""Train the BOAS sleep probe (5-class, balanced LR on standardised UBM-small token means, 6 channels).
Reports person-grouped 5-fold sanity AUCs, then fits on all 20 people and saves the coefficients."""
import os, sys, glob, json
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold
from sklearn.preprocessing import StandardScaler
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from w3lib import EMB, ROOT, atomic_json
fs = sorted(glob.glob(f"{EMB}/boas_sub-*.npz"))
X = np.concatenate([np.load(f)["mu"] for f in fs]); y = np.concatenate([np.load(f)["stage"] for f in fs]).astype(int)
rd = np.concatenate([np.load(f)["reldelta"] for f in fs])
g = np.concatenate([[i] * len(np.load(f)["stage"]) for i, f in enumerate(fs)])
C = 0.1
P = np.zeros((len(y), 5))
for tr, te in GroupKFold(5).split(X, y, g):
    sc = StandardScaler().fit(X[tr]); m = LogisticRegression(C=C, class_weight="balanced", max_iter=5000).fit(sc.transform(X[tr]), y[tr])
    P[te] = m.predict_proba(sc.transform(X[te]))
res = dict(n_people=len(fs), n_windows=int(len(y)), counts=np.bincount(y, minlength=5).tolist(),
           reldelta_by_stage=[float(rd[y == k].mean()) for k in range(5)],
           n1_vs_rest_auc=float(roc_auc_score(y == 1, P[:, 1])),
           macro_auc=float(roc_auc_score(y, P, multi_class="ovr")), C=C)
res["gate_pass"] = res["n1_vs_rest_auc"] >= 0.70
sc = StandardScaler().fit(X); m = LogisticRegression(C=C, class_weight="balanced", max_iter=5000).fit(sc.transform(X), y)
np.savez(f"{EMB}/sleep_probe_coef.npz", coef=m.coef_, intercept=m.intercept_, mean=sc.mean_, scale=sc.scale_,
         n1_index=list(m.classes_).index(1))
atomic_json(f"{ROOT}/results/sleep_probe.json", res); print(json.dumps(res))
