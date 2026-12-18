"""K6 temporal-schedule kill test (docs/04_deviations.md D6). Usage: python -I analysis_k6.py <ds>"""
import json, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import analysis as A0

class ArmsTS(A0.Arms):
    def build(self, arm, train, z, nuis=()):
        ts = arm.endswith("-ts") or arm == "TS"
        base = arm[:-3] if arm.endswith("-ts") else arm
        if arm == "TS":
            X = self.ts.reshape(len(self.ts), -1).astype(np.float32)
            return A0.zsub(X, self.g) if z else X
        X = super().build(base, train, False, nuis)
        if ts:
            X = np.hstack([X, self.ts.reshape(len(self.ts), -1).astype(np.float32)])
        return A0.zsub(X, self.g) if z else X

ds = sys.argv[1]
prev = json.load(open(A0.RES / f"analysis_{ds}.json"))
best = prev["primary"]["best_hand"]; bz = best.startswith("HANDz"); clf = best.split("|")[1]
D = A0.load(ds)
rows = np.where(D["meta"]["kind"] == "task")[0]
A = ArmsTS(D, rows); y = A.m["label"].to_numpy()
out = {"best_hand_family": best}
res = {}
for nm, arm, c, z in (("HAND-ts", "HAND-ts", clf, bz), ("UBM+HAND-ts", "UBM+HAND-ts", clf, bz),
                      ("PERM+HAND-ts", "PERM+HAND-ts", clf, bz), ("UBMt+HAND-ts", "UBMt+HAND-ts", "LR", True),
                      ("TS_only|LR", "TS", "LR", bz), ("TS_only|GBM", "TS", "GBM", bz)):
    ba, _ = A0.cv(A, y, arm, c, z, params=[0.1] * 6 if nm.startswith("UBMt") else None)
    res[nm] = ba; out[nm] = float(ba.mean()); print(ds, nm, round(ba.mean(), 4), flush=True)
d6 = res["UBM+HAND-ts"] - res["HAND-ts"]
out["delta6"] = float(d6.mean()); out["p6"] = A0.signflip(d6); out["frac_pos"] = float((d6 > 0).mean())
out["delta6_vs_perm"] = float((res["UBM+HAND-ts"] - res["PERM+HAND-ts"]).mean())
out["p6_vs_perm"] = A0.signflip(res["UBM+HAND-ts"] - res["PERM+HAND-ts"])
dt = res["UBMt+HAND-ts"] - res["HAND-ts"]
out["delta_UBMt_vs_HANDts"] = float(dt.mean()); out["p_UBMt"] = A0.signflip(dt)
out["K6_fires"] = bool(out["delta6"] <= 0 or out["p6"] >= 0.05)
json.dump(out, open(A0.RES / f"k6_{ds}.json", "w"), indent=1)
print(out)
