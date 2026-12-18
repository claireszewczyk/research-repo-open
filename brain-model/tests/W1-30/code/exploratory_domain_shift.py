"""EXPLORATORY (not pre-registered): how separable are HUST and Aalborg windows in each feature space?
Domain AUC by 5-fold logistic regression (HUST subsampled to 2000 windows), plus the Mahalanobis-like
distance of Aalborg windows from the HUST cloud in probe-standardised units."""
import json, os, sys
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import cross_val_predict, StratifiedKFold
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
FD, OUT = sys.argv[1], sys.argv[2]
H = np.load(f"{FD}/hust_main.npz"); A = np.load(f"{FD}/aalborgc2_main.npz")
rng = np.random.default_rng(0); idx = rng.choice(len(H["soh"]), 2000, replace=False)
res = {}
for name in ["UBM", "PERM0", "PERM1", "PERM2", "HAND", "RAW"]:
    Xh, Xa = H[name][idx], A[name]
    X = np.vstack([Xh, Xa]); y = np.r_[np.zeros(len(Xh)), np.ones(len(Xa))]
    p = cross_val_predict(make_pipeline(StandardScaler(), LogisticRegression(max_iter=3000, C=0.1)), X, y,
                          cv=StratifiedKFold(5, shuffle=True, random_state=0), method="predict_proba")[:, 1]
    mu, sd = H[name].mean(0), H[name].std(0) + 1e-12
    za = np.abs((Xa - mu) / sd)
    res[name] = {"domain_auc": float(roc_auc_score(y, p)),
                 "aalborg_median_abs_z": float(np.median(za)),
                 "aalborg_frac_dims_beyond_4sd": float((za > 4).mean())}
res["window_std_before_scaling"] = {"hust_median": float(np.median(H["xstd"])), "aalborg_median": float(np.median(A["xstd"]))}
json.dump(res, open(OUT, "w"), indent=1); print(json.dumps(res, indent=1))
