"""POST HOC (D4): unwhitened PCA target for selected arms."""
import sys, os, json, numpy as np
sys.path.insert(0, os.path.dirname(__file__)); import lib, analyze as A, stage2
class TargetNW(A.Target):
    def fit(self, Y):
        super().fit(Y); self.ts = np.ones_like(self.ts) * float(np.sqrt(((Y - self.m) / self.s @ self.P).var(0).sum())); return self
ds, sub = sys.argv[1], sys.argv[2]; p = f"{A.RES}/posthoc_unwhitened_{ds}_{sub}.json"
if not os.path.exists(p):
    A.Target = TargetNW
    sel = json.load(open(f"{A.RES}/selection.json"))[ds]; recs, sp = A.load(ds, sub); out = {}
    for k in ("best_ubm", "best_hand", "perm_match"):
        r = A.fit_eval(recs, sp, stage2.parse(sel[k])); r.pop("_score"); out[k] = r
    lib.atomic_json(p, out); print(ds, sub, {k: round(v["test50"], 3) for k, v in out.items()}, flush=True)
