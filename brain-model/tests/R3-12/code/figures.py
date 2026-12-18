"""Figures for R3-12 from results/<tag>_<feat>_*.csv. Usage: python figures.py [tag] [feat]"""
import json, os, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
tag = sys.argv[1] if len(sys.argv) > 1 else "main"
feat = sys.argv[2] if len(sys.argv) > 2 else "z"
R = f"{ROOT}/results/{tag}_{feat}"
F = f"{ROOT}/figures"
os.makedirs(F, exist_ok=True)
COL = {"a": "#257de0", "b": "#f47230", "c": "#00b894", "perm_b": "#f2a600"}   # validated default slots 1-4
NAME = {"a": "HAND (tau_c, Pd, ...)", "b": "UBM + distance", "c": "UBM + HAND", "perm_b": "PERM + distance"}
TXT, TXT2, GRID = "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({"font.size": 9, "axes.edgecolor": TXT2, "axes.labelcolor": TXT, "xtick.color": TXT2,
                     "ytick.color": TXT2, "axes.spines.top": False, "axes.spines.right": False})

# 1. predicted vs catalogue magnitude per model (NC CV and NC->SC)
for split in ("NC", "SC"):
    f = f"{R}_pred_{split}.csv"
    if not os.path.exists(f):
        continue
    d = pd.read_csv(f)
    fig, axs = plt.subplots(1, 4, figsize=(12, 3.3), sharex=True, sharey=True)
    lo, hi = np.floor(d.mag.min()), np.ceil(d.mag.max())
    for ax, m in zip(axs, ["a", "b", "c", "perm_b"]):
        p = d[f"pred_{m}"]
        ax.hexbin(d.mag, p, gridsize=40, extent=(lo, hi, lo, hi), mincnt=1, bins="log",
                  cmap=matplotlib.colors.LinearSegmentedColormap.from_list("b", ["#cce3fd", "#0e3d7e"]))
        ax.plot([lo, hi], [lo, hi], color=TXT2, lw=1, ls="--")
        mae = np.mean(np.abs(d.mag - p))
        ax.set_title(f"{NAME[m]}\nMAE {mae:.3f}", color=TXT, fontsize=9)
        ax.set_xlabel("catalogue magnitude"); ax.grid(color=GRID, lw=0.5)
    axs[0].set_ylabel("predicted magnitude")
    ttl = "NC, station x day held-out CV" if split == "NC" else "Trained on NC, tested on SC"
    fig.suptitle(f"Predicted vs catalogue magnitude, P-5 s to P+3 s ({ttl}; {feat} input)", color=TXT)
    fig.tight_layout(); fig.savefig(f"{F}/{tag}_{feat}_pred_vs_cat_{split}.png", dpi=150); plt.close(fig)

# 2. delta-MAE by distance tercile, magnitude bin, snr tertile
s = pd.read_csv(f"{R}_strata.csv")
fig, axs = plt.subplots(1, 3, figsize=(11, 3.2), sharey=True)
order = {"distance": ["near", "mid", "far"], "magnitude": ["M<2", "2<=M<3", "M>=3"],
         "snr_refit": ["snr_low", "snr_mid", "snr_high"]}
title = {"distance": "by distance tercile", "magnitude": "by magnitude bin", "snr_refit": "by SNR tertile (refit)"}
for ax, k in zip(axs, ["distance", "magnitude", "snr_refit"]):
    t = s[s.stratum == k].set_index("bin").reindex(order[k]).dropna(subset=["n"])
    x = np.arange(len(t))
    ax.errorbar(x, t.delta_a_minus_c, yerr=[t.delta_a_minus_c - t.ci_lo, t.ci_hi - t.delta_a_minus_c],
                fmt="o", color=COL["c"], ms=7, capsize=4, lw=2)
    ax.axhline(0, color=TXT2, lw=1); ax.axhline(0.05, color=TXT2, lw=0.8, ls=":")
    lab = []
    for b, r in t.iterrows():
        if k == "distance":
            lab.append(f"{b}\n{r.lo_bin:.0f}-{r.hi_bin:.0f} km\nn={int(r.n)}")
        else:
            lab.append(f"{b}\nn={int(r.n)}")
    ax.set_xticks(x, lab); ax.set_title(f"delta-MAE {title[k]}", color=TXT); ax.grid(axis="y", color=GRID, lw=0.5)
    ax.set_xlim(-0.5, len(t) - 0.5)
axs[0].set_ylabel("MAE(HAND) - MAE(UBM+HAND)\n(>0 = UBM helps; dotted = 0.05)")
fig.tight_layout(); fig.savefig(f"{F}/{tag}_{feat}_delta_mae_strata.png", dpi=150); plt.close(fig)

# 3. transfer: MAE per model, NC CV vs NC->SC
m = pd.read_csv(f"{R}_metrics.csv")
bbf = f"{ROOT}/results/ncbb_{feat}_metrics.csv"
groups = ["NC_cv", "NC->SC"]
if os.path.exists(bbf):
    m = pd.concat([m, pd.read_csv(bbf)], ignore_index=True); groups.append("NCBB->SC")
fig, ax = plt.subplots(figsize=(8.5, 3.6))
models = ["a", "b", "c", "perm_b"]
for i, st in enumerate(groups):
    t = m[m.set == st].set_index("model")
    for j, mm in enumerate(models):
        if mm in t.index:
            xv = i * 5 + j
            ax.bar(xv, t.loc[mm, "MAE"], color=COL[mm], width=0.9, label=NAME[mm] if i == 0 else None)
            ax.text(xv, t.loc[mm, "MAE"] + 0.005, f"{t.loc[mm, 'MAE']:.3f}", ha="center", fontsize=7, color=TXT)
labs = ["NC held-out\nstations & days", "SC, trained on NC\n(short-period, 1993-2003)", "SC, trained on NC broadband\n(HH, 2005-06; 1,609 traces)"]
ax.set_xticks([1.5 + 5 * i for i in range(len(groups))], labs[:len(groups)])
ax.set_ylabel("MAE (magnitude units)"); ax.legend(frameon=False, fontsize=7, loc="upper left")
ax.set_title(f"NC -> SC transfer ({feat} input)", color=TXT); ax.grid(axis="y", color=GRID, lw=0.5)
fig.tight_layout(); fig.savefig(f"{F}/{tag}_{feat}_transfer.png", dpi=150); plt.close(fig)

# 4. null distribution
nf = f"{R}_null.csv"
if os.path.exists(nf):
    nl = pd.read_csv(nf); real = m[(m.set == "NC_cv") & (m.model == "c")].MAE.iloc[0]
    fig, ax = plt.subplots(figsize=(5, 3))
    ax.hist(nl.null_MAE_c, bins=30, color="#84b9f3", edgecolor="white")
    ax.axvline(real, color=COL["c"], lw=2); ax.text(real, ax.get_ylim()[1] * 0.9, " real labels", color=TXT, fontsize=8)
    ax.set_xlabel("MAE of UBM+HAND"); ax.set_ylabel("shuffled-label reps")
    ax.set_title("Shuffled-magnitude null (200 reps)", color=TXT)
    fig.tight_layout(); fig.savefig(f"{F}/{tag}_{feat}_null.png", dpi=150); plt.close(fig)
print("figures written")
