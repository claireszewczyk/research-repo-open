"""Turn results.json into a markdown summary and apply the pre-registered verdict rules mechanically."""
import json, sys
R = json.load(open(sys.argv[1])); T = R["tests"]; ru = R["runs"]
f = lambda d: f"{d['diff']:+.4f} [{d['ci'][0]:+.4f}, {d['ci'][1]:+.4f}] p={d['p_one_sided']:.4f} n={d['n']}"
out = ["# Summary (auto-generated from results.json)", "",
       f"Windows {R['n_windows']}, mice {R['n_mice']}, labs {R['labs']}, classes (W,NREM,REM) {R['class_counts']}, transition-adjacent {R['n_trans']}", "",
       "## Mean per-mouse kappa / macro-F1 (leave-one-lab-out)", "", "| Feature set | kappa | macro-F1 | REM F1 | pooled kappa |", "|---|---|---|---|---|"]
for k, v in ru.items():
    if k.startswith("rat:"): continue
    out.append(f"| {k} | {v['kappa']:.4f} | {v['macro_f1']:.4f} | {v.get('f1_REM', float('nan')):.4f} | {v.get('pooled_kappa', float('nan')):.4f} |")
out += ["", "## Holm family", ""]
for k in ["P1_UBM+HAND_vs_HAND_kappa", "P2_UBM+HAND_vs_PERM+HAND_kappa", "P3_rat_UBM+HANDz_vs_HANDz_auc"]:
    if k in T: out.append(f"- {k}: {f(T[k])}, Holm p={T['holm'].get(k, float('nan')):.4f}")
out += ["", "## Paired comparisons (A - B), per-mouse, bootstrap 95% CI", ""]
for k, v in T.items():
    if isinstance(v, dict) and "kappa" in v and isinstance(v["kappa"], dict):
        out.append(f"### {k}")
        for m, d in v.items(): out.append(f"- {m}: {f(d)}")
sw = T["K_position_sweep"]
out += ["", "## K1 position sweep (UBM@pos+HAND - HAND, kappa)", ""] + [f"- {p}: {f(v['gain'])}; UBM alone {v['ubm_alone_kappa']:.4f}" for p, v in sw["by_position"].items()]
out += [f"- CI>0 at {sw['n_ci_above_0']}/8; gain>0 at {sw['n_gain_positive']}/8; range {sw['range_gain']:.4f}"]
s = T["K_site_per_lab_gain"]
out += ["", "## K2 site", "", f"- per-lab gain: { {k: round(v, 4) for k, v in s['per_lab'].items()} }; labs positive {s['n_labs_positive']}/5; best lab {s['best_lab']}",
        f"- drop best lab: {f(s['drop_best_lab'])}", f"- lab decoding bacc: {T['K_site_fingerprint_lab_decoding_bacc']}"]
nl = T["K_shuffled_label_null"]
out += ["", "## K5 shuffled-label null", "", f"- {nl}"]
if "P3_rat_UBM+HANDz_vs_HANDz_auc" in T:
    out += ["", "## Rats (second dataset)", ""] + [f"- {k}: {v}" for k, v in ru.items() if k.startswith("rat:")] + [f"- UBM+HANDz vs PERM+HANDz: {f(T['rat_UBM+HANDz_vs_PERM+HANDz_auc'])}", f"- rats used: {T['rat_n']}"]

# ---- verdict rules (docs/preregistration.md) ----
P1, P2 = T["P1_UBM+HAND_vs_HAND_kappa"], T["P2_UBM+HAND_vs_PERM+HAND_kappa"]; H = T["holm"]; G = P1["diff"]
c = T["UBM+HAND_vs_HAND"]
rem_only = c["f1_REM"]["ci"][0] > 0 and c["kappa_WN"]["ci"][0] <= 0
trans_only = c["acc_trans"]["ci"][0] > 0 and c["acc_stable"]["ci"][0] <= 0
spec_ge = ru["SPEC+HAND"]["kappa"] >= ru["UBM+HAND"]["kappa"]
uspec = T["UBM+SPEC+HAND_vs_SPEC+HAND"]["kappa"]
p3 = T.get("P3_rat_UBM+HANDz_vs_HANDz_auc")
reasons = []
if R["n_mice"] < 60: v = "BLOCKED"
elif H["P1_UBM+HAND_vs_HAND_kappa"] >= 0.05 or G < 0.005:
    v = "NULL"; reasons.append(f"P1 Holm p={H['P1_UBM+HAND_vs_HAND_kappa']:.4f}, G={G:+.4f}")
else:
    kills = []
    if P2["diff"] <= 0: kills.append("PERM gains as much (P2 diff <= 0)")
    if sw["n_ci_above_0"] <= 3: kills.append(f"position sweep CI>0 at only {sw['n_ci_above_0']}/8")
    if s["n_labs_positive"] <= 3 and s["drop_best_lab"]["ci"][0] <= 0: kills.append("one lab carries it")
    if nl["p"] >= 0.05: kills.append("inside shuffled-label null")
    if spec_ge: kills.append("SPEC+HAND >= UBM+HAND")
    if kills: v = "KILLED"; reasons += kills
    else:
        strong = [H["P1_UBM+HAND_vs_HAND_kappa"] < .05, H["P2_UBM+HAND_vs_PERM+HAND_kappa"] < .05, G >= 0.02, sw["n_ci_above_0"] >= 7,
                  s["n_labs_positive"] >= 4, s["drop_best_lab"]["ci"][0] > 0, nl["p"] < 0.05, not rem_only, not trans_only,
                  uspec["ci"][0] > 0, (p3 is None) or p3["diff"] > 0]
        names = ["P1 Holm", "P2 Holm", "G>=0.02", "sweep>=7/8", ">=4/5 labs", "drop-best-lab CI>0", "null", "not REM-only",
                 "not transitions-only", "UBM adds to SPEC+HAND", "P3>0"]
        v = "STRONG" if all(strong) else "WEAK"; reasons += [f"fails: {n}" for n, ok in zip(names, strong) if not ok]
out += ["", "## Mechanical verdict", "", f"**{v}**", ""] + [f"- {r}" for r in reasons] + [f"- REM-only: {rem_only}; transitions-only: {trans_only}"]
print("\n".join(out))
