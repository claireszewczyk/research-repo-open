"""EXPLORATORY (post hoc, not pre-registered): is the vineyard null a 'no rain signal' null or a broken pipeline?
Within-site leave-one-pair-out probes for (a) clock day (10-16 h) vs night (22-04 h) by logger time,
(b) station temperature top vs bottom within-month tercile. If these work, the signals and alignment carry
environmental information and the rain null is not a pipeline failure."""
import json
import numpy as np
import pandas as pd
import common as C
import site2_data as S2

v = S2.vitis_windows()
W = S2.vitis_weather()
W = W[~W.index.duplicated()]
F = {m: np.load(f"{C.CACHE}/emb_vitis_small_{p}.npy") for m, p in [("UBM-small", None), ("PERM0", 0), ("PERM1", 1), ("PERM2", 2)]}
F["HAND"] = C.hand_features(v["x"])
t0 = pd.to_datetime(v["t0"].astype(str))
unit = v["unit"].astype(int)
h = t0.hour + 13 / 60
day, night = (h >= 10) & (h < 16), (h >= 22) | (h < 4)
temp = W["temp"].reindex(t0.floor("h")).values
mon = t0.month.values
q = pd.Series(temp).groupby(mon).transform(lambda s: pd.qcut(s, 3, labels=False, duplicates="drop")).values
tasks = {"clock_day_vs_night": (np.asarray(day | night), np.asarray(day).astype(int)),
         "station_temp_top_vs_bottom_tercile": ((q == 0) | (q == 2), (q == 2).astype(int))}
res = {}
for name, (mask, y) in tasks.items():
    res[name] = {"n": np.bincount(y[mask], minlength=2).tolist()}
    for m in F:
        s = np.full(mask.sum(), np.nan)
        X, yy, uu = F[m][mask], y[mask], unit[mask]
        for u in range(4):
            te = uu == u
            s[te] = C.fit_predict(X[~te], yy[~te], X[te])
        res[name][m] = C.auc(yy, s)
    print(name, res[name], flush=True)
json.dump(res, open("DATA_DIR/ubm-discovery/results/site2_diagnostic_exploratory.json", "w"), indent=1, default=float)
