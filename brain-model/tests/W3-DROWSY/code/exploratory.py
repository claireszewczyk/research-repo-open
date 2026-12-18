"""Exploratory (not pre-registered): which 8-s window inside the 30 s carries UBM's information
(premortem #2: a steering artefact would sit in the last window), and HANDz without the vehicle block."""
import os, sys, json
import numpy as np
sys.argv = [sys.argv[0]]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analysis as A
D = A.load_group("primary")
for d in D:
    nseg = len(d["y"])
    for arm in ("small", "base"):
        m = np.load(f"{A.EMB}/{d['rid']}__{arm}.npz")["mu"]; ref = m[nseg * 4:]
        seg = m[:nseg * 4].reshape(nseg, 4, -1)
        for k in range(4):
            d["embz"][f"{arm}_w{k}"] = (seg[:, k] - ref.mean(0)) / (ref.std(0) + 1e-6)
out = {}
for arm in ("small", "base"):
    for k in range(4):
        per, pooled = A.lodo(D, dict(ubm=f"{arm}_w{k}"))
        out[f"{arm}z alone, window {k} (starts {[-30,-22,-14,-8][k]} s)"] = round(float(np.mean(list(per.values()))), 4)
        print(arm, k, out[f"{arm}z alone, window {k} (starts {[-30,-22,-14,-8][k]} s)"], flush=True)
NOVEH = A.EYE + A.EEGF + A.CTX
a, _ = A.lodo(D, dict(hand="Hz", cols=NOVEH, ubm="small")); b, _ = A.lodo(D, dict(hand="Hz", cols=NOVEH))
c = A.paired(a, b, D); out["small+HANDz(no vehicle) vs HANDz(no vehicle)"] = {k: c[k] for k in ("a", "b", "delta", "ci", "p_signflip")}
json.dump(out, open(f"{A.ROOT}/results/exploratory.json", "w"), indent=1); print(json.dumps(out))
