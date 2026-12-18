"""Figures for the broadband retest. Usage: python figures.py [tag]"""
import os, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TAG = sys.argv[1] if len(sys.argv) > 1 else "main"
C1, C2, GREY, TXT, TXT2 = "#257de0", "#f47230", "#999999", "#191919", "#666666"
plt.rcParams.update({"font.size": 10, "axes.edgecolor": "#cccccc", "axes.labelcolor": TXT, "xtick.color": TXT2,
                     "ytick.color": TXT2, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.color": "#eeeeee", "grid.linewidth": 0.8, "axes.axisbelow": True})
os.makedirs(f"{ROOT}/figures", exist_ok=True)
S = pd.read_csv(f"{ROOT}/results/{TAG}_strata.csv")
T = pd.read_csv(f"{ROOT}/results/{TAG}_tests.csv")

# 1. delta-MAE by magnitude bin, both networks
order = ["M<1", "1<=M<2", "2<=M<3", "3<=M<4", "M>=4"]
fig, ax = plt.subplots(figsize=(7.5, 4.2), dpi=200)
xs = np.arange(len(order))
for k, (net, col, lab) in enumerate((("NC", C1, "NC broadband (HH)"), ("SC", C2, "SC broadband (HH)"))):
    s = S[(S.net == net) & (S.stratum == "magnitude") & (S.comparison == "a_minus_c")].set_index("bin").reindex(order)
    x = xs + (k - 0.5) * 0.22
    ax.errorbar(x, s.delta, yerr=[s.delta - s.ci_lo, s.ci_hi - s.delta], fmt="o", ms=7, color=col, lw=2,
                capsize=0, label=lab, mec="white", mew=1.5)
    for xi, (d, n) in enumerate(zip(s.delta, s.n)):
        if np.isfinite(d):
            yy = s.ci_lo.iloc[xi] if k == 0 else s.ci_hi.iloc[xi]
            ax.annotate(f"n={int(n)}", (x[xi], yy), textcoords="offset points", xytext=(0, -11 if k == 0 else 5),
                        ha="center", fontsize=6.5, color=TXT2)
ax.axhline(0, color=TXT2, lw=1)
ax.axhline(0.05, color=GREY, lw=1, ls="--")
ax.text(-0.4, 0.052, "pre-registered bar (0.05)", ha="left", va="bottom", fontsize=8, color=TXT2)
ax.axvspan(2.5, 4.5, color="#f4f4f4", zorder=0)
ax.text(3.5, ax.get_ylim()[1], "H1 range (M >= 3)", ha="center", va="top", fontsize=8, color=TXT2)
ax.set_xticks(xs, ["M < 1", "1-2", "2-3", "3-4", "M >= 4"])
ax.set_ylabel("UBM gain: MAE(HAND) - MAE(UBM+HAND)\n(magnitude units, 95% CI)")
ax.set_xlabel("Catalogue magnitude bin")
ax.set_title("UBM's gain over the base HAND set, by magnitude", loc="left", fontsize=11, color=TXT)
ax.legend(frameon=False, loc="upper left")
fig.tight_layout(); fig.savefig(f"{ROOT}/figures/delta_mae_by_magnitude.png"); plt.close(fig)

# 2. gain with vs without amplitude-ratio features (M>=3 and all), per network + transfer
items = [("NC", "NC broadband"), ("SC", "SC broadband"), ("NC->SC", "NC -> SC transfer")]
pairs = {"NC": ("H1_M3_a_minus_c", "K2_M3_a2_minus_c2", "H2_all_a_minus_c", "K2_all_a2_minus_c2"),
         "SC": ("H1_M3_a_minus_c", "K2_M3_a2_minus_c2", "H2_all_a_minus_c", "K2_all_a2_minus_c2"),
         "NC->SC": ("K5_all_M3_a_minus_c", "K5_all_M3_a2_minus_c2", "K5_all_all_a_minus_c", None)}
fig, axs = plt.subplots(1, 2, figsize=(9, 4), dpi=200, sharey=True)
for j, (title, i0, i1) in enumerate((("M >= 3 (H1, K2)", 0, 1), ("All magnitudes (H2)", 2, 3))):
    ax = axs[j]
    for k, (net, lab) in enumerate(items):
        for q, (idx, col, nm) in enumerate(((i0, C1, "over HAND_BASE"), (i1, C2, "over HAND_FULL (+ ratio features)"))):
            name = pairs[net][idx]
            r = T[(T.net == net) & (T.test == name)] if name else T.iloc[0:0]
            if not len(r):
                continue
            r = r.iloc[0]
            y = k + (q - 0.5) * 0.3
            ax.errorbar(r.point, y, xerr=[[r.point - r.ci_lo], [r.ci_hi - r.point]], fmt="o", color=col, ms=7,
                        lw=2, mec="white", mew=1.5, label=nm if k == 0 else None)
    ax.axvline(0, color=TXT2, lw=1); ax.axvline(0.05, color=GREY, lw=1, ls="--")
    ax.set_yticks(range(len(items)), [l for _, l in items]); ax.invert_yaxis()
    ax.set_title(title, loc="left", fontsize=10, color=TXT)
    ax.set_xlabel("UBM gain in MAE (magnitude units, 95% CI)")
fig.legend(*axs[0].get_legend_handles_labels(), frameon=False, loc="lower center", ncol=2, fontsize=8)
fig.suptitle("Does UBM's gain survive amplitude-ratio features in HAND?", x=0.02, ha="left", fontsize=11, color=TXT)
fig.tight_layout(rect=(0, 0.07, 1, 1)); fig.savefig(f"{ROOT}/figures/gain_with_without_ratio_features.png"); plt.close(fig)

# 3. shuffled null for the M>=3 delta
fig, axs = plt.subplots(1, 2, figsize=(9, 3.4), dpi=200)
for ax, net, col in ((axs[0], "NC", C1), (axs[1], "SC", C2)):
    f = f"{ROOT}/results/{TAG}_{net}_null.csv"
    if not os.path.exists(f):
        continue
    n = pd.read_csv(f)
    real = T[(T.net == net) & (T.test == "H1_M3_a_minus_c")].point.iloc[0]
    ax.hist(n.null_delta_M3_a_minus_c, bins=30, color=GREY, edgecolor="white")
    ax.axvline(real, color=col, lw=2)
    ax.text(real, ax.get_ylim()[1] * 0.95, f" real {real:+.3f}", color=TXT, fontsize=8, va="top")
    ax.set_title(f"{net}: shuffled-magnitude null (200 reps)", loc="left", fontsize=10, color=TXT)
    ax.set_xlabel("M >= 3 gain, MAE(HAND) - MAE(UBM+HAND)")
fig.tight_layout(); fig.savefig(f"{ROOT}/figures/shuffled_null_M3.png"); plt.close(fig)
print("figures written")
