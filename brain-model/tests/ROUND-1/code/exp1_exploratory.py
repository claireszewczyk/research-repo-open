"""EXPLORATORY (post hoc, not pre-registered) confound checks for Exp 1a rain and humidity.

E1  Leave-one-plant-AND-one-month-out: train on 3 plants in the other months, test on the held-out plant
    in the held-out month. The test windows share neither plant nor weather days with training.
E2  Rain vs dry inside humid windows only (RH >= 85 %): is rain more than humidity?
E3  Rain vs dry at night only (radiation < 1 W/m2): is rain more than darkness?
E4  Humidity task within dry windows only (no rain in +-2 h): is humidity more than rain?
Each compares UBM-small, best-of-3 PERM and HAND with the same probe; cluster bootstrap over plant x file.
"""
import json

import numpy as np

import common as C
import plants_data as P

OUT = "DATA_DIR/ubm-discovery/results"
d = P.ivy_windows()
labels = P.ivy_labels(d)
F = {m: np.load(f"{C.CACHE}/emb_ivy_{s}_{p}.npy") for m, (s, p) in
     {"UBM-small": ("small", None), "PERM0": ("small", 0), "PERM1": ("small", 1), "PERM2": ("small", 2)}.items()}
F["HAND"] = C.hand_features(d["x"])
plant, month = d["plant"], d["month"]
boot_all = np.char.add(plant.astype(str), d["fname"].astype(str))
rh, rad, precip, pw = d["rh"].astype(float), d["radiation"].astype(float), d["precip"].astype(float), d["precip_wide"].astype(float)


def evaluate(name, mask, y, folds_fn):
    idx = np.where(mask)[0]
    yy = y[idx]
    folds = [f for f in folds_fn(idx) if len(f[0]) and len(f[1]) and len(set(yy[f[0]])) == 2]
    covered = np.zeros(len(idx), bool)
    preds = {}
    for m in F:
        s = np.full(len(idx), np.nan)
        for tr, te in folds:
            s[te] = C.fit_predict(F[m][idx][tr], yy[tr], F[m][idx][te])
            covered[te] = True
        preds[m] = s
    keep = covered & ~np.isnan(preds["UBM-small"])
    out = {"n": np.bincount(yy[keep], minlength=2).tolist(), "n_folds": len(folds)}
    for m in F:
        out[m] = C.auc(yy[keep], preds[m][keep])
    bp = max(["PERM0", "PERM1", "PERM2"], key=lambda m: out[m])
    out["best_perm"] = bp
    for ctrl in [bp, "HAND"]:
        dd, lo, hi, p = C.cluster_bootstrap_diff(yy[keep], preds["UBM-small"][keep], preds[ctrl][keep], boot_all[idx][keep])
        out[f"vs_{ctrl}"] = {"diff": dd, "ci95": [lo, hi], "p_one_sided": p}
    print(name, json.dumps(out, default=float), flush=True)
    return out


def lopo(idx):
    return [(np.where(plant[idx] != p)[0], np.where(plant[idx] == p)[0]) for p in ["P1", "P2", "P3", "P5"]]


def lopmo(idx):
    """Test = (plant p, month m); train = other plants AND other months."""
    folds = []
    for p in ["P1", "P2", "P3", "P5"]:
        for mo in np.unique(month[idx]):
            te = np.where((plant[idx] == p) & (month[idx] == mo))[0]
            tr = np.where((plant[idx] != p) & (month[idx] != mo))[0]
            folds.append((tr, te))
    return folds


res = {}
for task in ["T2_rain", "T3_humidity", "T1_light", "T4_temperature"]:
    m, y = labels[task]
    res[f"E1_{task}_leave_plant_and_month_out"] = evaluate(f"E1 {task}", m, y, lopmo)
m, y = labels["T2_rain"]
res["E2_rain_within_humid_RH85"] = evaluate("E2", m & (rh >= 85), y, lopo)
res["E3_rain_at_night_only"] = evaluate("E3", m & (rad < 1), y, lopo)
m, y = labels["T3_humidity"]
res["E4_humidity_in_dry_windows_only"] = evaluate("E4", m & (pw == 0), y, lopo)
json.dump(res, open(f"{OUT}/exp1_exploratory.json", "w"), indent=1, default=float)
