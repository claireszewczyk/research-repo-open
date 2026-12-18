"""Render results/results_table.md from results/analysis/main.json (+ posthoc.json if present)."""
import json, os
R = "DATA_DIR/w2_76/results/analysis"
d = json.load(open(f"{R}/main.json"))
ph = json.load(open(f"{R}/posthoc.json")) if os.path.exists(f"{R}/posthoc.json") else None
f = lambda a: f"{a['auc']:.3f} [{a['lo']:.2f}, {a['hi']:.2f}]"
L = [f"# Results table (SUBSTITUTE test, ds003570; n = {d['n']} people: {d['n_imp']} Imp, {d['n_cl']} Cl)", "",
     "Person-level ROC AUC (Imp = positive), 5-fold person-wise CV x 10 repeats, 95% person-bootstrap CI.", "",
     "| Model | AUC [95% CI] |", "|---|---|"]
for k in ["UBM", "PERM", "HAND", "UBM+HAND", "SEX_ONLY", "AGE_HAND", "BEHAV", "NUISANCE", "UBM+NUIS", "PERM+NUIS", "HAND+NUIS"]:
    L.append(f"| {k} | {f(d[k])} |")
L += ["", "## Pre-registered comparisons (person bootstrap, one-sided p for diff ≤ 0)", "", "| Comparison | ΔAUC | 95% CI | p |", "|---|---|---|---|"]
for k, v in d["comparisons"].items():
    L.append(f"| {k} | {v['diff']:+.3f} | [{v['lo']:+.2f}, {v['hi']:+.2f}] | {v['p']:.3f} |")
if "null" in d:
    L += ["", "## Shuffled-label null (single split, seed 0)", "", "| Features | observed (seed 0) | null mean | null 95th pct | p | reps |", "|---|---|---|---|---|---|"]
    for k, v in d["null"].items():
        L.append(f"| {k} | {v['obs_seed0']:.3f} | {v['null_mean']:.3f} | {v['null_95']:.3f} | {v['p']:.3f} | {v['n']} |")
    L += ["", "## Holm (family S-H1..S-H4)", "", "| H | p | p_Holm |", "|---|---|---|"]
    for k, v in d["holm"].items():
        L.append(f"| {k} | {v['p']:.3f} | {v['p_holm']:.3f} |")
L += ["", "## Kill tests (3 repeats; UBM, PERM, HAND side by side)", "", "| Test | windows kept | UBM | PERM | HAND |", "|---|---|---|---|---|"]
for k, v in d["kills"].items():
    if k.startswith("K1b"): continue
    L.append(f"| {k} | {v.get('windows_kept_frac', 1.0):.2f} | {f(v['UBM'])} | {f(v['PERM'])} | {f(v['HAND'])} |")
L += ["", "### K1b within-sex AUC (from main scores)", "", "| Features | men (Imp/Cl) | women (Imp/Cl) | mean |", "|---|---|---|---|"]
for k, v in d["kills"]["K1b_within_sex_auc"].items():
    m, w = v["M"], v["F"]
    L.append(f"| {k} | {m['auc']:.3f} ({m['n_imp']}/{m['n_cl']}) | {w['auc']:.3f} ({w['n_imp']}/{w['n_cl']}) | {v['mean_eligible']:.3f} |")
if ph:
    L += ["", "## POST-HOC diagnostics (deviation #13, exploratory)", "", "Mean within-fold AUC (15 folds, 3 repeats):", ""]
    for k in [k for k in ["UBM", "PERM", "HAND"] if f"withinfold_{k}" in ph]:
        v = ph[f"withinfold_{k}"]; L.append(f"- {k}: {v['mean']:.3f} (sd {v['sd']:.3f})")
    L += ["", "Fit-free univariate person AUCs:", "", "| Variable | AUC |", "|---|---|"]
    for k, v in ph["univariate_fit_free"].items():
        L.append(f"| {k} | {v['auc']:.3f} |")
    L += ["", f"Best single HAND feature |AUC| = {ph['HAND_maxfeature']['obs']:.3f}, max-T permutation p = {ph['HAND_maxfeature']['p_maxT']:.3f}"]
open("DATA_DIR/w2_76/results/results_table.md", "w").write("\n".join(L) + "\n")
print("\n".join(L))
