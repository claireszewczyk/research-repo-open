"""Exploratory (deviations D4): parcel-weighted HAND, weights = leave-one-out ISC from the OTHER story.
usage: python -I code/explore_weighted.py prettymouth merlin"""
import sys, json
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import analysis as A
from static import static

def parcel_isc(story):
    """Leave-one-out ISC per parcel over the whole cleaned run (all people with FD ok)."""
    labels = static()["labels"]; ts = []
    for f in sorted((A.X / story).glob("sub-*.npz")):
        d = np.load(f)
        if float(d["fd"].mean()) > A.FD_MAX: continue
        x = d["x"].astype(np.float32)
        p = np.stack([x[labels == k].mean(0) for k in range(1, 380)])      # (379, T)
        ts.append((p - p.mean(1, keepdims=True)) / (p.std(1, keepdims=True) + 1e-8))
    T = min(t.shape[1] for t in ts); ts = np.stack([t[:, :T] for t in ts])
    tot = ts.sum(0); r = []
    for i in range(len(ts)):
        o = (tot - ts[i]); o = (o - o.mean(1, keepdims=True)) / (o.std(1, keepdims=True) + 1e-8)
        r.append((ts[i] * o).mean(1))
    return np.mean(r, 0)

def main(stories):
    res = json.load(open(A.ROOT / "results" / "results.json")); sel = res["selected_ubm_arm"]
    isc = {s: parcel_isc(s) for s in stories}
    out = {"selected": sel, "parcel_isc_top10": {}}
    rng = np.random.default_rng(7)
    for s in stories:
        o = [t for t in stories if t != s][0]; w = np.clip(isc[o], 0, None)
        top = np.argsort(isc[o])[::-1][:50]
        out["parcel_isc_top10"][o] = np.argsort(isc[o])[::-1][:10].tolist()
        people, feats, _ = A.load_story(s)
        raw = np.stack([np.load(A.F / s / f"{p}.npz")["hand_ts"] for p in people]).astype(np.float32)  # (n, W, 379, 20)
        feats["hand_ts_iscw"] = (raw * w[None, None, :, None]).reshape(len(people), raw.shape[1], -1)
        feats["hand_ts_top50"] = raw[:, :, top].reshape(len(people), raw.shape[1], -1)
        ev = A.evaluate(feats, ["hand_ts", "hand_ts_iscw", "hand_ts_top50", sel])
        out[s] = {}
        for a in ("hand_ts", "hand_ts_iscw", "hand_ts_top50", sel):
            out[s][a] = {st: float(ev[a]["s"][st]["top5"].mean()) for st in ("pair", "isc")}
        for a in ("hand_ts_iscw", "hand_ts_top50"):
            for st in ("pair", "isc"):
                g, p, ci = A.boot_p(ev[sel]["s"][st]["top5"] - ev[a]["s"][st]["top5"], rng)
                out[s][f"ubm_minus_{a}_{st}"] = dict(gap=g, p_boot=p, ci95=ci)
    json.dump(out, open(A.ROOT / "results" / "explore_weighted.json", "w"), indent=1)
    print(json.dumps(out, indent=1))

if __name__ == "__main__":
    main(sys.argv[1:])
