"""Final-confirmation figures. Usage: python figures_final.py [tag]
1. figures/snr_matched_gain_by_magnitude_three_runs.png: SNR-matched gain by magnitude bin, NC and SC,
   this run (filled), with the retest and R3-12 values their saved outputs allow (hollow = unmatched).
2. figures/primary_and_secondary_tests.png: PRIMARY and secondary M>=3 gains, both networks.
Earlier runs' values are read from prev/ (copies of their results/*.csv from Drive).
"""
import os, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TAG = sys.argv[1] if len(sys.argv) > 1 else "main"
C_THIS, C_RE, C_R3, TXT, TXT2, GREY = "#257de0", "#f47230", "#00b894", "#191919", "#666666", "#999999"
plt.rcParams.update({"font.size": 9, "axes.edgecolor": "#cccccc", "axes.labelcolor": TXT, "xtick.color": TXT2,
                     "ytick.color": TXT2, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.color": "#eeeeee", "grid.linewidth": 0.8, "axes.axisbelow": True})
os.makedirs(f"{ROOT}/figures", exist_ok=True)
S = pd.read_csv(f"{ROOT}/results/{TAG}_strata.csv")
T = pd.read_csv(f"{ROOT}/results/{TAG}_tests.csv")
RS = pd.read_csv(f"{ROOT}/prev/retest_main_strata.csv")
RT = pd.read_csv(f"{ROOT}/prev/retest_main_tests.csv")
R3 = pd.read_csv(f"{ROOT}/prev/r312_main_z_strata.csv")

ORDER = ["M<1", "1<=M<2", "2<=M<3", "3<=M<4", "M>=4", "POOLED"]
XL = ["M < 1", "1-2", "2-3", "3-4", "M >= 4", "all M >= 3\n(pooled)"]
xs = np.arange(len(ORDER))


def pt(ax, x, d, lo, hi, col, filled, label=None, n=None):
    if not np.isfinite(d):
        return
    ax.errorbar([x], [d], yerr=[[d - lo], [hi - d]] if np.isfinite(lo) else None, fmt="o", ms=6.5, lw=1.8,
                color=col, mfc=col if filled else "white", mec=col, mew=1.6, capsize=0, label=label)


fig, axes = plt.subplots(2, 2, figsize=(10, 7.2), dpi=200, sharex=True)
for j, net in enumerate(("NC", "SC")):
    for i, (comp, title) in enumerate((("a2_minus_c2", "PRIMARY: UBM gain over HAND_FULL (amplitude-ratio HAND)"),
                                       ("a_minus_c", "UBM gain over HAND_BASE"))):
        ax = axes[i, j]
        # this run, SNR-matched
        s = S[(S.net == net) & (S.stratum == "snr_refit_magnitude") & (S.comparison == comp)].set_index("bin")
        tname = "PRIMARY_M3_snr_refit_pooled_a2_minus_c2" if comp == "a2_minus_c2" else "K3_M3_snr_refit_pooled_a_minus_c"
        t = T[(T.net == net) & (T.test == tname)].iloc[0]
        for k, b in enumerate(ORDER):
            if b == "POOLED":
                pt(ax, k - 0.2, t.point, t.ci_lo, t.ci_hi, C_THIS, True)
            elif b in s.index:
                pt(ax, k - 0.2, s.loc[b, "delta"], s.loc[b, "ci_lo"], s.loc[b, "ci_hi"], C_THIS, True,
                   "This run (fresh years), SNR-matched" if k == 0 else None)
        # retest: unmatched by bin (hollow); pooled SNR-matched M>=3 only for a - c (filled)
        r = RS[(RS.net == net) & (RS.stratum == "magnitude") & (RS.comparison == comp)].set_index("bin")
        for k, b in enumerate(ORDER[:-1]):
            if b in r.index:
                pt(ax, k, r.loc[b, "delta"], r.loc[b, "ci_lo"], r.loc[b, "ci_hi"], C_RE, False,
                   "Broadband retest, unmatched" if k == 0 else None)
        if comp == "a_minus_c":
            rt = RT[(RT.net == net) & (RT.test == "K3_M3_snr_refit_pooled_a_minus_c")].iloc[0]
            pt(ax, 5, rt.point, rt.ci_lo, rt.ci_hi, C_RE, True, "Broadband retest, SNR-matched (pooled only)")
        else:
            rt = RT[(RT.net == net) & (RT.test == "K2_M3_a2_minus_c2")].iloc[0]
            pt(ax, 5, rt.point, rt.ci_lo, rt.ci_hi, C_RE, False)
        # R3-12: NC short-period, a - c only, unmatched bins M<2, 2-3, >=3
        if net == "NC" and comp == "a_minus_c":
            m = R3[R3.stratum == "magnitude"].set_index("bin")
            for b, x in (("M<2", 0.5), ("2<=M<3", 2), ("M>=3", 5)):
                pt(ax, x + 0.2, m.loc[b, "delta_a_minus_c"], m.loc[b, "ci_lo"], m.loc[b, "ci_hi"], C_R3, False,
                   "R3-12 (short-period), unmatched" if b == "M<2" else None)
        ax.axhline(0, color=TXT2, lw=1)
        ax.axhline(0.05, color=GREY, lw=1, ls="--")
        ax.axvspan(2.5, 5.5, color="#f6f6f6", zorder=0)
        ax.set_title(f"{net}: {title}" if i == 0 else f"{net}: {title} (secondary)", fontsize=8.5, color=TXT, loc="left")
        if j == 0:
            ax.set_ylabel("MAE(reference) - MAE(+UBM)\n(magnitude units, 95% CI)")
        ax.set_xticks(xs, XL)
        if i == 0 and j == 0:
            ax.text(-0.45, 0.052, "pass bar 0.05", fontsize=7.5, color=TXT2, va="bottom")
h, l = [], []
for ax in axes.flat:
    for hh, ll in zip(*ax.get_legend_handles_labels()):
        if ll not in l:
            h.append(hh); l.append(ll)
fig.legend(h, l, loc="lower center", ncol=2, frameon=False, fontsize=8, bbox_to_anchor=(0.5, 0.045))
fig.text(0.01, 0.005, "Filled = SNR-matched refits (log-snr tertiles, pooled). Hollow = unmatched: R3-12 and the retest did not save "
         "SNR-matched results by magnitude bin.\nR3-12 had no HAND_FULL model and no broadband NC primary; its bins are M<2 (plotted between 'M<1' and '1-2'), 2-3, >=3.",
         fontsize=6.5, color=TXT2)
fig.tight_layout(rect=(0, 0.12, 1, 1))
fig.savefig(f"{ROOT}/figures/snr_matched_gain_by_magnitude_three_runs.png")
plt.close(fig)

# 2. test summary
rows = [("PRIMARY: SNR-matched, over HAND_FULL", "PRIMARY_M3_snr_refit_pooled_a2_minus_c2"),
        ("Unmatched, over HAND_FULL", "K2_M3_a2_minus_c2"),
        ("SNR-matched, over HAND_BASE", "K3_M3_snr_refit_pooled_a_minus_c"),
        ("Unmatched, over HAND_BASE", "H1_M3_a_minus_c"),
        ("UBM vs PERM (PERM-c minus c)", "K4_M3_pc_minus_c")]
fig, ax = plt.subplots(figsize=(7.5, 3.8), dpi=200)
for k, (net, col) in enumerate((("NC", C_THIS), ("SC", C_RE))):
    for i, (lab, tn) in enumerate(rows):
        t = T[(T.net == net) & (T.test == tn)]
        if len(t):
            t = t.iloc[0]
            y = len(rows) - 1 - i + (0.15 if k == 0 else -0.15)
            ax.errorbar([t.point], [y], xerr=[[t.point - t.ci_lo], [t.ci_hi - t.point]], fmt="o", ms=6, color=col,
                        mec="white", mew=1.2, lw=1.8, label=net if i == 0 else None)
ax.axvline(0, color=TXT2, lw=1)
ax.axvline(0.05, color=GREY, lw=1, ls="--")
ax.set_yticks(range(len(rows)), [r[0] for r in rows][::-1])
ax.set_xlabel("M >= 3 gain, magnitude units (95% CI); dashed = 0.05 pass bar for the PRIMARY")
ax.legend(frameon=False, loc="lower right")
fig.tight_layout()
fig.savefig(f"{ROOT}/figures/primary_and_secondary_tests.png")
print("figures written")
