"""E1 (post hoc): ds003768 with z per PERSON instead of per run. LR only, 20 draws."""
import json, os, numpy as np
os.environ.setdefault("N_DRAWS", "20")
import analyze as A
F, y, persons, rec, n = A.load("ds003768")
pid = np.unique(persons, return_inverse=True)[1]
import glob
raw = {}
fs = sorted(glob.glob(f"{A.WORK}/ds003768/*.npz"))
for k in ["hand", "ubm_b", "perm_b"]:
    raw[k] = np.concatenate([np.load(f)[k] for f in fs])
G = {"handp": A.zrec(raw["hand"], pid), "ubmbp": A.zrec(raw["ubm_b"], pid), "permbp": A.zrec(raw["perm_b"], pid),
     "hand": raw["hand"], "ubm_b": raw["ubm_b"]}
arms = {"HANDzP": ["handp"], "UBMzP-b+HANDzP": ["ubmbp", "handp"], "PERMzP-b+HANDzP": ["permbp", "handp"],
        "HAND(raw)": ["hand"], "UBM-b+HAND(raw)": ["ubm_b", "hand"]}
classes = sorted(np.unique(y[y >= 0])); K = len(classes)
yy = np.array([classes.index(v) if v >= 0 else -1 for v in y])
tests, pool = A.split(persons)
dd, _ = A.draws(pool, yy, persons, list(range(K)), 20)
te = np.isin(persons, tests) & (yy >= 0)
res = {}
for arm, bl in arms.items():
    X = np.concatenate([G[b] for b in bl], 1)
    res[arm] = {}
    for N in A.NS:
        ks = []
        for ch in dd[N]:
            tr = np.isin(persons, ch) & (yy >= 0)
            ks.append(A.kappa(A.conf_by_person(yy[te], A.fit_predict("LR", X[tr], yy[tr], X[te]), persons[te], tests, K).sum(0)))
        res[arm][N] = [float(np.mean(ks)), float(np.std(ks))]
    print(arm, {N: round(v[0], 3) for N, v in res[arm].items()}, flush=True)
d = {N: res["UBMzP-b+HANDzP"][N][0] - res["HANDzP"][N][0] for N in A.NS}
res["contrast_UBMzP+HANDzP_minus_HANDzP"] = d
res["contrast_mean_N135"] = float(np.mean([d[1], d[3], d[5]]))
json.dump(res, open("DATA_DIR/w6_label_starved/results/E1_ds003768_zperson.json", "w"), indent=1)
print("contrast N1-5 mean", res["contrast_mean_N135"])
