"""Turn results/results.json into CSV tables and a markdown summary (results/tables.md)."""
import json
import pandas as pd

RES = "DATA_DIR/w6/results"
R = json.load(open(f"{RES}/results.json"))
P, T = R["primary"], R["tables"]
md = [f"UBM* (selected on D1 HMC): `{P['ubm_star']}`; PERM*: `{P['perm_star']}`\n",
      f"Held-out datasets passing (before kills / after kills): {P['n_pass_before_kills']} / {P['n_pass_held_out']} of 4\n"]
rows = []
for d, v in P["datasets"].items():
    rows.append(dict(dataset=d, n=T[d]["n"], n_subj=T[d]["n_subj"], hand_star=v["hand_star"], ubm_p5=v["ubm_p5"],
                     hand_p5=v["hand_p5"], perm_p5=v["perm_p5"], amp_p5=v["amp_p5"], delta_p5=v["delta_p5"],
                     ci_lo=v["delta_ci"][0], ci_hi=v["delta_ci"][1], p_boot=v["p_boot"], p_perm=v["p_perm"],
                     p_holm=v.get("p_holm"), ubm_minus_perm=v["ubm_minus_perm"],
                     ubm_perm_ci_lo=v["ubm_minus_perm_ci"][0], ubm_perm_ci_hi=v["ubm_minus_perm_ci"][1],
                     delta_map=v["delta_map"], delta_p1=v["delta_p1"], delta_p20=v["delta_p20"],
                     csls_delta=v["csls_delta_p5"], mutual_delta=v["mutual_delta_p5"],
                     resid_amp_delta=v["resid_amp_delta_p5"], min_loco_delta=min(v["loco_delta"].values()),
                     hub_ubm=v["hub_skew5_ubm"], hub_hand=v["hub_skew5_hand"],
                     chance_ubm=v["chance_ubm_mean"], chance_ubm_max=v["chance_ubm_max"],
                     pass_primary=v.get("pass_primary"), pass_after_kills=v.get("pass_after_kills")))
prim = pd.DataFrame(rows); prim.to_csv(f"{RES}/primary.csv", index=False)
md.append("## Primary (macro P@5)\n\n" + prim[["dataset", "n_subj", "hand_star", "ubm_p5", "hand_p5", "perm_p5", "amp_p5",
          "delta_p5", "ci_lo", "ci_hi", "p_holm", "ubm_minus_perm", "pass_primary", "pass_after_kills"]]
          .round(4).to_markdown(index=False) + "\n")
md.append("## Kill-test and robustness columns\n\n" + prim[["dataset", "csls_delta", "mutual_delta", "resid_amp_delta",
          "min_loco_delta", "hub_ubm", "hub_hand", "delta_map", "delta_p1", "delta_p20", "chance_ubm", "chance_ubm_max"]]
          .round(4).to_markdown(index=False) + "\n")
for d, v in P["datasets"].items():
    md.append(f"per-class Δ P@5 {d}: " + ", ".join(f"{k}: {x:+.3f}" for k, x in v["per_class_delta"].items()) + "\n")
allrows = []
for d, t in T.items():
    for a, m in t["arms"].items():
        base, tr = a.split("|")
        allrows.append(dict(dataset=d, base=base, transform=tr, **{k: m[k] for k in ("macro_p1", "macro_p5", "macro_p20", "macro_map", "hub_skew5")}))
A = pd.DataFrame(allrows); A.to_csv(f"{RES}/all_arms.csv", index=False)
piv = A.pivot_table(index=["base"], columns=["dataset", "transform"], values="macro_p5")
md.append("## All arms, macro P@5 (rows: base; columns: dataset × transform)\n\n")
for d in T:
    sub = A[A.dataset == d].pivot(index="base", columns="transform", values="macro_p5")[["raw", "z", "zw"]]
    md.append(f"### {d} (n={T[d]['n']}, subjects={T[d]['n_subj']}, classes={T[d]['class_counts']})\n\n" + sub.round(3).to_markdown() + "\n")
C = pd.DataFrame([dict(arm=k.split("|")[0], transform=k.split("|")[1], direction=k.split("|")[2], macro_p5=v)
                  for k, v in P["cross"].items()])
C.to_csv(f"{RES}/cross_lab.csv", index=False)
md.append("## Cross-lab sleep retrieval (macro P@5; query lab -> pile of the other lab)\n\n" +
          C.pivot_table(index="arm", columns=["direction", "transform"], values="macro_p5").round(3).to_markdown() + "\n")
open(f"{RES}/tables.md", "w").write("\n".join(md))
print("\n".join(md[:4]))
