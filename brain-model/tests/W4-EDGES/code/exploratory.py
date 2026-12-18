"""exploratory.py (NOT pre-registered; added after seeing that OLD-B's gain sits in N3, where per-night
z-scoring hurt HANDz): boring twin = raw HAND and HANDz together. Does UBM still add over HAND+HANDz?"""
import os, sys, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analyze as A
A.BLOCKS["HAND+HANDz"] = ["hand", "handz"]
A.BLOCKS["B+HAND+HANDz"] = ["base", "hand", "handz"]
out = {}
for g in A.GROUPS:
    D = A.load_group(g)
    for arm in ("HAND+HANDz", "B+HAND+HANDz"):
        A.run_cell(D, g, "stage5", arm)
    a, b = np.load(A.cell_path(g, "stage5", "B+HAND+HANDz")), np.load(A.cell_path(g, "stage5", "HAND+HANDz"))
    d = A.metric(a["y"], a["P"], "stage5") - A.metric(a["y"], b["P"], "stage5")
    bs = A.boot_delta(a["y"], a["P"], b["P"], a["person"], "stage5")
    out[g] = dict(kappa_hand_handz=A.metric(b["y"], b["P"], "stage5"), kappa_b_hand_handz=A.metric(a["y"], a["P"], "stage5"), delta=d, **bs)
    print(g, json.dumps(out[g]), flush=True)
json.dump(out, open(f"{A.ROOT}/results/exploratory_hand_plus_handz.json", "w"), indent=1)
