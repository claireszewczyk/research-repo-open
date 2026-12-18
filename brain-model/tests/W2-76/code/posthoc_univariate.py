"""POST-HOC, fit-free univariate person AUCs (deviation #13), split out of posthoc.py so it runs quickly."""
import json, os, sys, glob
import numpy as np, pandas as pd
from sklearn.metrics import roc_auc_score
R = "DATA_DIR/w2_76/results"
scr = pd.read_csv(f"{R}/screening.csv").set_index("sub")
part = pd.read_csv(f"{R}/participants.tsv", sep="\t").set_index("participant_id")
P = sorted(scr.index[scr.include.astype(bool)])
y = np.array([int(part.loc[p, "group"] == "Imp") for p in P])
out = {}
def u(n, v): out[n] = float(roc_auc_score(y, np.asarray(v, float)))
u("sex_M", [part.loc[p, "gender"] == "M" for p in P]); u("age", [part.loc[p, "age"] for p in P])
for c in ["behav_rate", "n_correct_func", "n_correct_exem", "line60", "logvar_raw", "read_pnts", "truncated_frac"]: u(c, scr.loc[P, c])
d0 = np.load(f"{R}/subjects/{P[0]}.npz"); hn = json.loads(str(d0["meta"]))["hand_names"]
H = np.array([np.load(f"{R}/subjects/{p}.npz")["hand"].mean(0) for p in P])
for i, n in enumerate(hn): u("HANDmean_" + n, H[:, i])
a = lambda v: max(roc_auc_score(y, v), 1 - roc_auc_score(y, v))
obs = max(a(H[:, i]) for i in range(H.shape[1])); rng = np.random.default_rng(0); mx = []
for _ in range(1000):
    yp = rng.permutation(y); mx.append(max(max(roc_auc_score(yp, H[:, i]), 1 - roc_auc_score(yp, H[:, i])) for i in range(H.shape[1])))
res = {"univariate_fit_free": out, "HAND_maxfeature": {"obs_sym_auc": obs, "p_maxT": float((1 + np.sum(np.array(mx) >= obs)) / 1001), "n_perm": 1000}}
json.dump(res, open(f"{R}/analysis/posthoc_univariate.json", "w"), indent=1)
print(json.dumps(res, indent=0))
