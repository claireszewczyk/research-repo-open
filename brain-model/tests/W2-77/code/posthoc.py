"""Post-hoc diagnostics (NOT pre-registered; run after seeing results). Writes results/posthoc.json."""
import json, os, sys
import numpy as np
from sklearn.metrics import roc_auc_score
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import w2lib as L
S = np.load("DATA_DIR/w2_77/results/scores.npz")
R = json.load(open("DATA_DIR/w2_77/results/results.json"))
ok = S["interp"] <= 0.01; kind, mt, unit, emg = S["kind"], S["movetype"], S["unit"], S["emg"]
bp = R["best_perm"]; out = {}
names = ["UBM", bp, "HAND", "BETA", "HG", "UBM+HAND"]
def auc(m, pos, neg):
    mm = m & np.isin(kind, [pos, neg]); y = (kind[mm] == pos).astype(int)
    d = {n: roc_auc_score(y, S[n][mm]) for n in names}; d["EMG_alone"] = roc_auc_score(y, emg[mm]); d["n"] = int(mm.sum()); return d
for t in ["reaching", "pressing"]:
    out[f"primary_{t}"] = auc(ok & (mt == t), "move", "rest")
    out[f"K1_within_run_{t}"] = auc(ok & (mt == t), "move", "iti")
    out[f"iti_vs_rest_{t}"] = auc(ok & (mt == t), "iti", "rest")
null = S["t1_null"]; out["T1_null_sd"] = float(null.std()); out["T1_null_frac_gt_0.7"] = float((null > 0.7).mean())
# per-monkey primary
for sub in ["monkeyb", "monkeyc"]:
    out[f"primary_{sub}"] = auc(ok & np.char.find(unit.astype(str), sub).__ge__(0), "move", "rest")
json.dump(out, open("DATA_DIR/w2_77/results/posthoc.json", "w"), indent=1)
for k, v in out.items(): print(k, {a: round(b, 3) if isinstance(b, float) else b for a, b in v.items()} if isinstance(v, dict) else round(v, 3))
