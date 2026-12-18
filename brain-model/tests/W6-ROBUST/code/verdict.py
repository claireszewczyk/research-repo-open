"""verdict.py : apply the pre-registered decision rules across both labs (Holm over D1, D2; intersection-union
over labs; PERM requirement; kill tests K1, K2, K4; K3 downgrade). Writes results/verdict_mechanical.json and
results/tables.md."""
import json

import numpy as np
import pandas as pd

RES = "DATA_DIR/w6/results"
LABS = ["HMC", "ZAN"]
MARGIN = 0.02
r = {lab: json.load(open(f"{RES}/{lab}/results.json")) for lab in LABS}
out = {"primary_probe": {lab: r[lab]["primary_probe"] for lab in LABS}, "contrasts": {}}
ps = {}
for name in ["D1", "D2"]:
    e = {lab: r[lab]["contrasts"][f"{name}|{r[lab]['primary_probe']}"] for lab in LABS}
    p_iu = max(e[lab]["p_D_le_margin"] for lab in LABS)
    ps[name] = p_iu
    out["contrasts"][name] = dict(
        arm=e["HMC"]["arm"], vs=e["HMC"]["vs"], p_intersection_union=p_iu,
        per_lab={lab: dict(D=e[lab]["D"], CI=[e[lab]["D_lo"], e[lab]["D_hi"]], p=e[lab]["p_D_le_margin"],
                           E=e[lab]["E_ubm_minus_perm"], p_E=e[lab]["p_E_le_0"], D_perm=e[lab]["D_perm"],
                           abs_diff=e[lab]["abs_damaged_kappa_diff"], perm_null_p=e[lab]["perm_null_p"],
                           K2_gap=e[lab]["K2_gap_arm_minus_HANDrob"], K4=e[lab]["K4"],
                           LOTO_min_lo90=min(v["lo90"] for v in e[lab]["LOTO"].values())) for lab in LABS},
        point_ge_margin_both=all(e[lab]["D"] >= MARGIN for lab in LABS),
        pass_one_lab=[lab for lab in LABS if e[lab]["p_D_le_margin"] < 0.05])
# Holm over the two contrasts
order = sorted(ps, key=ps.get)
alive = True
for i, name in enumerate(order):
    thr = 0.05 / (len(order) - i)
    passed = alive and ps[name] < thr
    out["contrasts"][name]["holm_threshold"] = thr
    out["contrasts"][name]["holm_pass"] = bool(passed)
    alive = alive and passed
calls = {}
for name, c in out["contrasts"].items():
    pl = c["per_lab"]
    if c["holm_pass"]:
        k1 = not all(pl[lab]["p_E"] < 0.05 and pl[lab]["E"] > 0 for lab in LABS)
        k2 = all(pl[lab]["K2_gap"] <= 0.01 for lab in LABS)
        k4 = any(pl[lab]["K4"]["lo90"] <= MARGIN for lab in LABS)
        k3 = any(pl[lab]["LOTO_min_lo90"] <= MARGIN for lab in LABS)
        t3 = any(pl[lab]["abs_diff"] < 0 for lab in LABS)
        if k1 or k2 or k4:
            call = "KILLED"
        elif k3:
            call = "WEAK"
        else:
            call = "STRONG"
        c.update(K1_fires=k1, K2_fires=k2, K4_fires=k4, K3_downgrade=k3, T3_abs_disagrees=t3)
    elif c["pass_one_lab"] or c["point_ge_margin_both"]:
        call = "WEAK"
    else:
        call = "NULL"
    c["call"] = call
    calls[name] = call
rank = ["STRONG", "WEAK", "KILLED", "NULL"]
out["overall_mechanical"] = min(calls.values(), key=lambda x: rank.index(x)) if "STRONG" in calls.values() or "WEAK" in calls.values() \
    else ("KILLED" if "KILLED" in calls.values() else "NULL")
json.dump(out, open(f"{RES}/verdict_mechanical.json", "w"), indent=1, default=float)

# tables
L = []
for lab in LABS:
    s = pd.read_csv(f"{RES}/{lab}/arm_summary.csv")
    pp = r[lab]["primary_probe"]
    L.append(f"\n### {lab} ({r[lab]['n_nights']} nights; primary probe {pp}; clean HANDz kappa LR {r[lab]['clean_kappa_HANDz']['LR']:.3f}, LGBM {r[lab]['clean_kappa_HANDz']['LGBM']:.3f})\n")
    cols = ["arm", "probe", "clean_kappa", "A", "R", "R_lo", "R_hi"] + [c for c in s.columns if c.startswith("R_") and c not in ("R_lo", "R_hi")]
    t = s[cols].copy()
    L.append(t.round(3).to_markdown(index=False))
    for name in ["D1", "D2"]:
        for pk in ["LR", "LGBM"]:
            e = r[lab]["contrasts"][f"{name}|{pk}"]
            L.append(f"\n- **{name} ({e['arm']} − {e['vs']}), {pk}{' (primary)' if pk == pp else ''}:** D = {e['D']:+.3f} "
                     f"[{e['D_lo']:+.3f}, {e['D_hi']:+.3f}], P(D ≤ 0.02) = {e['p_D_le_margin']:.3f}, arm-swap null p = {e['perm_null_p']:.3f}; "
                     f"UBM − PERM = {e['E_ubm_minus_perm']:+.3f} (P ≤ 0: {e['p_E_le_0']:.3f}); PERM arm − HANDz = {e['D_perm']:+.3f}; "
                     f"absolute damaged-kappa diff = {e['abs_damaged_kappa_diff']:+.3f} [{e['abs_lo']:+.3f}, {e['abs_hi']:+.3f}]; "
                     f"clean diff = {e['clean_diff']:+.3f}; arm − HANDrob retention = {e['K2_gap_arm_minus_HANDrob']:+.3f}; "
                     f"K4 D = {e['K4']['D']:+.3f} (lo90 {e['K4']['lo90']:+.3f})")
            L.append("  - per type D: " + ", ".join(f"{t} {v['D']:+.3f} [{v['lo']:+.3f}, {v['hi']:+.3f}]" for t, v in e["per_type_D"].items()))
open(f"{RES}/tables.md", "w").write("\n".join(L) + "\n")
print(json.dumps({k: (v["call"], round(v["p_intersection_union"], 4)) for k, v in out["contrasts"].items()}), out["overall_mechanical"])
