"""Reporting only: results/results.json -> results/tables.md, primary.csv, all_arms.csv, cross_lab.csv."""
import json, os, sys
import pandas as pd

RES = os.environ.get("S2_RES", "DATA_DIR/ubm-research/s2_retrieval/results")
R = json.load(open(f"{RES}/results.json"))
V, LB, CX = R["verdict"], R["labs"], R["cross_lab"]
f3 = lambda x: f"{x:+.3f}"
ci = lambda c: f"[{c[0]:+.3f}, {c[1]:+.3f}]"
L = [f"# S2 tables\n\nVerdict (mechanical): **{V['verdict']}**. Labs passing before kills: {V['n_pass_before_kills']}, "
     f"after kills: {V['n_pass_after_kills']}. P2 condition met: {V['P2_condition']}.\n",
     "## Primary (macro P@5, other-subject neighbours)\n",
     "| lab | n subj | n windows | HAND* | UBM* | PERM* | Δ1 [95% CI] | p_boot / p_perm | Holm | Δ3 AMP-resid both [CI] | Holm | UBM−PERM [CI] | pass → after kills |",
     "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
rows = []
for lab, r in LB.items():
    p1, p3, up = r["P1"], r["P3"], r["ubm_vs_perm"]; h = V["holm"]
    pv = V["labs"][lab]
    L.append(f"| {lab} | {r['n_units']} | {r['n']} | {p1['b']:.3f} ({r['hand_star'].split('|')[1]}) | {p1['a']:.3f} | "
             f"{up['b']:.3f} | **{f3(p1['delta'])}** {ci(p1['ci'])} | {p1['p_boot']:.4f} / {p1['p_perm']:.4f} | "
             f"{h[lab + ':P1']:.4f} | {f3(p3['delta'])} {ci(p3['ci'])} | {h[lab + ':P3']:.4f} | {f3(up['delta'])} {ci(up['ci'])} | "
             f"{pv['pass_before_kills']} → {pv['pass_after_kills']} |")
    rows.append(dict(lab=lab, n_subj=r["n_units"], n=r["n"], hand_star=r["hand_star"], hand_p5=p1["b"], ubm_p5=p1["a"],
                     perm_p5=up["b"], d1=p1["delta"], d1_lo=p1["ci"][0], d1_hi=p1["ci"][1], p1_boot=p1["p_boot"],
                     p1_perm=p1["p_perm"], p1_holm=h[lab + ":P1"], d1_map=p1["delta_map"], d3=p3["delta"],
                     d3_lo=p3["ci"][0], d3_hi=p3["ci"][1], p3_holm=h[lab + ":P3"],
                     d2=r.get("P2", {}).get("delta"), p2_holm=h.get(lab + ":P2"),
                     ubm_perm=up["delta"], ubm_perm_lo=up["ci"][0], pass_before=pv["pass_before_kills"],
                     pass_after=pv["pass_after_kills"]))
pd.DataFrame(rows).to_csv(f"{RES}/primary.csv", index=False)
L += ["\n## P2: sleep without Wake (N1/N2/N3/REM in queries and pile)\n",
      "| lab | HAND*_P2 | UBM* | PERM* | Δ2 [CI] | p_boot / p_perm | Holm | UBM−PERM [CI] | ART* P@5 | Δ2 after ART-resid both [CI] |",
      "|---|---|---|---|---|---|---|---|---|---|"]
for lab, r in LB.items():
    if "P2" not in r:
        continue
    p2 = r["P2"]
    L.append(f"| {lab} | {p2['b']:.3f} ({r['P2_hand_star'].split('|')[1]}) | {p2['a']:.3f} | {r['P2_ubm_vs_perm']['b']:.3f} | "
             f"**{f3(p2['delta'])}** {ci(p2['ci'])} | {p2['p_boot']:.4f} / {p2['p_perm']:.4f} | {V['holm'][lab + ':P2']:.4f} | "
             f"{f3(r['P2_ubm_vs_perm']['delta'])} {ci(r['P2_ubm_vs_perm']['ci'])} | {r['P2_art_star_p5']:.3f} | "
             f"{f3(r['P2_art_resid']['delta'])} {ci(r['P2_art_resid']['ci'])} |")
L += ["\n## Kill tests\n",
      "| lab | ART* P@5 (matches?) | Δ after ART-resid both [CI] → kill? | Δ after ART+AMP resid | TIME* P@5 (matches?) | CSLS Δ | mutual-NN Δ (coverage U/H) | hub skew U/H | min LOCO Δ | equal-count Δ (n/unit) | LOSO min Δ | ρ(Δ, n windows) | any kill |",
      "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
for lab, r in LB.items():
    k = r["kills"]; S = r["P1_arms"]
    L.append(f"| {lab} | {k['art_star_p5']:.3f} ({k['art_matches']}) | {f3(k['art_resid']['delta'])} {ci(k['art_resid']['ci'])} → "
             f"{k['art_resid_kill']} | {f3(k['art_amp_resid']['delta'])} {ci(k['art_amp_resid']['ci'])} | {k['time_star_p5']:.3f} "
             f"({k['time_matches']}) | {f3(k['csls_delta'])} | {f3(k['mutual_delta'])} ({k['mutual_cov_ubm']:.2f}/{k['mutual_cov_hand']:.2f}) | "
             f"{S['ubm_base_ch|z']['hub_skew5']:.1f}/{S[r['hand_star']]['hub_skew5']:.1f} | {min(k['loco_delta'].values()):+.3f} | "
             f"{f3(k['len_subsampled_delta'])} ({k['len_nmin']}) | {f3(k['leave_one_subject_out_min_delta'])} | "
             f"{k['spearman_delta_vs_nwin']:+.2f} | {k['any_kill']} |")
L += ["\n## Per-class Δ (UBM* − HAND*, P@5) and leave-one-class-out Δ\n", "| lab | per-class Δ | LOCO Δ |", "|---|---|---|"]
for lab, r in LB.items():
    k = r["kills"]
    L.append(f"| {lab} | " + ", ".join(f"{c}: {v:+.3f}" for c, v in k["per_class_delta"].items()) + " | " +
             ", ".join(f"−{c}: {v:+.3f}" for c, v in k["loco_delta"].items()) + " |")
arm_rows = []
for lab, r in LB.items():
    for part in ("P1_arms", "P2_arms"):
        for a, s in r.get(part, {}).items():
            arm_rows.append(dict(lab=lab, set=part[:2], arm=a, **{k: v for k, v in s.items() if k != "per_class_p5"},
                                 **{f"p5_class{c}": v for c, v in s["per_class_p5"].items()}))
A = pd.DataFrame(arm_rows); A.to_csv(f"{RES}/all_arms.csv", index=False)
L += ["\n## All arms (P1; macro P@1/5/20, mAP, hub skew)\n"]
for lab in LB:
    sub = A[(A.lab == lab) & (A.set == "P1")][["arm", "macro_p1", "macro_p5", "macro_p20", "macro_map", "hub_skew5"]]
    L += [f"\n**{lab}**\n", sub.sort_values("macro_p5", ascending=False).to_markdown(index=False, floatfmt=".3f")]
L += ["\n## Cluster purity (k-means, k = number of classes)\n", "| lab | arm | purity | ARI |", "|---|---|---|---|"]
for lab, r in LB.items():
    for a, s in r["cluster"].items():
        L.append(f"| {lab} | {a} | {s['purity']:.3f} | {s['ari']:.3f} |")
L += ["\n## Few-shot label transfer (leave-one-subject-out; pile = all other subjects of the lab)\n",
      "| lab | method | balanced acc | κ pooled | κ per-subject mean |", "|---|---|---|---|---|"]
for lab, r in LB.items():
    for m, s in r["label_transfer"].items():
        L.append(f"| {lab} | {m} | {s['bacc']:.3f} | {s['kappa']:.3f} | {s['kappa_per_subject_mean']:.3f} |")
L += ["\n## Cross-lab retrieval (query lab → pile lab; z per recording; macro P@5; kNN-10 label transfer)\n",
      "| direction | UBM* | PERM* | HAND z | ART z | AMP z | Δ UBM−HAND [CI] | kNN-UBM bacc / κ | kNN-HAND bacc / κ | LR-HANDz (trained on pile lab) bacc / κ |",
      "|---|---|---|---|---|---|---|---|---|---|"]
cx_rows = []
for d, r in CX.items():
    g = lambda b: r[b]["p5"] if b in r else float("nan")
    lt = lambda b: f"{r[b]['lt']['bacc']:.3f} / {r[b]['lt']['kappa']:.3f}" if b in r else "—"
    dl = r.get("delta_ubm_hand", {})
    L.append(f"| {d} | {g('ubm_base_ch'):.3f} | {g('ubm_base_perm_ch'):.3f} | {g('hand'):.3f} | {g('art'):.3f} | {g('amp'):.3f} | "
             f"{f3(dl['delta']) + ' ' + ci(dl['ci']) if dl else '—'} | {lt('ubm_base_ch')} | {lt('hand')} | "
             f"{r['lr_handz_lt']['bacc']:.3f} / {r['lr_handz_lt']['kappa']:.3f} |" if "lr_handz_lt" in r else f"| {d} | … |")
    cx_rows.append(dict(direction=d, **{f"{b}_p5": g(b) for b in ("ubm_base_ch", "ubm_base_perm_ch", "hand", "art", "amp")},
                        delta=dl.get("delta"), lo=(dl.get("ci") or [None])[0], hi=(dl.get("ci") or [None, None])[1]))
pd.DataFrame(cx_rows).to_csv(f"{RES}/cross_lab.csv", index=False)
open(f"{RES}/tables.md", "w").write("\n".join(L) + "\n")
print("\n".join(L[:40]))
