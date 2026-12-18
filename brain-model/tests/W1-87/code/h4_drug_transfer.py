"""H4 (pre-registered, BLOCKED for real data tonight): zero-shot infant probe applied to drug vs placebo, within subject.
usage: python h4_drug_transfer.py <infant_adult_featdir> <drug_featdir> <drug_dataset> <out.json>
The drug featdir holds <drug_dataset>/<sub>.npz with cond in {drug, placebo}."""
import os, sys, glob, json, warnings
warnings.filterwarnings("ignore")
import numpy as np
from scipy.stats import wilcoxon
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C

fd, dd, dname, out = sys.argv[1:5]
def load(paths):
    R = []
    for f in paths:
        z = np.load(f)
        if "empty" in z: continue
        R.append({k: z[k] for k in ("ubm", "perm", "hand", "clampfrac", "cond")} | {"sub": str(z["subject"]), "grp": str(z["group"])})
    return R
train = [r for r in load(sorted(glob.glob(os.path.join(fd, "*", "*.npz")))) if r["grp"] in ("infant", "adult")]
test = load(sorted(glob.glob(os.path.join(dd, dname, "*.npz"))))
res = {}
for ft in ("ubm", "perm", "hand", "alpha"):
    get = lambda r: r["hand"][:, C.ALPHA_COLS] if ft == "alpha" else r[ft]
    X, y = [], []
    for r in train:
        m = (r["cond"] == "main") & (r["clampfrac"] <= 0.01)
        X.append(get(r)[m]); y += [int(r["grp"] == "infant")] * int(m.sum())
    pr = make_pipeline(StandardScaler(), LogisticRegression(C=1.0, class_weight="balanced", max_iter=2000)).fit(np.concatenate(X), y)
    d_, p_ = [], []
    for r in test:
        ok = r["clampfrac"] <= 0.01
        s = {c: pr.predict_proba(get(r)[ok & (r["cond"] == c)])[:, 1] for c in ("drug", "placebo")}
        if min(len(s["drug"]), len(s["placebo"])) >= 3:
            d_.append(s["drug"].mean()); p_.append(s["placebo"].mean())
    d_, p_ = np.array(d_), np.array(p_)
    res[ft] = {"n": int(len(d_)), "median_paired_diff": float(np.median(d_ - p_)),
               "wilcoxon_p_one_sided": float(wilcoxon(d_, p_, alternative="greater").pvalue) if len(d_) > 5 else None,
               "drug_mean": float(d_.mean()), "placebo_mean": float(p_.mean())}
res["note"] = "Thresholds (pre-registered): UBM p<0.05, median diff>=0.05, also in alpha-matched windows, and UBM diff > ALPHA diff."
C.write_json_atomic(out, res); print(json.dumps(res, indent=1))
