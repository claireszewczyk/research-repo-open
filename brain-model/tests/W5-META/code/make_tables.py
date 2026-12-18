"""make_tables.py: readable tables (results/tables.md) from results/summary.json, scores.csv, per_lab_contrasts.csv."""
import json
import pandas as pd
R = "DATA_DIR/w5m/results"
S = json.load(open(f"{R}/summary.json"))
sc = pd.read_csv(f"{R}/scores.csv"); pl = pd.read_csv(f"{R}/per_lab_contrasts.csv")
L = []
f = lambda x: f"{x:+.3f}"
ci = lambda c: f"[{c[0]:+.3f}, {c[1]:+.3f}]"
L.append(f"# Tables\n\nMechanical verdict: **{S['verdict_mechanical']}**. Labs: {', '.join(S['labs'])}.\n")
p = S["primary"]
L.append("## Primary\n")
L.append(f"- P1 pooled Δκ(A1 − A0) = {f(p['pooled'])}, 95% HKSJ {ci(p['ci_hk'])}, DL-z {ci(p['ci_dl'])}, 90% HKSJ {ci(p['ci_hk90'])}; I² = {p['I2']:.2f}, τ² = {p['tau2']:.2e}, Q = {p['Q']:.2f}. P1 pass: {p['P1_pass']} (DL-z: {p['P1_pass_DLz']}).")
q = S["pooled"]["P2_A1-A3"]
L.append(f"- P2 pooled κ(A1) − κ(A3) [UBM vs PERM] = {f(q['mu'])}, 95% HKSJ {ci(q['ci_hk'])}. P2 pass: {p['P2_pass']}.")
L.append(f"- Equivalence (SESOI 0.015): {p['equivalence']}\n")
L.append("## Pooled contrasts (all)\n\n| contrast | pooled | 95% HKSJ | DL-z | p (HKSJ) | I² |\n|---|---|---|---|---|---|")
for k, m in S["pooled"].items():
    L.append(f"| {k} | {f(m['mu'])} | {ci(m['ci_hk'])} | {ci(m['ci_dl'])} | {m['p_hk']:.4f} | {m['I2']:.2f} |")
L.append("\n## Secondary (Holm over 8)\n\n| test | pooled | 95% HKSJ | p | p Holm |\n|---|---|---|---|---|")
for k, m in S["secondary"].items():
    L.append(f"| {k} | {f(m['mu'])} | {ci(m['ci_hk'])} | {m['p_hk']:.4f} | {m['p_holm']:.4f} |")
L.append("\n## Kill tests\n\n| kill | fires | value |\n|---|---|---|")
kv = S["kill_values"]
vals = {"K1_perm": f"P2 {ci(q['ci_hk'])}; Δ(PERM-b) {f(S['pooled']['PERMb_A3-A0']['mu'])}", "K2_tunedGBM": f"S4 {kv['S4']}", "K3_N3_few_people": f"F1 gains {kv['F1_gains']}; leave-top-2 {kv['leave_top2']:+.3f}",
        "K4_EXG": f"{kv['K4']:+.3f}", "K5_time": f"{kv['K5']:+.3f}", "K6_one_lab": f"LOLO {kv['lolo']}"}
for k, v in S["kills"].items():
    L.append(f"| {k} | {v} | {vals[k]} (threshold ½·Δ_P = {kv['half_primary']:+.4f}) |")
L.append("\n## Per-lab primary and twins (Δκ vs A0, subject bootstrap 95% CI)\n\n| contrast | lab | n | Δκ | 95% CI |\n|---|---|---|---|---|")
for _, r in pl[pl.contrast.isin(["P1_A1-A0", "P2_A1-A3", "PERMb_A3-A0", "S8_A2-A0", "S7_A5-A0", "S4_G1-G0", "K4_E1-E0", "K5_T1-T0"])].iterrows():
    L.append(f"| {r.contrast} | {r.lab} | {'' if pd.isna(r.get('n_people')) else int(r.n_people)} | {r.d:+.3f} | [{r.lo:+.3f}, {r.hi:+.3f}] |")
L.append("\n## Kappa per arm per lab\n")
piv = sc.pivot(index="arm", columns="lab", values="kappa").round(3)
L.append(piv.to_markdown())
L.append("\n## Per-stage F1, A0 vs A1\n")
L.append(sc[sc.arm.isin(["A0", "A1"])][["lab", "arm"] + [c for c in sc.columns if c.startswith("F1_")]].round(3).to_markdown(index=False))
L.append("\n## Concentration\n")
for lab, c in S["concentration"].items():
    L.append(f"- {lab}: median per-person Δκ {c['median_person_d']:+.3f} (IQR {c['iqr'][0]:+.3f} to {c['iqr'][1]:+.3f}), {100*c['frac_pos']:.0f}% of people > 0; top-2 people Δ {[round(x,3) for x in c['top2_d']]}; lab Δ without them {c['lab_d_without_top2']:+.3f}; min over all leave-two-out pairs {c['min_over_all_pairs']:+.3f}")
m = S["leave_top2_pooled"]; L.append(f"- Pooled leave-top-two-out: {f(m['mu'])} {ci(m['ci_hk'])}")
L.append("\n## Leave one lab out (primary)\n")
for lab, m in S["lolo"].items():
    L.append(f"- without {lab}: {f(m['mu'])} {ci(m['ci_hk'])}")
L.append("\n## Shuffled-label null (D9 reduced pipeline: one split, max_iter 100; Δκ A1 − A0 with stages permuted within person)\n")
for lab, n in S["null"].items():
    L.append(f"- {lab}: {n['reps']} reps, null mean {n['mean']:+.4f} (sd {n['sd']:.4f}, 95th pct {n['q95']:+.4f}); observed (same reduced pipeline) {n['obs_reduced_pipeline']:+.3f}; p = {n['p']:.4f}")
open(f"{R}/tables.md", "w").write("\n".join(L) + "\n")
print("\n".join(L))
