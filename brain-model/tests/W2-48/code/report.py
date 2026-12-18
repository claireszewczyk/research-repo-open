"""Render results/*.json into results/summary_tables.md (numbers only; interpretation is in docs/results.md)."""
import json, os, sys

d = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..", "results")
out = []
for name in ("primary_ds008836", "second_ds001787"):
    p = f"{d}/{name}.json"
    if not os.path.exists(p):
        continue
    R = json.load(open(p))
    out.append(f"## {name}\n")
    out.append(f"Sessions {R['n_sessions']}, people {R['n_persons_total']} (kept {R['n_persons_kept']}), segments deep/shallow "
               f"{R['n_seg_deep']}/{R['n_seg_shallow']}, windows {R['n_windows']}.\n")
    out.append("| Feature set | mean within-person AUC | segment-level AUC | pooled AUC | null p (200) |\n|---|---|---|---|---|")
    for k, v in R["mean_auc"].items():
        nul = R["null"].get(k, {})
        out.append(f"| {k} | {v:.3f} | {R['segment_level_mean_auc'][k]:.3f} | {R['pooled_auc'][k]:.3f} | "
                   f"{nul.get('p', float('nan')):.3f} |" if nul else
                   f"| {k} | {v:.3f} | {R['segment_level_mean_auc'][k]:.3f} | {R['pooled_auc'][k]:.3f} | n/a |")
    out.append("\n| Test | effect | p raw | p Holm | passed |\n|---|---|---|---|---|")
    for k, v in R["holm"].items():
        out.append(f"| {k} | {v['effect']:+.3f} | {v['p_raw']:.4f} | {v['p_holm']:.4f} | {v['passed']} |")
    out.append("\n| Paired comparison | mean diff | 95% CI | p boot | p Wilcoxon | n |\n|---|---|---|---|---|---|")
    for k, v in R["paired"].items():
        out.append(f"| {k} | {v['mean_diff']:+.3f} | [{v['ci'][0]:+.3f}, {v['ci'][1]:+.3f}] | {v['p_boot']:.4f} | {v['p_wilcoxon']:.4f} | {v['n']} |")
    out.append("\n| Kill test (descriptive) | " + " | ".join(["UBM_R", "HAND", "UBM+HAND", "PERM_R", "UBM_rand"]) + " |\n|---|---|---|---|---|---|")
    for k, v in R["kill_descriptive"].items():
        out.append(f"| {k} | " + " | ".join(f"{v[c]:.3f}" if c in v else "-" for c in ["UBM_R", "HAND", "UBM+HAND", "PERM_R", "UBM_rand"]) + " |")
    out.append("")
open(f"{d}/summary_tables.md", "w").write("\n".join(out))
print("\n".join(out))
