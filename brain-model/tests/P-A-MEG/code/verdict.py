"""Mechanical application of the preregistered decision rule to results/<ds>_summary.json."""
import json, os, sys
sys.path.insert(0, os.path.dirname(__file__)); from common import ROOT
dss = ["ds000117", "ds006012"]; S = {d: json.load(open(os.path.join(ROOT, "results", f"{d}_summary.json"))) for d in dss}
p = {d: S[d]["primary"]["p_signflip"] for d in dss}
order = sorted(dss, key=lambda d: p[d]); holm = {}; run = 0
for i, d in enumerate(order):
    run = max(run, min(1, p[d] * (len(dss) - i))); holm[d] = run
out = {}
for d in dss:
    s = S[d]; pr = s["primary"]; k = s.get("kills", {})
    crit = {"holm_p<0.05": holm[d] < 0.05, "delta>=0.010": pr["delta"] >= 0.010,
            "p_null<0.05": s.get("null", {}).get("p_null", 1) < 0.05,
            "UBM>PERM (p<0.05)": s["ubm_vs_perm"]["delta"] > 0 and s["ubm_vs_perm"]["p_signflip"] < 0.05,
            "delta(UBM+H)>delta(PERM+H)": pr["delta"] > s["perm_plus_hand"]["delta"]}
    kills = {"K1_perm": not (crit["UBM>PERM (p<0.05)"] and crit["delta(UBM+H)>delta(PERM+H)"]),
             "K3_eog_ecg": k.get("K3_resid_delta", pr["delta"]) < pr["delta"] / 2 if pr["delta"] > 0 else None,
             "K4_drop_top3": k.get("K4_drop_top3", 1) <= 0, "K5_runs": k.get("K5_run_heldout_delta", 1) <= 0}
    out[d] = dict(delta=pr["delta"], p=p[d], holm_p=holm[d], criteria=crit, passes=all(crit.values()), kills_fired=kills,
                  weak_signal=pr["delta"] > 0 and p[d] < 0.05)
np_ = sum(o["passes"] for o in out.values())
killed = any(o["passes"] and any(v for kk, v in o["kills_fired"].items() if kk != "K1_perm" and v) for o in out.values())
if np_ == 2 and not killed: v = "STRONG"
elif killed: v = "KILLED"
elif np_ == 1 or all(o["weak_signal"] for o in out.values()): v = "WEAK"
else: v = "NULL"
out["VERDICT"] = v
json.dump(out, open(os.path.join(ROOT, "results", "verdict_mechanical.json"), "w"), indent=1)
print(json.dumps(out, indent=1))
