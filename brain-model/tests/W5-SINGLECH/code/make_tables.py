"""make_tables.py <RES> -> RES/tables.md: every number in readable tables (from summary.json, scores.csv, null/)."""
import json, sys
import pandas as pd
RES = sys.argv[1] if len(sys.argv) > 1 else "DATA_DIR/w5/results"
S = json.load(open(f"{RES}/summary.json")); sc = pd.read_csv(f"{RES}/scores.csv")
f = lambda x: f"{x:+.3f}"
ci = lambda c: f"[{c[0]:+.3f}, {c[1]:+.3f}]"
L = ["# W5 single-channel sleep: tables", "", "All kappas: pooled over held-out scored windows (<= 40 per stage per night), 5-fold night-held-out CV, "
     "+-2-epoch context for every block, label-free whole-night z statistics. CIs: night bootstrap B = 2000.", ""]
L += ["## Primary (condition A = F4-M1 only; Holm over 2)", "", "| dataset | nights | κ HANDz | κ UBMz-b+HANDz | Δ [95% CI] | p | Holm p | null p (reps) | pass |", "|---|---|---|---|---|---|---|---|---|"]
for ds, c in S["family"].items():
    nl = S["null"].get(ds, {})
    L.append(f"| {ds} | {S['n_nights'][ds]} | {c['kappa_b']:.3f} | {c['kappa_a']:.3f} | **{f(c['delta'])} {ci(c['ci'])}** | {c['p']:.4f} | {c['p_holm']:.4f} | "
             f"{nl.get('p', float('nan')):.3f} ({nl.get('reps', 0)}) | {'yes' if c['pass'] and nl.get('p', 1) < 0.05 else 'no'} |")
L += ["", "Shuffled-label null: " + "; ".join(f"{ds}: mean {v['null_mean']:+.3f}, SD {v['null_sd']:.3f}, 95th pct {v['null_p95']:+.3f}, observed {v['observed']:+.3f}, p {v['p']:.3f}" for ds, v in S["null"].items()), ""]
L += ["## Secondary family (Holm over 8)", "", "| test | dataset | Δ [95% CI] | p | Holm p |", "|---|---|---|---|---|"]
for c in S["secondary"]:
    L.append(f"| {c['name']} | {c['ds']} | {f(c['delta'])} {ci(c['ci'])} | {c['p']:.4f} | {c['p_holm']:.4f} |")
L += ["", "## Kill tests (fire if they fire in either primary dataset)", ""]
for ds, k in S["kills"].items():
    L.append(f"**{ds}**")
    L.append(f"- K1 PERMz: PERMz-b+HANDz − HANDz = {f(k['K1_PERMz']['permz_gain']['delta'])} {ci(k['K1_PERMz']['permz_gain']['ci'])}; S3 p = {k['K1_PERMz']['s3_p']:.4f} → fires: {k['K1_PERMz']['fires']}")
    k2 = k["K2_one_or_two_subjects"]
    L.append(f"- K2 drop {', '.join(k2['dropped'])} (per-night Δ {', '.join(f(x) for x in k2['dropped_deltas'])}): Δ = {f(k2['after_drop']['delta'])} {ci(k2['after_drop']['ci'])}; share of nights > 0 = {k2['share_nights_positive']:.2f}; median night Δ = {f(k2['median_night_delta'])} → fires: {k2['fires']}")
    k3 = k["K3_central_channel"]
    L.append(f"- K3 C4-M1 only: Δ = {f(k3['central']['delta'])} {ci(k3['central']['ci'])} (κ HANDz {k3['central']['kappa_b']:.3f}) → fires: {k3['fires']}")
    k4 = k["K4_time_of_night"]
    L.append(f"- K4 with TIME in both arms: Δ = {f(k4['with_time']['delta'])} {ci(k4['with_time']['ci'])}; TIME-only κ = {k4['time_only_kappa']:.3f} → fires: {k4['fires']}")
    L.append("")
L += ["## Mechanical verdict", "", "```", json.dumps(S["mechanical"], indent=1), "```", ""]
L += ["## Per-stage F1: UBMz-b+HANDz vs HANDz, every condition", "", "| dataset | condition | W | N1 | N2 | N3 | REM |", "|---|---|---|---|---|---|---|"]
for ds, d in S["f1"].items():
    for name, st in d.items():
        cond = name.split("[")[1].rstrip("]")
        L.append(f"| {ds} | {cond} | " + " | ".join(f"{st[s]['delta']:+.3f} {ci(st[s]['ci'])}" for s in ["W", "N1", "N2", "N3", "REM"]) + " |")
L += ["", "## Gains by condition and other descriptive contrasts (no correction)", "", "| dataset | contrast | κ a | κ b | Δ [95% CI] | p |", "|---|---|---|---|---|---|"]
for c in S["extra"]:
    if "name" in c:
        L.append(f"| {c['ds']} | {c['name']} | {c['gain_1']:+.3f} | {c['gain_2']:+.3f} | {f(c['delta'])} {ci(c['ci'])} | {c['p']:.4f} |")
    else:
        L.append(f"| {c['ds']} | {c['a']} − {c['b']} | {c['kappa_a']:.3f} | {c['kappa_b']:.3f} | {f(c['delta'])} {ci(c['ci'])} | {c['p']:.4f} |")
L += ["", "## Every arm (kappa [95% CI], balanced accuracy, per-stage F1)", ""]
for ds in sc.ds.unique():
    L += [f"### {ds}", "", "| condition | arm | κ [CI] | bal. acc | F1 W | N1 | N2 | N3 | REM |", "|---|---|---|---|---|---|---|---|---|"]
    for _, r in sc[sc.ds == ds].iterrows():
        L.append(f"| {r.cond} | {r.arm} | {r.kappa:.3f} [{r.ci_lo:.3f}, {r.ci_hi:.3f}] | {r.balacc:.3f} | {r.f1_W:.3f} | {r.f1_N1:.3f} | {r.f1_N2:.3f} | {r.f1_N3:.3f} | {r.f1_REM:.3f} |")
    L.append("")
open(f"{RES}/tables.md", "w").write("\n".join(L) + "\n")
print("wrote", f"{RES}/tables.md", len(L), "lines")
