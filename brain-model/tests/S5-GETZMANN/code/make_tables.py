"""Tables from results/results.json (reporting only)."""
import json, os
import pandas as pd
RES = os.environ.get("S5_RES", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results"))
R = json.load(open(f"{RES}/results.json")); P1, P2, V = R["P1"], R["P2"], R["verdict"]
f3 = lambda x: f"{x:+.3f}"
rows = []
for a, s in P1["arms"].items():
    rows.append(dict(arm=a, macro_p1=s["macro_p1"], macro_p5=s["macro_p5"], macro_p20=s["macro_p20"],
                     macro_map=s.get("macro_map"), p5_EC=s["per_class_p5"]["0"], p5_EO=s["per_class_p5"]["1"], hub_skew=s["hub_skew5"]))
arms = pd.DataFrame(rows).sort_values("macro_p5", ascending=False); arms.to_csv(f"{RES}/p1_arms.csv", index=False)
k = P1["kills"]
c = lambda r: f"{f3(r['delta'])} [{r['ci'][0]:+.3f}, {r['ci'][1]:+.3f}]"
prim = pd.DataFrame([
    dict(test="P1 UBM* - HAA (macro P@5)", ubm=P1["P1"]["a"], other=P1["P1"]["b"], delta_ci=c(P1["P1"]), p_perm=P1["P1"].get("p_perm"), holm_p=V["holm_adj"]["P1"], passed=V["P1_pass"]),
    dict(test="P2 UBM* - HAA (balanced acc., ref labs only)", ubm=P2["P2"]["a"], other=P2["P2"]["b"], delta_ci=c(P2["P2"]), p_perm=P2["P2"]["p_perm"], holm_p=V["holm_adj"]["P2"], passed=V["P2_pass"]),
    dict(test="P1 UBM* - PERM", ubm=P1["P1_ubm_vs_perm"]["a"], other=P1["P1_ubm_vs_perm"]["b"], delta_ci=c(P1["P1_ubm_vs_perm"])),
    dict(test="P1 UBM* - HAND* (" + P1["hand_star"] + ")", ubm=P1["ubm_vs_hand_star"]["a"], other=P1["ubm_vs_hand_star"]["b"], delta_ci=c(P1["ubm_vs_hand_star"])),
    dict(test="P2 UBM* - PERM", ubm=None, other=None, delta_ci=c(P2["P2_ubm_vs_perm"]))])
prim.to_csv(f"{RES}/primary.csv", index=False)
kills = pd.DataFrame([
    dict(kill="1 AMP residualised (both arms)", value=c(k["amp_resid"]), fired=k["amp_resid_kill"]),
    dict(kill=f"2a ART* arm ({P1['art_star']}) P@5 vs UBM*-0.01", value=f"{k['art_star_p5']:.3f} vs {P1['arms']['ubm_base_ch|z']['macro_p5'] - 0.01:.3f}", fired=k["art_matches"]),
    dict(kill="2b ART residualised", value=c(k["art_resid"]), fired=k["art_resid_kill"]),
    dict(kill=f"3a TIME* arm ({P1['time_star']})", value=f"{k['time_star_p5']:.3f}", fired=k["time_matches"]),
    dict(kill="3b TIME residualised", value=c(k["time_resid"]), fired=k["time_resid_kill"]),
    dict(kill=f"4a FILE* arm ({P1['file_star']})", value=f"{k['file_star_p5']:.3f}", fired=k["file_matches"]),
    dict(kill="4b FILE residualised", value=c(k["file_resid"]), fired=k["file_resid_kill"]),
    dict(kill="5 CSLS / mutual-NN delta", value=f"{f3(k['csls_delta'])} / {f3(k['mutual_delta'])}", fired=k["hub_kill"]),
    dict(kill="6 leave-one-class-out (EC, EO)", value=", ".join(f3(v) for v in k["loco_delta"].values()), fired=k["class_kill"]),
    dict(kill=f"7 equal count ({k['len_nmin_per_class']}/person/class)", value=f3(k["len_subsampled_delta"]), fired=k["len_kill"]),
    dict(kill="8 leave-one-subject-out min", value=f3(k["loso_min_delta"]), fired=k["loso_kill"]),
    dict(kill="(report) all twins jointly residualised", value=c(k["all_twins_resid"]), fired=None),
    dict(kill="(report) ART+AMP residualised", value=c(k["art_amp_resid"]), fired=None)])
kills.to_csv(f"{RES}/kills.csv", index=False)
p2 = pd.DataFrame([dict(arm=b, bacc=P2[b]["bacc"], kappa=P2[b]["kappa"], **{f"bacc_{kk}": v["bacc"] for kk, v in P2[b].items() if kk.startswith("only_")})
                   for b in ("ubm_base_ch", "ubm_base_perm_ch", "hand", "art", "amp", "haa")]
                  + [dict(arm="LR on HANDz (supervised, ref labs)", **P2["lr_handz_supervised"])])
p2.to_csv(f"{RES}/p2_arms.csv", index=False)
sc = pd.DataFrame([dict(n_ref_people=n, **v) for n, v in P1["scaling"].items()] + [dict(n_ref_people="all (P1)", ubm=P1["P1"]["a"], haa=P1["P1"]["b"], delta=P1["P1"]["delta"])])
ag = pd.DataFrame([dict(band=b, **v) for b, v in P1["age_band"].items()]) if "skipped" not in P1["age_band"] else pd.DataFrame()
lt = pd.DataFrame([dict(method=m, **v) for m, v in P1["label_transfer"].items()])
with open(f"{RES}/tables.md", "w") as f:
    f.write(f"# S5 tables\n\nVerdict rule output: **{V['verdict']}** (P1 pass {V['P1_pass']}, P2 pass {V['P2_pass']}, any kill {V['any_kill']})\n\n")
    f.write(f"Getzmann: {P1['n_units']} people, {P1['n']} windows {P1['class_counts']} (0 = EC, 1 = EO). P2 pile: {P2['n_pile']} windows {P2['pile_counts']}\n\n")
    for t, d in (("Primary contrasts", prim), ("Kill tests", kills), ("P1 arms (Getzmann, other-person neighbours)", arms),
                 ("P2 arms (Getzmann labelled by kNN-10 from ds004148 + ds003478 only)", p2), ("Scaling curve (descriptive)", sc),
                 ("P1 by age band (descriptive, group level)", ag), ("Within-Getzmann label transfer (secondary, 10 grouped folds)", lt)):
        f.write(f"## {t}\n\n{d.to_markdown(index=False, floatfmt='.3f')}\n\n")
    f.write(f"Chance (global label shuffle): {R['P1']['chance']}\nPer-person sign test: {k['subjects_delta_pos_neg_tie']} (pos/neg/tie), p = {k['sign_test_p']:.2g}; "
            f"Spearman(per-person delta, EO-EC window count) = {k['spearman_delta_vs_EO_minus_EC_windows']:.3f}\n")
print(open(f"{RES}/tables.md").read())
