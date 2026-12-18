"""results.json -> results/tables.md, primary.csv, all_arms.csv, kills.csv, per_class.csv."""
import json, os
import pandas as pd
RES = os.environ.get("S3_RES", "DATA_DIR/ubm-research/s3_hardbase/results")
R = json.load(open(f"{RES}/results.json"))
V, LABS = R["verdict"], R["labs"]
NAMES = {"hmc": "HMC (HF)", "zan": "ZAN ds007181", "eesm": "EESM19 ds005185", "france": "FRANCE ds005305",
         "cuba": "CUBA ds007823"}
STAGES = {"sleep": {0: "W", 1: "N1", 2: "N2", 3: "N3", 4: "REM"}, "rest": {0: "EC", 1: "EO"}}
f3 = lambda x: f"{x:+.3f}"
ci = lambda c: f"[{c[0]:+.3f}, {c[1]:+.3f}]"
prim, arms, kills, pcs = [], [], [], []
for lab, r in LABS.items():
    for tag in ("NW", "ALL"):
        if tag not in r:
            continue
        s = r[tag]; p = s["primary"]; k = s["kills"]; key = f"{lab}:{tag}"; vl = V["labs"][key]
        prim.append(dict(lab=NAMES[lab], set=tag, subjects=s["n_subjects"], n=s["n"], hard_star=s["hard_star"],
                         HARD=round(p["b"], 3), UBM=round(p["a"], 3), PERM=round(s["arms"]["ubm_base_perm_ch|z"]["macro_p5"], 3),
                         delta=f3(p["delta"]), ci=ci(p["ci"]), holm_p=round(vl["holm_p"], 4),
                         ubm_minus_perm=f"{f3(s['ubm_vs_perm']['delta'])} {ci(s['ubm_vs_perm']['ci'])}",
                         vs_HANDstar=f"{f3(s['ubm_vs_hand_star']['delta'])} {ci(s['ubm_vs_hand_star']['ci'])}",
                         delta_map=f3(p["delta_map"]), counts_before=vl["pass_before_kills"],
                         counts_after=vl["pass_after_kills"], kills=",".join(vl["kills"]) or "-"))
        kills.append(dict(lab=NAMES[lab], set=tag, ART_star=round(k["art_star_p5"], 3),
                          UBM_minus_001=round(p["a"] - 0.01, 3), art_resid=f"{f3(k['art_resid']['delta'])} {ci(k['art_resid']['ci'])}",
                          art_amp_resid=f"{f3(k['art_amp_resid']['delta'])} {ci(k['art_amp_resid']['ci'])}",
                          amp_resid=f"{f3(s['amp_resid']['delta'])} {ci(s['amp_resid']['ci'])}",
                          TIME_star=round(k["time_star_p5"], 3), CSLS=f3(k["csls_delta"]), mutualNN=f3(k["mutual_delta"]),
                          mutual_cov=f"{k['mutual_cov_ubm']:.2f}/{k['mutual_cov_hard']:.2f}",
                          min_LOCO=f3(min(k["loco_delta"].values())), equal_count=f3(k["len_subsampled_delta"]),
                          LOSO_min=f3(k["loso_min_delta"]), subj_pos=k["subjects_delta_pos"],
                          rho_len=round(k["spearman_delta_vs_nwin"], 2)))
        st = STAGES["sleep" if lab in ("hmc", "zan", "eesm") else "rest"]
        pcs.append(dict(lab=NAMES[lab], set=tag, **{st[int(c)]: f3(v) for c, v in k["per_class_delta"].items()},
                        **{f"drop_{st[int(c)]}": f3(v) for c, v in k["loco_delta"].items()}))
        for a, m in s["arms"].items():
            arms.append(dict(lab=lab, set=tag, arm=a, p1=round(m["macro_p1"], 4), p5=round(m["macro_p5"], 4),
                             p20=round(m["macro_p20"], 4), map=round(m.get("macro_map", float("nan")), 4),
                             hub_skew=round(m["hub_skew5"], 2),
                             **{f"p5_{st[int(c)]}": round(v, 3) for c, v in m["per_class_p5"].items()}))
P, A, K, C = map(pd.DataFrame, (prim, arms, kills, pcs))
P.to_csv(f"{RES}/primary.csv", index=False); A.to_csv(f"{RES}/all_arms.csv", index=False)
K.to_csv(f"{RES}/kills.csv", index=False); C.to_csv(f"{RES}/per_class.csv", index=False)
with open(f"{RES}/tables.md", "w") as f:
    f.write(f"# S3 tables\n\nVerdict by the pre-registered rule: **{V['verdict']}**. Counts (labs that count): "
            f"P-NW {V['counts']['NW']['before']} before / {V['counts']['NW']['after']} after kills (need 2 of 3); "
            f"P-ALL {V['counts']['ALL']['before']} before / {V['counts']['ALL']['after']} after kills (need 3 of 5).\n\n")
    f.write("## Primary: UBM* vs HARD* (macro P@5, other-person neighbours)\n\n" + P.to_markdown(index=False) + "\n\n")
    f.write("## Kill tests\n\n" + K.to_markdown(index=False) + "\n\n")
    f.write("## Per-class Δ (UBM* − HARD*) and leave-one-class-out Δ\n\n" + C.fillna("").to_markdown(index=False) + "\n\n")
    f.write("## Every arm\n\n" + A.to_markdown(index=False) + "\n")
print(P.to_string()); print(K.to_string()); print(C.to_string())
