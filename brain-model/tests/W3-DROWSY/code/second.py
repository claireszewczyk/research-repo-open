"""Second dataset (ds004118 Calibration): models trained on all primary drivers, applied unchanged.
usage: second.py"""
import os, sys, json
import numpy as np
from sklearn.metrics import roc_auc_score
sys.argv = [sys.argv[0]]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analysis as A
D = A.load_group("primary"); S = A.load_group("second")
hn = A.attach_n1(D) and A.attach_n1(S)
arms = [a for a in A.ARMS if all(a in d["emb"] for d in D + S)]
names = ["HANDz", "HAND", "STEER", "EYEEEGz"] + [f"{a}+HANDz" for a in arms] + [f"{a}z" for a in arms] + \
        [n for n in ("small+EYEEEGz", "base+EYEEEGz", "small_raw+HAND", "base_raw+HAND") if A.SPEC[n]["ubm"] in arms] + (["N1+HANDz"] if hn else [])
res = dict(n_rec=len(S), recs=[d["rid"] for d in S], sites={d["rid"]: d["site"] for d in S},
           n_pairs={d["rid"]: int(len(d["y"]) // 2) for d in S}, models={})
for nm in names:
    Xtr, Utr = A.featurize(D, A.SPEC[nm]); ytr = np.concatenate([d["y"] for d in D])
    gtr = np.concatenate([[k] * len(d["y"]) for k, d in enumerate(D)])
    m = A.fit_cv(Xtr, Utr, ytr, gtr)
    per = {}; allS, allY = [], []
    for d in S:
        X, U = A.featurize([d], A.SPEC[nm]); s = m.score(X, U)
        per[d["rid"]] = roc_auc_score(d["y"], s); allS.append(s); allY.append(d["y"])
    res["models"][nm] = dict(per_rec=per, mean=float(np.mean(list(per.values()))),
                             pooled=float(roc_auc_score(np.concatenate(allY), np.concatenate(allS))))
    print(f"{nm:22s} {res['models'][nm]['mean']:.3f} pooled {res['models'][nm]['pooled']:.3f}", flush=True)
M = res["models"]; cmp = {}
for a, b in [(f"{x}+HANDz", "HANDz") for x in arms] + [("N1+HANDz", "HANDz"), ("small+EYEEEGz", "EYEEEGz"),
             ("base+EYEEEGz", "EYEEEGz"), ("small+HANDz", "small_perm+HANDz"), ("base+HANDz", "base_perm+HANDz")]:
    if a in M and b in M:
        cmp[f"{a} vs {b}"] = A.paired(M[a]["per_rec"], M[b]["per_rec"], S)
res["comparisons"] = cmp
json.dump(res, open(f"{A.ROOT}/results/second_ds004118.json", "w"), indent=1); print("saved")
