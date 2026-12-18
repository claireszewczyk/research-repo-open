"""POST-HOC (written after seeing results; not part of the verdict): dataset-level shuffled-label null for T4
(reference class, 9 datasets, counts 2/2/5). Fixed hyper-params = most chosen in the observed run. 200 reps."""
import json, sys
sys.path.insert(0, "DATA_DIR/pc/code")
import numpy as np
from collections import Counter
import analyze as A
meta, F = A.load_all()
sel = meta.ds.values != "ds005815"
g = meta.ds.values[sel]; y = meta.refclass.values[sel].astype(str)
out = {}
for arm, clf in [("ubm_base", "lr"), ("perm_base", "lr"), ("handz", "lr"), ("ubm_small", "lr")]:
    X = F[("FULL", arm)][sel]
    P, cl, ch = A.oof(X, y, g, "dataset", clf)
    obs = A.ba(y, P, cl); fixed = Counter(ch).most_common(1)[0][0]
    dsu = np.array(sorted(set(g))); lab = {d: y[g == d][0] for d in dsu}
    rng = np.random.default_rng(21); nulls = []
    for i in range(200):
        pm = dict(zip(dsu, rng.permutation([lab[d] for d in dsu])))
        yp = np.array([pm[d] for d in g])
        Pn, cln, _ = A.oof(X, yp, g, "dataset", clf, fixed=fixed)
        nulls.append(A.ba(yp, Pn, cln))
    out[f"{arm}|{clf}"] = dict(observed=obs, null_mean=float(np.mean(nulls)), null_p95=float(np.percentile(nulls, 95)),
                               p=float((1 + np.sum(np.array(nulls) >= obs)) / 201), fixed=str(fixed))
    print(arm, out[f"{arm}|{clf}"], flush=True)
json.dump(out, open("DATA_DIR/pc/results/posthoc_t4_null.json", "w"), indent=1)
