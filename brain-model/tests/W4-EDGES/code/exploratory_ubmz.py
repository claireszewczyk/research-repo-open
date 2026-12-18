"""exploratory_ubmz.py (NOT pre-registered; D11): UBM embeddings z-scored per recording (over the sampled
epochs of that night). Arms: Bz+HANDz, Bpz+HANDz (PERM twin), Bz+HAND+HANDz; contrasts vs HANDz / HAND+HANDz."""
import os, sys, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analyze as A
A.BLOCKS.update({"HAND+HANDz": ["hand", "handz"], "Bz+HANDz": ["base_z", "handz"], "Bpz+HANDz": ["base_perm_z", "handz"],
                 "Bz+HAND+HANDz": ["base_z", "hand", "handz"]})
def zrec(D, k):
    out = np.empty_like(D[k], dtype=np.float32)
    for r in np.unique(D["rec"]):
        m = D["rec"] == r
        x = D[k][m]
        out[m] = (x - x.mean(0)) / (x.std(0) + 1e-6)
    return out
res = {}
for g in A.GROUPS:
    D = A.load_group(g)
    D["base_z"], D["base_perm_z"] = zrec(D, "base"), zrec(D, "base_perm")
    from joblib import Parallel, delayed
    arms = ["Bz+HANDz", "Bpz+HANDz", "Bz+HAND+HANDz", "HAND+HANDz"]
    Parallel(n_jobs=4, prefer="threads")(delayed(A.run_cell)(D, g, "stage5", a) for a in arms if not os.path.exists(A.cell_path(g, "stage5", a)))
    def c(a):
        return np.load(A.cell_path(g, "stage5", a))
    out = {}
    for a, b in (("Bz+HANDz", "HANDz"), ("Bpz+HANDz", "HANDz"), ("Bz+HANDz", "B+HANDz"), ("Bz+HAND+HANDz", "HAND+HANDz")):
        x, y = c(a), c(b)
        out[f"{a} vs {b}"] = dict(score_a=A.metric(x["y"], x["P"], "stage5"), score_b=A.metric(y["y"], y["P"], "stage5"),
                                  **A.boot_delta(x["y"], x["P"], y["P"], x["person"], "stage5"))
        out[f"{a} vs {b}"]["delta"] = out[f"{a} vs {b}"]["score_a"] - out[f"{a} vs {b}"]["score_b"]
    res[g] = out
    print(g, {k: round(v["delta"], 4) for k, v in out.items()}, flush=True)
json.dump(res, open(f"{A.ROOT}/results/exploratory_ubmz.json", "w"), indent=1)
