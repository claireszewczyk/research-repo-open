"""Format results/results.json + CSVs into results/results_tables.md (no new analysis)."""
import json, os
import pandas as pd
RES = os.environ.get("PC_RES", "DATA_DIR/pc/results")
R = json.load(open(f"{RES}/results.json"))
tab = pd.read_csv(f"{RES}/main_table.csv")
lad = pd.read_csv(f"{RES}/ladder.csv")
o = []
o.append(f"# Results tables (N = {R['n']} recordings, {len(R['per_dataset'])} datasets)\n")
o.append("Balanced accuracy on out-of-fold predictions. T1 holds subjects out (stratified 5-fold); T2-T4 hold datasets out (leave-one-dataset-out). "
         "Nominal chance is 1/classes, but with datasets held out, random features sit *below* nominal chance, so compare with the shuffled-label null.\n")
o.append("## Main table (FULL harmonisation)\n")
pv = tab.pivot_table(index=["arm"], columns=["target", "clf"], values="ba").round(3)
o.append(pv.to_markdown() + "\n")
p = R["primary"]
o.append("## Primary (T2, manufacturer on held-out datasets)\n")
o.append(f"- UBM-base (LR): **{p['ubm_base_lr']:.3f}**; PERM-base (LR): {p['perm_base_lr']:.3f}")
o.append(f"- Best HAND ({p['best_hand'][0]}, {p['best_hand'][1]}): **{p['best_hand_ba']:.3f}**; all HAND options: " + ", ".join(f"{k} {v:.3f}" for k, v in p["hand_opts"].items()))
o.append(f"- Δ1 UBM-base − best HAND = {p['delta1'][0]:+.3f} [{p['delta1'][1]:+.3f}, {p['delta1'][2]:+.3f}], one-sided p {p['delta1'][3]:.3f}, Holm {p['holm'][0]:.3f}")
o.append(f"- Δ2 UBM+HAND-QC − HAND-QC ({p['clf_star']}) = {p['delta2'][0]:+.3f} [{p['delta2'][1]:+.3f}, {p['delta2'][2]:+.3f}], one-sided p {p['delta2'][3]:.3f}, Holm {p['holm'][1]:.3f}")
o.append(f"- UBM-base − PERM-base = {p['ubm_minus_perm_base'][0]:+.3f} [{p['ubm_minus_perm_base'][1]:+.3f}, {p['ubm_minus_perm_base'][2]:+.3f}]; "
         f"UBM-small − PERM-small = {p['ubm_minus_perm_small'][0]:+.3f} [{p['ubm_minus_perm_small'][1]:+.3f}, {p['ubm_minus_perm_small'][2]:+.3f}]\n")
o.append("## Shuffled-label null (manufacturer labels permuted across datasets, 200 reps)\n")
o.append("| arm | observed | null mean | null 95th | p |\n|---|---|---|---|---|")
for k, v in R["null"].items():
    o.append(f"| {k} | {v['observed']:.3f} | {v['null_mean']:.3f} | {v['null_p95']:.3f} | {v['p']:.3f} |")
o.append("\n## Verdict flags (mechanical)\n")
o.append("```\n" + json.dumps(R["verdict"], indent=1) + "\n```\n")
o.append("## K4: T2 with datasets seen (subject hold-out) vs held out\n")
o.append("| arm | clf | datasets held out | datasets seen | memorisation gap |\n|---|---|---|---|---|")
for k, v in R["K4_T2_subject_holdout"].items():
    a, c = k.split("|")
    ho = tab[(tab.target == "T2") & (tab.arm == a) & (tab.clf == c)].ba.iloc[0]
    o.append(f"| {a} | {c} | {ho:.3f} | {v:.3f} | {v - ho:+.3f} |")
o.append("\n## K2: task vs rest\n")
o.append(f"- Δ1 scored on the 6 rest datasets only: {R['K2_delta1_rest']:+.3f}")
o.append("- T2 BA on rest datasets only: " + ", ".join(f"{k} {v:.3f}" for k, v in R["K2_rest_only"].items()))
o.append("- Rest-vs-task classifier, dataset held out (LR): " + ", ".join(f"{k} {v:.3f}" for k, v in R["task_vs_rest"].items()) + "\n")
o.append("## T2 per held-out dataset (accuracy; predicted labels)\n")
for arm, d in R["T2_per_dataset"].items():
    o.append(f"**{arm}**: " + "; ".join(f"{ds} ({x['true']}) {x['acc']:.2f} → {x['predicted']}" for ds, x in d.items()) + "\n")
o.append("## K3: harmonisation ladder (balanced accuracy)\n")
lp = lad.pivot_table(index=["target", "arm", "clf"], columns="config", values="ba")
lp = lp[[c for c in ["L0_none", "L1_car", "L2_car_filt", "FULL", "noCAR", "noFILT"] if c in lp.columns]].round(3)
o.append(lp.to_markdown() + "\n")
o.append("## Secondary targets: UBM-base (LR) vs best HAND, and vs PERM (cluster bootstrap over datasets / folds)\n")
for t, v in R["secondary"].items():
    d, e = v["delta_ubm_vs_besthand"], v["delta_ubm_vs_perm"]
    o.append(f"- {t}: UBM-base {v['ubm_base_lr']:.3f}, best HAND {v['best_hand']} {v['best_hand_ba']:.3f}; Δ {d[0]:+.3f} [{d[1]:+.3f}, {d[2]:+.3f}]; UBM−PERM {e[0]:+.3f} [{e[1]:+.3f}, {e[2]:+.3f}]")
o.append("\n## Mismatch flag demo (exploratory; mean over 20 plantings)\n")
o.append("| setting | arm | AUROC | precision@k (= recall@k) |\n|---|---|---|---|")
for k, v in R["mismatch"].items():
    t, a, c = k.split("|")
    o.append(f"| {t} | {a} ({c}) | {v['auroc']:.3f} | {v['precision_at_k']:.3f} |")
open(f"{RES}/results_tables.md", "w").write("\n".join(o) + "\n")
print("\n".join(o))
