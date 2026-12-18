"""gbm.py <setting> <fold> <seed> : the expert baseline and the frozen-probe arm for one split and seed.
(1) GBM-HAND: HistGradientBoosting on W3 HAND+HANDz+context (390 features), grid max_leaf_nodes {15,31} x
    learning_rate {0.05,0.1}, chosen by validation kappa, fitted on the training part only.
(2) Frozen probe(s): StandardScaler + logistic regression (balanced) on the frozen token mean, C in {0.01,0.1,1}
    chosen by validation kappa, for every cached encoder (tiny, xtiny, small, and PERM versions if cached).
Output: results/runs/<setting>_<fold>_gbm_s<seed>.npz and ..._frozen-<tag>_s<seed>.npz"""
import glob
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import data as Dm  # noqa: E402
from train import kappa  # noqa: E402

RUNS = f"{Dm.RES}/runs"
os.makedirs(RUNS, exist_ok=True)


def full(m, X):
    p = m.predict_proba(X); out = np.zeros((len(X), 5), np.float32)
    cls = m.classes_ if hasattr(m, "classes_") else m[-1].classes_
    out[:, cls] = p
    return out


def main(setting, fold, seed):
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    d = Dm.load_meta()
    sp = [s for s in Dm.splits(d) if s["setting"] == setting and s["fold"] == fold][0]
    y = d["y"].astype(int)
    tr, va, te = sp["tr"], sp["va"], sp["te"]
    out = f"{RUNS}/{setting}_{fold}_gbm_s{seed}.npz"
    if not os.path.exists(out):
        X = d["hand"]
        best = (-np.inf, None, None)
        for leaves in (15, 31):
            for lr in (0.05, 0.1):
                m = HistGradientBoostingClassifier(max_iter=300, learning_rate=lr, max_leaf_nodes=leaves,
                                                   l2_regularization=1.0, early_stopping=True,
                                                   validation_fraction=0.1, n_iter_no_change=20,
                                                   class_weight="balanced", random_state=seed).fit(X[tr], y[tr])
                pv = full(m, X[va]); k = kappa(y[va], pv.argmax(1))
                if k > best[0]:
                    best = (k, (leaves, lr), m)
        m = best[2]
        np.savez_compressed(out, va=va, te=te, p_va=full(m, X[va]), p_te=full(m, X[te]), choice=np.array(best[1]),
                            best_val_kappa=best[0])
        print("saved", out, best[1], round(best[0], 4), flush=True)
    for fz in sorted(glob.glob(f"{Dm.CACHE}/*_frozen.npy")):
        tag = os.path.basename(fz)[:-len("_frozen.npy")]
        o2 = f"{RUNS}/{setting}_{fold}_frozen-{tag}_s{seed}.npz"
        if os.path.exists(o2):
            continue
        X = np.load(fz)
        best = (-np.inf, None, None)
        for C in (0.01, 0.1, 1.0):
            m = make_pipeline(StandardScaler(), LogisticRegression(C=C, class_weight="balanced", max_iter=3000,
                                                                   random_state=seed)).fit(X[tr], y[tr])
            pv = full(m, X[va]); k = kappa(y[va], pv.argmax(1))
            if k > best[0]:
                best = (k, C, m)
        m = best[2]
        np.savez_compressed(o2, va=va, te=te, p_va=full(m, X[va]), p_te=full(m, X[te]), choice=np.array(best[1]),
                            best_val_kappa=best[0])
        print("saved", o2, best[1], round(best[0], 4), flush=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]))
