"""scorecard.py: collect results/<task>_summary.json, Holm across the 18 confirmatory tests, win/tie/loss rule
-> results/scorecard.tsv, results/all_tests.tsv, results/scorecard.md"""
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib  # noqa: E402

TASKS = [("sleep", "T1 sleep staging (kappa)"), ("seizure", "T2 seizure vs interictal (AUC)"),
         ("eoec", "T3 eyes open vs closed (AUC)"), ("mi", "T4 motor imagery L vs R (AUC)"),
         ("age", "T5 age (MAE, years; Δ>0 = UBM better)"), ("p300", "T6 auditory P300 (AUC)")]
MARGIN = dict(sleep=0.03, seizure=0.02, eoec=0.02, mi=0.02, age=0.5, p300=0.02)
PRED = dict(sleep=-0.04, seizure=-0.02, eoec=-0.02, mi=-0.10, age=-1.0, p300=-0.10)
tag = "_dry" if "--dry" in sys.argv else ""
S = {}
for t, _ in TASKS:
    p = f"{lib.ROOT}/results/{t}{tag}_summary.json"
    if os.path.exists(p):
        S[t] = json.load(open(p))
rows = []
for t, s in S.items():
    for k, v in s["tests"].items():
        rows.append(dict(task=t, test=k, diff=v["diff"], ci_lo=v["ci95"][0], ci_hi=v["ci95"][1], p_raw=v["p"]))
T = pd.DataFrame(rows)
T["p_holm"] = lib.holm(T.p_raw.values) if len(T) else []
T.to_csv(f"{lib.ROOT}/results/all_tests{tag}.tsv", sep="\t", index=False)


def fmt(v, t):
    return f"{-v:.2f}" if t == "age" else f"{v:.3f}"


out = []
for t, label in TASKS:
    if t not in S:
        continue
    s = S[t]
    sc = s["scores"]
    a = T[(T.task == t) & (T.test == "A_UBM_vs_bestHAND")].iloc[0]
    b = T[(T.task == t) & (T.test == "B_UBM_gt_PERM")].iloc[0]
    c = T[(T.task == t) & (T.test == "C_UBMplusHAND_gt_bestHAND")].iloc[0]
    sig = a.p_holm < 0.05 and (a.ci_lo > 0 or a.ci_hi < 0)
    call = "UBM WIN" if sig and a["diff"] >= MARGIN[t] else ("UBM LOSS" if sig and a["diff"] <= -MARGIN[t] else "tie")
    out.append(dict(task=label, n_groups=s["n_groups"], n_rows=s["n_rows"],
                    UBM=fmt(sc["UBM"], t), PERM=fmt(sc["PERM"], t), HAND_lin=fmt(sc["HAND_lin"], t),
                    HAND_HGB=fmt(sc["HAND_HGB"], t), best_HAND=s["best_hand"], UBM_plus_HAND=fmt(sc["UBM+HAND"], t),
                    d_UBM_bestHAND=f"{a['diff']:+.3f} [{a.ci_lo:+.3f}, {a.ci_hi:+.3f}]", p_holm_A=f"{a.p_holm:.3g}",
                    predicted_d=f"{PRED[t]:+.2f}",
                    d_UBM_PERM=f"{b['diff']:+.3f} [{b.ci_lo:+.3f}, {b.ci_hi:+.3f}]", p_holm_B=f"{b.p_holm:.3g}",
                    d_UBMplusHAND_bestHAND=f"{c['diff']:+.3f} [{c.ci_lo:+.3f}, {c.ci_hi:+.3f}]", p_holm_C=f"{c.p_holm:.3g}",
                    null_p=f"{s['null']['p']:.3g}", call=call))
O = pd.DataFrame(out)
O.to_csv(f"{lib.ROOT}/results/scorecard{tag}.tsv", sep="\t", index=False)
with open(f"{lib.ROOT}/results/scorecard{tag}.md", "w") as f:
    f.write(O.to_markdown(index=False) if hasattr(O, "to_markdown") else O.to_string(index=False))
print(O.to_string(index=False))
