"""D6 secondary: train on NC broadband (HH/BH, 2005-2006), test on SC (BH). Models a, b, c, perm_b.
Usage: python bb_transfer.py [z|3c]"""
import glob, json, os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analysis as A

feat = sys.argv[1] if len(sys.argv) > 1 else "z"
ROOT = A.ROOT


def load_bb():
    parts = []
    for f in sorted(glob.glob(f"{ROOT}/data_feats/featbb_NC_*.npz")):
        d = np.load(f, allow_pickle=False)
        df = pd.DataFrame({k: d[k] for k in ["event_id", "event_time", "mag", "mag_type", "depth_km", "station",
                                              "instrument", "distance_km", "snr_z", "ncomp", "sel"]})
        df["year_file"] = os.path.basename(f)
        for i, c in enumerate(d["hand_cols"]):
            df[str(c)] = d["HAND"][:, i]
        parts.append((df, {k: d[k] for k in ["UBM_z", "PERM_z", "UBM_zC3", "UBM_3c", "PERM_3c", "UBM_3c_perm", "UBM_3c_allCz"]}))
    df = pd.concat([p[0] for p in parts], ignore_index=True)
    return df, {k: np.concatenate([p[1][k] for p in parts]) for k in parts[0][1]}


bb, abb = load_bb()
nc, an = A.select(bb, abb, "D", 10**9, feat)
dfs, As = A.load("SC")
sc, asc = A.select(dfs, As, "l", 20000, feat)
y, ys = nc.mag.values.astype(float), sc.mag.values.astype(float)
res = {"feat": feat, "n_train": len(nc), "n_train_events": int(nc.event_id.nunique()),
       "n_train_stations": int(nc.station.nunique()), "n_sc": len(sc), "train_instruments": nc.instrument.value_counts().to_dict()}
E = {}
rows = []
for m in ["a", "b", "c", "perm_b"]:
    Xn, Xs = A.design(nc, an, m, feat), A.design(sc, asc, m, feat)
    al = A.choose_alpha(Xn, y, nc.station.values)
    p = A.ridge_fit_predict(Xn, y, Xs, al)
    E[m] = np.abs(ys - p)
    rows.append({"model": m, "set": "NCBB->SC", "alpha": al, **A.metrics(ys, p)})
res["a_minus_c"] = A.boot_delta(E["a"], E["c"], sc, 2000)
res["permb_minus_b"] = A.boot_delta(E["perm_b"], E["b"], sc, 2000)
# within NCBB station x day CV for reference
folds = A.grid_folds(nc)
Ein = {}
for m in ["a", "c"]:
    p, _ = A.cv_predict(A.design(nc, an, m, feat), y, nc, folds)
    Ein[m] = np.abs(y - p)
    rows.append({"model": m, "set": "NCBB_cv", **A.metrics(y, p)})
res["within_NCBB_a_minus_c"] = A.boot_delta(Ein["a"], Ein["c"], nc, 2000)
pd.DataFrame(rows).to_csv(f"{ROOT}/results/ncbb_{feat}_metrics.csv", index=False)
json.dump(res, open(f"{ROOT}/results/ncbb_{feat}_summary.json", "w"), indent=1, default=float)
print(json.dumps(res, indent=1, default=float)); print(pd.DataFrame(rows).to_string())
