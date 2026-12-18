"""E1 exploratory: size of the reversed-direction effect (not pre-registered)."""
import numpy as np, pandas as pd
from sklearn.metrics import roc_auc_score
R = "DATA_DIR/r3-61/results"
ws = pd.read_csv(f"{R}/worm_scores.csv"); ws = ws[(ws.source == "Nichols2017") & ws.included]
rows = []
for s in [5, 10, 20, 40]:
    for kind, nm in [("real", "UBM"), ("perm", "PERM"), ("hand", "HAND")]:
        d = ws[(ws.tag == f"main_s{s}") & (ws.kind == kind)].sort_values("wid")
        sc = -d.score.values; lab = d.label.values; g = d.genotype.values
        obs = roc_auc_score(lab, sc); r = np.random.default_rng(3); cnt = 0
        for _ in range(5000):
            l2 = lab.copy()
            for gg in np.unique(g):
                m = g == gg; l2[m] = r.permutation(l2[m])
            cnt += roc_auc_score(l2, sc) >= obs
        within = {gg: roc_auc_score(lab[g == gg], sc[g == gg]) for gg in ["N2", "npr1"]}
        rows.append(dict(speed=s, features=nm, reversed_auc=obs, p_one_sided=(1 + cnt) / 5001,
                         reversed_auc_N2=within["N2"], reversed_auc_npr1=within["npr1"]))
out = pd.DataFrame(rows); out.to_csv(f"{R}/exploratory_reversed.csv", index=False)
print(out.round(4).to_string(index=False))
