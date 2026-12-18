"""results/all_results.json -> results/tables.md, results/primary_per_night.csv, results/gains.csv"""
import json, os, pandas as pd, numpy as np
R = "DATA_DIR/w4/results"; A = json.load(open(f"{R}/all_results.json")); L = []
f3 = lambda x: "-" if x is None else f"{x:+.3f}" if isinstance(x, float) and abs(x) < 1 and x != 0 and False else (f"{x:.3f}" if isinstance(x, (int, float)) else str(x))
def ci(c): return f"[{c[0]:+.3f}, {c[1]:+.3f}]"
L.append(f"# Tables (generated {A['generated']})\n")
L.append("## Primary: within-night AUC, UBM-base + HANDz vs HANDz (wake vs N1)\n")
L.append("| dataset | nights | HANDz | base+HANDz | gain | 95% CI | sign-flip p | Holm p | null p (reps) | null 95th pct | passes |")
L.append("|---|---|---|---|---|---|---|---|---|---|---|")
for ds in ("ds007181", "hmc"):
    a = A[ds]; p = a["primary"]
    L.append(f"| {ds} | {p['n']} | {a['auc']['handz']:.3f} | {a['auc']['base+handz']:.3f} | {p['gain']:+.4f} | {ci(p['ci95'])} | {p['p_signflip_1s']:.4f} | {p['p_holm']:.4f} | "
             f"{p.get('null_p', float('nan')):.3f} ({p.get('null_n', 0)}) | {p.get('null_q95', float('nan')):+.4f} | {p['passes']} |")
L.append("\n## Every arm: mean within-night AUC (wake vs N1)\n")
arms = sorted(set(A["ds007181"]["auc"]) | set(A["hmc"]["auc"]), key=lambda k: -A["ds007181"]["auc"].get(k, 0))
L.append("| arm | ds007181 | HMC |"); L.append("|---|---|---|")
for k in arms: L.append(f"| {k} | {A['ds007181']['auc'].get(k, float('nan')):.3f} | {A['hmc']['auc'].get(k, float('nan')):.3f} |")
L.append("\n## Paired gains (within-night AUC difference, mean over nights)\n")
L.append("| contrast | ds007181 gain [95% CI] p | HMC gain [95% CI] p |"); L.append("|---|---|---|")
rows = []
for k in A["ds007181"]["gains"]:
    a, b = A["ds007181"]["gains"].get(k), A["hmc"]["gains"].get(k)
    s = lambda g: "-" if not g else f"{g['gain']:+.4f} {ci(g['ci95'])} p={g['p_signflip_1s']:.3f}"
    L.append(f"| {k} | {s(a)} | {s(b)} |")
    for ds, g in (("ds007181", a), ("hmc", b)):
        if g: rows.append({"dataset": ds, "contrast": k, "gain": g["gain"], "ci_lo": g["ci95"][0], "ci_hi": g["ci95"][1], "p_signflip_1s": g["p_signflip_1s"], "n": g["n"], "sd": g["sd"]})
pd.DataFrame(rows).to_csv(f"{R}/gains.csv", index=False)
L.append("\n## Kill tests (rules in docs/premortem.md; binding only if the primary passes)\n")
for ds in ("ds007181", "hmc"):
    L.append(f"**{ds}**\n"); L.append("```"); L.append(json.dumps(A[ds]["kill"], indent=1, default=float)); L.append("```")
L.append("\n## Secondary\n")
L.append("| dataset | S1 nights / transitions | latency HANDz | latency base+HANDz | shift (epochs, + = base earlier) [CI] | p | Holm p |"); L.append("|---|---|---|---|---|---|---|")
for ds in ("ds007181", "hmc"):
    s = A[ds].get("S1_onset")
    if s: L.append(f"| {ds} | {s['n_nights']} / {s['n_transitions']} | {s['latency_handz']:.2f} | {s['latency_base_handz']:.2f} | {s['shift_epochs_base_earlier']:+.2f} {ci(s['ci95'])} | {s['p_wilcoxon_1s']:.3f} | {s['p_holm']:.3f} |")
L.append("\n| dataset | N1 F1 HANDz | N1 F1 base+HANDz | gain [CI] | p | Holm p |"); L.append("|---|---|---|---|---|---|")
for ds in ("ds007181", "hmc"):
    s = A[ds].get("S2_N1_F1")
    if s: L.append(f"| {ds} | {s['f1_handz']:.3f} | {s['f1_base_handz']:.3f} | {s['gain']:+.4f} {ci(s['ci95'])} | {s['p_signflip_1s']:.3f} | {s['p_holm']:.3f} |")
L.append(f"\n## Lab identification (balanced accuracy, ds007181 vs HMC, shared channels F4/C4/C3/O2)\n\n{json.dumps(A['lab_id_balanced_acc'])}\n")
open(f"{R}/tables.md", "w").write("\n".join(L))
pn = []
for ds in ("ds007181", "hmc"):
    for n, v in A[ds]["primary"]["per_night"].items(): pn.append({"dataset": ds, "night": n, "gain_base_handz_minus_handz": v})
pd.DataFrame(pn).to_csv(f"{R}/primary_per_night.csv", index=False)
print("\n".join(L[:12]))
