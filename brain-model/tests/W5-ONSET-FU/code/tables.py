"""W5: results/all_results.json -> results/tables.md, results/primary_per_night.csv, results/gains.csv (adapted from W4 tables.py)"""
import json, os, sys, pandas as pd, numpy as np
R = os.environ.get("DRY_OUT", "/tmp/w4dry") if os.environ.get("DRY") == "1" else "DATA_DIR/w5f/results"
A = json.load(open(f"{R}/all_results.json")); L = []
DS = [d for d in ("ds005207", "ds007181", "hmc") if d in A]
NAME = {"ds005207": "Surrey ds005207", "ds007181": "ds007181", "hmc": "HMC (replication)"}
def ci(c): return f"[{c[0]:+.3f}, {c[1]:+.3f}]"
def fnum(x, f="{:.3f}"): return "-" if x is None or (isinstance(x, float) and np.isnan(x)) else f.format(x)
L.append(f"# Tables (generated {A['generated']})\n")
L.append(f"Mechanical verdict: **{A['verdict_mechanical']['verdict']}** {json.dumps({k: v for k, v in A['verdict_mechanical'].items() if k != 'verdict'})}\n")
for key, title, a_, b_ in (("famA", "Family A (primary): UBM-base + HANDz vs HANDz, logistic", "base+handz", "handz"),
                           ("famB", "Family B (co-primary): GBM on HAND+HANDz+UBM-PC32 vs GBM on HAND+HANDz", "gbm_hh+pc32", "gbm_hh"),
                           ("best_vs_best", "Descriptive: logistic base+HANDz vs GBM-HAND (best vs best)", "base+handz", "gbm_hh")):
    L.append(f"## {title}\n")
    L.append("| dataset | nights | baseline | with UBM | gain | 95% CI | sign-flip p | Holm p | null p (reps) | null 95th pct | passes |")
    L.append("|---|---|---|---|---|---|---|---|---|---|---|")
    for ds in DS:
        a = A[ds]; p = a.get(key)
        if not p: continue
        ps = p.get("passes", p.get("passes_unadjusted", "-"))
        L.append(f"| {NAME[ds]} | {p['n']} | {a['auc'].get(b_, float('nan')):.3f} | {a['auc'].get(a_, float('nan')):.3f} | {p['gain']:+.4f} | {ci(p['ci95'])} | {p['p_signflip_1s']:.4f} | "
                 f"{fnum(p.get('p_holm'), '{:.4f}')} | {fnum(p.get('null_p'))} ({p.get('null_n', 0)}) | {fnum(p.get('null_q95'), '{:+.4f}')} | {ps if key != 'best_vs_best' else 'n/a'} |")
    L.append("")
L.append("## Every arm: mean within-night AUC (wake vs N1)\n")
arms = sorted(set().union(*[A[d]["auc"] for d in DS]), key=lambda k: -A[DS[0]]["auc"].get(k, 0))
L.append("| arm | " + " | ".join(NAME[d] for d in DS) + " |"); L.append("|---|" + "---|" * len(DS))
for k in arms: L.append(f"| {k} | " + " | ".join(f"{A[d]['auc'].get(k, float('nan')):.3f}" for d in DS) + " |")
at = pd.read_csv(f"{R}/arm_table.csv")
L.append("\n## Chosen regularisation C per outer fold (grid 1e-4 .. 1e3, 15 values)\n")
L.append("| dataset | arm | C per fold | folds at min / max |"); L.append("|---|---|---|---|")
for _, r in at.iterrows():
    if isinstance(r.get("C_per_fold"), str) and r["C_per_fold"]:
        L.append(f"| {r['dataset']} | {r['arm']} | {r['C_per_fold']} | {int(r.get('at_min', 0) or 0)} / {int(r.get('at_max', 0) or 0)} |")
L.append("\n| dataset | GBM arm | (learning rate, leaves) per fold |"); L.append("|---|---|---|")
for _, r in at.iterrows():
    if isinstance(r.get("gbm_params_per_fold"), str) and r["gbm_params_per_fold"]:
        L.append(f"| {r['dataset']} | {r['arm']} | {r['gbm_params_per_fold']} |")
L.append("\n## Paired gains (within-night AUC difference, mean over nights)\n")
L.append("| contrast | " + " | ".join(f"{NAME[d]} gain [95% CI] p" for d in DS) + " |"); L.append("|---|" + "---|" * len(DS))
rows = []
for k in A[DS[0]]["gains"]:
    s = lambda g: "-" if not g else f"{g['gain']:+.4f} {ci(g['ci95'])} p={g['p_signflip_1s']:.3f}"
    L.append(f"| {k} | " + " | ".join(s(A[d]["gains"].get(k)) for d in DS) + " |")
    for d in DS:
        g = A[d]["gains"].get(k)
        if g: rows.append({"dataset": d, "contrast": k, "gain": g["gain"], "ci_lo": g["ci95"][0], "ci_hi": g["ci95"][1], "p_signflip_1s": g["p_signflip_1s"], "n": g["n"], "sd": g["sd"]})
pd.DataFrame(rows).to_csv(f"{R}/gains.csv", index=False)
L.append("\n## Kill tests (W4 rules; binding only where Family A passes)\n")
L.append("| test | " + " | ".join(NAME[d] for d in DS) + " |"); L.append("|---|" + "---|" * len(DS))
def kv(d, k):
    K = A[d]["kill"].get(k)
    if K is None: return "-"
    if k == "K1_perm": return f"PERM gain {K['perm_gain']:+.4f}; base-PERM {K['base_minus_perm']:+.4f} (p {K['p']:.3f}); fires={K['fires']}"
    if k == "K2_eye": return f"no-eye gain {K['noeye_gain']:+.4f} ({100*K['ratio']:.0f}% of full); fires={K['fires']}" if K["ratio"] is not None else "-"
    if k in ("K3_periph", "K4_alpha"): return f"{K['gain']:+.4f} {ci(K['ci95'])}; CI incl 0={K['ci_includes_0']}"
    if k == "K5_time": return f"matched {K['matched_gain']:+.4f} {ci(K['matched_ci95'])}; time-only AUC {fnum(K['time_only_auc'])}; with time {fnum(K['gain_with_time'], '{:+.4f}')}; fires={K['fires']}"
    if k == "K6_top5": return f"{K['gain_without_top5']:+.4f}; fires={K['fires']}"
for k in ("K1_perm", "K2_eye", "K3_periph", "K4_alpha", "K5_time", "K6_top5"):
    L.append(f"| {k} | " + " | ".join(kv(d, k) for d in DS) + " |")
L.append("| context: EOG / EMG / EOG+EMG / alpha-only AUC | " + " | ".join(" / ".join(fnum(A[d]["kill"].get(x)) for x in ("eog_only_auc", "emg_only_auc", "eog_emg_auc", "alpha_only_auc")) for d in DS) + " |")
L.append("\n## Secondaries (Holm over 6 = 3 tests x Surrey, ds007181; HMC unadjusted)\n")
L.append("| dataset | S1 nights / transitions | latency HANDz | latency base+HANDz | shift (epochs, + = base earlier) [CI] | p | Holm p |"); L.append("|---|---|---|---|---|---|---|")
for d in DS:
    s = A[d].get("S1_onset")
    if s: L.append(f"| {NAME[d]} | {s['n_nights']} / {s['n_transitions']} | {s['latency_handz']:.2f} | {s['latency_base_handz']:.2f} | {s['shift_epochs_base_earlier']:+.2f} {ci(s['ci95'])} | {s['p_wilcoxon_1s']:.4f} | {fnum(s.get('p_holm'), '{:.4f}')} |")
L.append("\n| dataset | N1 F1 HANDz | N1 F1 base+HANDz | gain [CI] | p | Holm p |"); L.append("|---|---|---|---|---|---|")
for d in DS:
    s = A[d].get("S2_N1_F1")
    if s: L.append(f"| {NAME[d]} | {s['f1_handz']:.3f} | {s['f1_base_handz']:.3f} | {s['gain']:+.4f} {ci(s['ci95'])} | {s['p_signflip_1s']:.4f} | {fnum(s.get('p_holm'), '{:.4f}')} |")
L.append("\n| dataset | S3 base+HANDz minus small+HANDz [CI] | p | Holm p |"); L.append("|---|---|---|---|")
for d in DS:
    s = A[d].get("S3_base_vs_small")
    if s: L.append(f"| {NAME[d]} | {s['gain']:+.4f} {ci(s['ci95'])} | {s['p_signflip_1s']:.4f} | {fnum(s.get('p_holm'), '{:.4f}')} |")
open(f"{R}/tables.md", "w").write("\n".join(L) + "\n")
pn = []
for d in DS:
    for fam in ("famA", "famB"):
        if A[d].get(fam):
            for n, v in A[d][fam]["per_night"].items(): pn.append({"dataset": d, "family": fam, "night": n, "gain": v})
pd.DataFrame(pn).to_csv(f"{R}/primary_per_night.csv", index=False)
print("\n".join(L[:30]))
