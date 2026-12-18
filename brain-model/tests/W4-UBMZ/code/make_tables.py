"""make_tables.py [--dry] : results/summary.json + scores.csv -> results/tables.md (readable tables of every number)."""
import json, sys
import pandas as pd
RES = "DATA_DIR/w5/results" + ("_dry" if "--dry" in sys.argv else "")
S = json.load(open(f"{RES}/summary.json")); sc = pd.read_csv(f"{RES}/scores.csv")
L = ["# W4 UBMz sleep confirmation: tables", "", f"Nights: {S['n_nights']}; scored windows: {S['n_windows']}.", ""]
f = lambda c: f"{c['delta']:+.3f} [{c['ci'][0]:+.3f}, {c['ci'][1]:+.3f}]"
L += ["## Primary (Holm over 2)", "", "| dataset | κ UBMz-b+HANDz | κ HANDz | Δ [95% CI] | p | Holm p | pass |", "|---|---|---|---|---|---|---|"]
for ds, c in S["family"].items():
    L.append(f"| {ds} | {c['kappa_a']:.3f} | {c['kappa_b']:.3f} | {f(c)} | {c['p']:.4f} | {c['p_holm']:.4f} | {'yes' if c['pass'] else 'no'} |")
L += ["", "## Shuffled-label null (primary)", "", "| dataset | reps | observed Δ | null mean | null 95th | p |", "|---|---|---|---|---|---|"]
for ds, n in S["null"].items():
    L.append(f"| {ds} | {n['reps']} | {n['observed']:+.4f} | {n['null_mean']:+.4f} | {n['null_p95']:+.4f} | {n['p']:.4f} |")
L += ["", "## Secondary family (Holm over 6)", "", "| test | dataset | κ a | κ b | Δ [95% CI] | p | Holm p | pass |", "|---|---|---|---|---|---|---|---|"]
for c in S["secondary"]:
    L.append(f"| {c['name']} | {c['ds']} | {c['kappa_a']:.3f} | {c['kappa_b']:.3f} | {f(c)} | {c['p']:.4f} | {c['p_holm']:.4f} | {'yes' if c['pass'] else 'no'} |")
L += ["", "## Kill tests", ""]
for ds, k in S["kills"].items():
    L.append(f"**{ds}**")
    L.append(f"- K1 PERMz: PERMz-b+HANDz − HANDz = {f(k['K1_PERMz']['permz_gain'])}; S2 p = {k['K1_PERMz']['s2_p']:.4f} → fires: {k['K1_PERMz']['fires']}")
    k2 = k["K2_one_or_two_nights"]
    L.append(f"- K2: dropped {k2['dropped']} (per-night Δ {[round(x, 3) for x in k2['dropped_deltas']]}); after drop Δ = {f(k2['after_drop'])}; share of nights with Δ > 0 = {k2['share_nights_positive']:.2f}; median per-night Δ = {k2['median_night_delta']:+.3f} → fires: {k2['fires']}")
    k3 = k["K3_first_hour_leak"]
    L.append(f"- K3 first hour: κ {k3['hour']['kappa_a']:.3f} vs {k3['hour']['kappa_b']:.3f}, Δ = {f(k3['hour'])}, ratio to primary = {k3['ratio_to_primary']:.2f} → fires: {k3['fires']}")
    k4 = k["K4_EOG_EMG"]
    L.append(f"- K4 EOG/EMG: UBMz-b+HANDz+EXGz − HANDz+EXGz = {f(k4['with_exg'])} → fires: {k4['fires']}")
    L.append("")
L += ["## Per-stage F1", ""]
for ds, blocks in S["f1"].items():
    for name, d in blocks.items():
        L.append(f"**{ds}: {name}**  " + "; ".join(f"{s}: {v['f1_a']:.3f} vs {v['f1_b']:.3f} ({v['delta']:+.3f} [{v['ci'][0]:+.3f}, {v['ci'][1]:+.3f}])" for s, v in d.items()))
        L.append("")
L += ["## Extra contrasts (descriptive)", "", "| dataset | N | a | b | κ a | κ b | Δ [95% CI] |", "|---|---|---|---|---|---|---|"]
for c in S["extra"]:
    L.append(f"| {c['ds']} | {c['N']} | {c['a']} | {c['b']} | {c['kappa_a']:.3f} | {c['kappa_b']:.3f} | {f(c)} |")
L += ["", "## Every arm (kappa from pooled confusion; N=4 is the mean over 20 draws)", ""]
for ds in sc.ds.unique():
    L += [f"### {ds}", "", "| arm | z-source | N | κ | 95% CI | bal. acc | F1 W | N1 | N2 | N3 | REM |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for _, r in sc[sc.ds == ds].sort_values(["N", "zsrc", "arm"]).iterrows():
        L.append(f"| {r.arm} | {r.zsrc} | {r.N} | {r.kappa:.3f} | [{r.ci_lo:.3f}, {r.ci_hi:.3f}] | {r.balacc:.3f} | {r.f1_W:.3f} | {r.f1_N1:.3f} | {r.f1_N2:.3f} | {r.f1_N3:.3f} | {r.f1_REM:.3f} |")
    L.append("")
X = S.get("crosslab", {})
if X.get("transfer"):
    L += ["## Bonus: cross-lab transfer (train on all of one dataset, test on the other)", "", "| arm | z-source | train → test | κ [95% CI] |", "|---|---|---|---|"]
    for t in X["transfer"]:
        L.append(f"| {t['arm']} | {t['zsrc']} | {t['train']} → {t['test']} | {t['kappa']:.3f} [{t['ci'][0]:.3f}, {t['ci'][1]:.3f}] |")
    L += ["", "## Bonus: lab identification AUC (grouped 5-fold over nights)", "", "| features | z-source | AUC |", "|---|---|---|"]
    for t in X["labid"]:
        L.append(f"| {t['arm']} | {t['zsrc']} | {t['auc']:.3f} |")
L += ["", f"Mechanical verdict: **{S['mechanical']['verdict']}** ({json.dumps(S['mechanical'])})"]
open(f"{RES}/tables.md", "w").write("\n".join(L) + "\n")
print("wrote", f"{RES}/tables.md", len(L), "lines")
