"""Two figures: Aalborg predicted vs true SOH per representation; shuffled-label null."""
import json, os, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

R, F = sys.argv[1], sys.argv[2]
os.makedirs(F, exist_ok=True)
P = np.load(os.path.join(R, "predictions.npz"))
prim = json.load(open(os.path.join(R, "primary.json")))
null = json.load(open(os.path.join(R, "null.json")))
bp = prim["verdict_inputs"]["best_perm_cross"]
reps = ["UBM", bp, "HAND", "LINRAW"]
cells = P["aal_cell"]; y = P["aal_soh"]
colors = {"Cell1": "#1f77b4", "Cell2": "#ff7f0e", "Cell3": "#2ca02c"}
fig, ax = plt.subplots(1, 4, figsize=(15, 3.8), sharey=False)
for a, r in zip(ax, reps):
    p = P[f"aalborgc2_{r}"]
    for c in np.unique(cells):
        m = cells == c
        a.scatter(y[m], p[m], s=10, c=colors.get(str(c), "k"), label=str(c))
    rho = prim["cross"]["aalborgc2"][r]["rho"]
    a.set_title(f"{r}: Spearman {rho:.2f}"); a.set_xlabel("true SOH (Aalborg)")
ax[0].set_ylabel("predicted SOH (probe trained on HUST)"); ax[0].legend(fontsize=7)
fig.suptitle("Cross-lab: train on 76 HUST cells, test on 3 Aalborg cells (no tuning on Aalborg)")
fig.tight_layout(); fig.savefig(os.path.join(F, "cross_lab_scatter.png"), dpi=130)

fig, ax = plt.subplots(1, 2, figsize=(10, 3.5))
for a, key, vals in ((ax[0], "within_hust", "null_within_values"), (ax[1], "cross_aalborgc2", "null_cross_values")):
    a.hist(null[vals], bins=30, color="#999")
    a.axvline(null[key]["obs"], color="r", label=f"UBM observed {null[key]['obs']:.2f}, p={null[key]['p']:.3f}")
    a.set_title(f"Shuffled-label null ({null['n']} reps): {key}"); a.set_xlabel("Spearman rho"); a.legend(fontsize=8)
fig.tight_layout(); fig.savefig(os.path.join(F, "null.png"), dpi=130)
print("figures ok")
