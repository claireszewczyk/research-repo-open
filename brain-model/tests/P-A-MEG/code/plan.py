"""Trial plan: per subject, up to CAP trials/class over the runs used, balanced, seed 0."""
import json, os, sys, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from common import *
out = os.path.join(ROOT, "results", "plan.csv")
if os.path.exists(out): print("exists"); sys.exit()
rows = []
for ds, cfg in DS.items():
    for s in cfg["subs"]:
        evs = []
        for r in cfg["runs"]:
            try: df = events(ds, s, r)
            except Exception as e: print("missing", ds, s, r, e); continue
            df["y"] = df["trial_type"].map(cfg["label"])
            df = df[df.y.notna()].copy(); df["run"] = r; df["trial_type"] = df["trial_type"].astype(str)
            evs.append(df[["onset", "trial_type", "y", "run"]])
        ev = pd.concat(evs, ignore_index=True)
        ev = ev[ev.onset + TMIN > 1.0]  # keep away from file start
        rng = np.random.default_rng(0)
        n = min(CAP, (ev.y == 0).sum(), (ev.y == 1).sum())
        pick = [ev[ev.y == c].sample(n=n, random_state=int(rng.integers(1e9))) for c in (0, 1)]
        sel = pd.concat(pick).sort_values(["run", "onset"])
        sel["ds"] = ds; sel["sub"] = s
        rows.append(sel); print(ds, s, n, sel.groupby("run").y.agg(["count", "mean"]).round(2).to_dict("index"), flush=True)
pd.concat(rows).to_csv(out + ".tmp", index=False); os.replace(out + ".tmp", out)
