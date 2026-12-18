"""POST-HOC diagnostics (see deviations #13). Fit-free univariate AUCs + mean within-fold AUC for window probes."""
import json, glob, os, sys
import numpy as np, pandas as pd
from sklearn.metrics import roc_auc_score
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analysis as A
R = "DATA_DIR/w2_76/results"
scr = pd.read_csv(f"{R}/screening.csv").set_index("sub")
part = pd.read_csv(f"{R}/participants.tsv", sep="\t").set_index("participant_id")
_, W, hn = A.load()
P = sorted(W); y = np.array([int(part.loc[p, "group"] == "Imp") for p in P])
out = {"univariate_fit_free": {}}
def u(name, v):
    a = roc_auc_score(y, v); out["univariate_fit_free"][name] = dict(auc=float(a), auc_sym=float(max(a, 1 - a)))
u("sex_M", [part.loc[p, "gender"] == "M" for p in P]); u("age", [part.loc[p, "age"] for p in P])
for c in ["behav_rate", "n_correct_func", "n_correct_exem", "line60", "logvar_raw", "read_pnts", "truncated_frac"]:
    u(c, scr.loc[P, c].astype(float).values)
H = np.array([W[p]["hand"].mean(0) for p in P])
for i, n in enumerate(hn): u("HANDmean_" + n, H[:, i])
# permutation reference for the max |AUC-0.5| over the 31 HAND means
rng = np.random.default_rng(0); mx = []
for _ in range(2000):
    yp = rng.permutation(y); mx.append(max(max(roc_auc_score(yp, H[:, i]), 1 - roc_auc_score(yp, H[:, i])) for i in range(H.shape[1])))
obsmax = max(out["univariate_fit_free"]["HANDmean_" + n]["auc_sym"] for n in hn)
out["HAND_maxfeature"] = dict(obs=obsmax, p_maxT=float((1 + np.sum(np.array(mx) >= obsmax)) / 2001))
# mean within-fold AUC
from sklearn.model_selection import StratifiedKFold
ylab = dict(zip(P, y))
for k, key in [("UBM", "ubm"), ("PERM", "perm"), ("HAND", "hand")]:
    F = {p: W[p][key] for p in P}; fa = []
    for seed in range(3):
        for tr, te in StratifiedKFold(5, shuffle=True, random_state=seed).split(np.zeros(len(y)), y):
            Xtr = np.concatenate([F[P[i]] for i in tr]); Ytr = np.concatenate([np.full(len(F[P[i]]), y[i]) for i in tr])
            Gtr = np.concatenate([np.full(len(F[P[i]]), i) for i in tr])
            m = A.wprobe(Xtr, Ytr, Gtr, seed)
            s = [m.predict_proba(F[P[i]])[:, 1].mean() for i in te]
            fa.append(roc_auc_score(y[te], s))
    out[f"withinfold_{k}"] = dict(mean=float(np.mean(fa)), sd=float(np.std(fa)), n_folds=len(fa))
    print(k, out[f"withinfold_{k}"], flush=True)
json.dump(out, open(f"{R}/analysis/posthoc.json", "w"), indent=1)
print({k: v for k, v in out["univariate_fit_free"].items() if not k.startswith("HANDmean")}); print(out["HAND_maxfeature"])
