"""Exploratory (deviations D5): D4 weighted-HAND twins on pieman, weights = mean LOO parcel ISC of prettymouth and merlin.
usage: python -I code/explore_weighted_pieman.py"""
import sys, json
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import analysis as A
from explore_weighted import parcel_isc

def main():
    sel = json.load(open(A.ROOT / "results" / "results.json"))["selected_ubm_arm"]
    isc = np.mean([parcel_isc("prettymouth"), parcel_isc("merlin")], 0)
    w = np.clip(isc, 0, None); top = np.argsort(isc)[::-1][:50]
    s = "pieman"; people, feats, _ = A.load_story(s)
    raw = np.stack([np.load(A.F / s / f"{p}.npz")["hand_ts"] for p in people]).astype(np.float32)
    feats["hand_ts_iscw"] = (raw * w[None, None, :, None]).reshape(len(people), raw.shape[1], -1)
    feats["hand_ts_top50"] = raw[:, :, top].reshape(len(people), raw.shape[1], -1)
    arms = ["hand_ts", "hand_ts_iscw", "hand_ts_top50", sel]
    ev = A.evaluate(feats, arms); rng = np.random.default_rng(7)
    out = {"selected": sel, s: {a: {st: float(ev[a]["s"][st]["top5"].mean()) for st in ("pair", "isc")} for a in arms}}
    for a in ("hand_ts_iscw", "hand_ts_top50"):
        for st in ("pair", "isc"):
            g, p, ci = A.boot_p(ev[sel]["s"][st]["top5"] - ev[a]["s"][st]["top5"], rng)
            out[s][f"ubm_minus_{a}_{st}"] = dict(gap=g, p_boot=p, ci95=ci)
    json.dump(out, open(A.ROOT / "results" / "explore_weighted_pieman.json", "w"), indent=1)
    print(json.dumps(out, indent=1))

if __name__ == "__main__":
    main()
