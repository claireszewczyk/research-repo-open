"""null_fast.py <lab> <start> <reps> : shuffled-label null under deviation D9.
Same as the pre-registered null (stages permuted within each person, A0 and A1 refit, delta-kappa recorded), but each rep
uses ONE split (train = folds 1-4, test = fold 0 of the pre-registered person folds) and lbfgs max_iter = 100.
The observed delta is recomputed with exactly the same reduced pipeline (rep = -1, real labels), so p compares like with like."""
import json, os, sys, zlib
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analyze as A
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import cohen_kappa_score

lab, start, reps = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
out = f"DATA_DIR/w5m/results/null/{lab}_fast_{start:03d}.json"
if os.path.exists(out): sys.exit(0)
D = A.load_lab(lab); fold = A.folds(D["person"], lab); tr, te = fold != 0, fold == 0
Xs = {}
for arm in ("A0", "A1"):
    X = A.design(D, A.LR_ARMS[arm]); sc = StandardScaler().fit(X[tr]); Xs[arm] = (sc.transform(X[tr]), sc.transform(X[te]))
def fit(y):
    k = {}
    for arm, (a, b) in Xs.items():
        m = LogisticRegression(C=A.C, class_weight="balanced", max_iter=100).fit(a, y[tr])
        k[arm] = cohen_kappa_score(y[te], m.predict(b), labels=[0, 1, 2, 3, 4])
    return k["A0"], k["A1"], k["A1"] - k["A0"]
rows = []
if start == 0:
    rows.append((-1,) + fit(D["y"]))  # observed, same reduced pipeline
for r in range(start, start + reps):
    rng = np.random.default_rng([A.SEED, zlib.crc32(lab.encode()), r]); y = D["y"].copy()
    for p in np.unique(D["person"]):
        ix = np.where(D["person"] == p)[0]; y[ix] = y[rng.permutation(ix)]
    rows.append((r,) + fit(y))
json.dump(rows, open(out + ".tmp", "w")); os.replace(out + ".tmp", out)
print("done", lab, start, reps, flush=True)
