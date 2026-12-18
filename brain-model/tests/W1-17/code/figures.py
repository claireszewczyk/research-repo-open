"""Static figures from results JSON. Usage: figures.py <results_dir> <fig_dir>"""
import json
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

R, F = sys.argv[1], sys.argv[2]
os.makedirs(F, exist_ok=True)
BLUE, ORANGE, AQUA, GRAY, INK, INK2 = "#257de0", "#f47230", "#00b894", "#9c9c9c", "#1f1f1f", "#6b6b6b"
plt.rcParams.update({"font.size": 10, "axes.edgecolor": "#cccccc", "axes.labelcolor": INK, "xtick.color": INK2,
                     "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False})
pr = json.load(open(f"{R}/primary.json"))
nu = json.load(open(f"{R}/null.json"))
ki = json.load(open(f"{R}/kills.json"))

# Fig 1: MAE by method, D1 CV and D2 transfer
order = ["MEAN", "HRTWIN", "PERMBEST", "UBM", "FUSION0", "HAND"]
fig, axs = plt.subplots(1, 2, figsize=(9, 3.4), sharey=True)
for ax, key, title in [(axs[0], "D1_cv", "D1 AOMIC-PIOP1, held-out people"), (axs[1], "D2_transfer", "D2 ds003592, frozen transfer")]:
    vals = [pr[key][m]["mae"] for m in order]
    cols = [BLUE if m == "UBM" else GRAY for m in order]
    ax.barh(range(len(order)), vals, color=cols, height=0.6)
    for i, v in enumerate(vals):
        ax.text(v + 0.03, i, f"{v:.2f}", va="center", color=INK, fontsize=9)
    ax.set_yticks(range(len(order)), ["mean only", "HR twin", "PERM (best seed)", "UBM", "fusion (no training)", "HAND"])
    ax.set_title(title, fontsize=10, color=INK, loc="left")
    ax.set_xlabel("MAE, breaths/min (lower is better)")
    ax.grid(axis="x", color="#eeeeee"); ax.set_axisbelow(True)
fig.tight_layout(); fig.savefig(f"{F}/fig1_mae.png", dpi=200); plt.close(fig)

# Fig 2: shuffled-label null
fig, ax = plt.subplots(figsize=(6, 3))
ax.hist(nu["null_mae"], bins=30, color=GRAY)
ax.axvline(nu["observed_mae_ubm"], color=BLUE, lw=2)
ax.text(nu["observed_mae_ubm"], ax.get_ylim()[1] * 0.9, f"  UBM observed {nu['observed_mae_ubm']:.2f}", color=INK, fontsize=9)
ax.set_xlabel("D1 MAE with shuffled labels (200 refits)"); ax.set_ylabel("count")
fig.tight_layout(); fig.savefig(f"{F}/fig2_null.png", dpi=200); plt.close(fig)

# Fig 3: within-subject r, real vs K2 (beat shuffle, frozen) vs K3 (timing only, retrained)
ms = ["UBM", "PERMBEST", "HAND"]
k2, k3 = ki["K2_beat_shuffle_frozen"], ki["K3_template_timing_only_retrained"]
real = [k2[m]["real"]["within_r"] for m in ms]
sh = [k2[m]["surrogate"]["within_r"] for m in ms]
tm = [k3[m]["k3"]["within_r"] for m in ms]
fig, ax = plt.subplots(figsize=(6.5, 3.4))
x = np.arange(len(ms)); w = 0.26
for off, v, c, lab in [(-w, real, BLUE, "real PPG"), (0, tm, AQUA, "K3: beat timing only"), (w, sh, ORANGE, "K2: beats shuffled")]:
    ax.bar(x + off, v, w - 0.03, color=c, label=lab)
ax.axhline(0, color="#cccccc", lw=1)
ax.set_xticks(x, ["UBM", "PERM (best seed)", "HAND"]); ax.set_ylabel("within-person r with belt rate")
ax.legend(frameon=False, fontsize=9); ax.grid(axis="y", color="#eeeeee"); ax.set_axisbelow(True)
fig.tight_layout(); fig.savefig(f"{F}/fig3_kills.png", dpi=200); plt.close(fig)
print("figures ok")
