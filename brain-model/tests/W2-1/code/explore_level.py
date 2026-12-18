"""EXPLORATORY (not pre-registered; written after seeing the main results). Is UBM's deficit just the
loudness that robust scaling removes? Arms: HAND_SHAPE (level-free handcrafted), UBM+LEVEL, HAND_MAX-minus-LEVEL.
Same model, same primary clips, same within-country null (1000 reps)."""
import os, sys, numpy as np, pandas as pd
sys.argv = [sys.argv[0], "0"]          # load data via analysis.py's assembly without running its tests
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "analysis.py")).read()
exec(src[:src.index("summary = {}")])
import feat as F
eco_keep = [i for i, n in enumerate(F.ECO_NAMES) if not n.startswith("logrms")]           # 8: indices + snap rate
mx_names = F.MAXX_NAMES
tob_med = [i for i, n in enumerate(mx_names) if n.endswith("_med")]
shape_keep = [i for i, n in enumerate(mx_names) if not (n.endswith("_med") or n.endswith("logmean"))]
def hand_shape(i):
    e = E[clips.eco_i.values[i]][:, eco_keep]; m = M[clips.eco_i.values[i]]
    t = m[:, tob_med]; tshape = t - t.mean(1, keepdims=True)          # third-octave spectrum shape (level removed)
    return np.hstack([e, m[:, shape_keep], tshape])
ARMS["HAND_SHAPE"] = hand_shape
ARMS["UBM+LEVEL"] = lambda i: np.hstack([np.stack([emb["ubm"][f] for f in clips.filename.values[i]]), E[clips.eco_i.values[i]][:, 7:13]])
ARMS["HAND_MAX_noLEVEL"] = lambda i: np.hstack([hand_shape(i)])
rows = []
for arm in ["HAND_SHAPE", "UBM+LEVEL"]:
    r, s, nl, _ = run_arm(arm, clips.in_primary.values, nnull=1000, keep_null=True, seed="explore")
    rows.append(r); print(arm, round(r["wc_auc"], 3), "p", round(r["p_null"], 4), flush=True)
pd.DataFrame(rows).to_csv("results/exploratory_level.csv", index=False)
