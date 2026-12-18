"""Collect every number: Holm families B (18 A/B tests) and C (12 leak tests), damage flags, summary.json.
usage: make_results.py RESULTS_DIR"""
import sys, json, os
import numpy as np, pandas as pd
RD = sys.argv[1]


def holm(p):
    p = np.asarray(p, float); o = np.argsort(p); adj = np.empty_like(p); run = 0
    for k, i in enumerate(o):
        run = max(run, (len(p) - k) * p[i]); adj[i] = min(1.0, run)
    return adj


S = {}
# ---------------- Part A
d = pd.read_csv(f"{RD}/synthetic/synth_damage.csv")
d["damaged"] = (d.retention < 0.80) & (d.loss_ci_lo > 0)
S["A_damage_flags_V0"] = d[(d.variant == "V0")][["route", "family", "slow", "harness", "D_in", "D_proc", "D_UBM", "D_PERM", "retention", "damaged"]].round(3).to_dict("records")
rest = []
for (r, f), g in d.groupby(["route", "family"]):
    g0 = g[(g.variant == "V0") & (g.harness == g.harness.iloc[0]) & ((g.slow.isna()) | (g.slow == 100))]
    if not len(g0) or not g0.damaged.iloc[0]: continue
    lost = g0.D_in.iloc[0] - g0.D_proc.iloc[0]
    for _, row in g.iterrows():
        if row.variant == "V0" and row.harness == g0.harness.iloc[0] and (pd.isna(row.slow) or row.slow == 100): continue
        rest.append(dict(route=r, family=f, variant=row.variant, harness=row.harness, slow=row.slow,
                         restored_frac=(row.D_proc - g0.D_proc.iloc[0]) / lost if lost > 0 else np.nan))
S["A_restoration"] = pd.DataFrame(rest).round(3).to_dict("records")
if os.path.exists(f"{RD}/synthetic/synth_leak.csv"):
    S["C3_synthetic_leak"] = pd.read_csv(f"{RD}/synthetic/synth_leak.csv").round(3).to_dict("records")

# ---------------- Part B family
fam = {}
O = json.load(open(f"{RD}/orca_ab.json")) if os.path.exists(f"{RD}/orca_ab.json") else None
Bt = json.load(open(f"{RD}/battery_ab.json")) if os.path.exists(f"{RD}/battery_ab.json") else None
for v in ["V1", "V2", "V3", "V4", "V5", "V6"]:
    if O and f"UBM_{v}-UBM_V0" in O["vs_V0"]:
        x = O["vs_V0"][f"UBM_{v}-UBM_V0"]; fam[f"orca_primaryAUC_{v}-V0"] = (x["diff"], x["ci"], x["p_two_sided"])
    if Bt:
        for k, lab in [("HUST_within", "HUST_within_rho"), ("Aalborg_cross", "Aalborg_cross_rho")]:
            key = f"{k}_UBM_{v}-V0"
            if key in Bt["vs_V0"]:
                x = Bt["vs_V0"][key]; fam[f"{lab}_{v}-V0"] = (x["diff"], x["ci95"], x["p_two_sided"])
adj = holm([v[2] for v in fam.values()]) if fam else []
S["B_family_holm"] = {k: {"diff": v[0], "ci95": v[1], "p": v[2], "p_holm": float(a)} for (k, v), a in zip(fam.items(), adj)}
S["B_family_size"] = len(fam)

# threshold rule (prereg section 4)
thr = {"orca": 0.03, "HUST": 0.03, "Aalborg": 0.20}
S["B_threshold_hits"] = [k for k, v in S["B_family_holm"].items() if v["p_holm"] < 0.05 and v["diff"] >= thr[k.split("_")[0]]]

# ---------------- Part C family
famc = {}
if O:
    for v, x in O["C1_site_decode_TKW"]["UBM_v_minus_V0"].items(): famc[f"C1_siteBalAcc_UBM_{v}-V0"] = (x["diff"], x["ci"], x["p_two_sided"])
    for v, x in O["C2_sample_rate"]["UBM_v_minus_V0"].items(): famc[f"C2_rateAUC_UBM_{v}-V0"] = (x["diff"], x["ci"], x["p_two_sided"])
adj = holm([v[2] for v in famc.values()]) if famc else []
S["C_family_holm"] = {k: {"diff": v[0], "ci95": v[1], "p": v[2], "p_holm": float(a)} for (k, v), a in zip(famc.items(), adj)}
S["C_family_size"] = len(famc)
# a step "creates a leak" if switching it OFF lowers decodability by >= 0.05 (diff <= -0.05) with Holm p < 0.05
S["C_threshold_hits"] = [k for k, v in S["C_family_holm"].items() if v["p_holm"] < 0.05 and v["diff"] <= -0.05]
json.dump(S, open(f"{RD}/summary.json", "w"), indent=1, default=float)
print(json.dumps({k: S[k] for k in ["B_family_holm", "B_threshold_hits", "C_family_holm", "C_threshold_hits"]}, indent=1, default=float))
