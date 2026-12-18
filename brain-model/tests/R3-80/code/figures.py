import json, os
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

R = "DATA_DIR/r380"; RES = f"{R}/results"; FIG = f"{R}/figures"; os.makedirs(FIG, exist_ok=True)
COL = {"UBM": "#2a6fdb", "PERM": "#9a9a9a", "HAND": "#e07b39"}
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})

# 1. per-person post-pre (ds002094)
df = pd.read_csv(f"{RES}/ds002094_per_person.csv"); df = df[df.excluded == False].sort_values("D_UBM")
fig, ax = plt.subplots(figsize=(7, 4))
x = np.arange(len(df))
for i, k in enumerate(["UBM", "PERM", "HAND"]):
    ax.scatter(x + (i - 1) * 0.22, df[f"D_{k}"], color=COL[k], label=k, s=22, zorder=3)
ax.axhline(0, color="k", lw=0.8)
ax.set_xticks(x); ax.set_xticklabels(df["sub"].str.replace("sub-", ""), rotation=90, fontsize=7)
ax.set_ylabel("post − pre, mean P(N2)+P(N3)"); ax.set_title("ds002094: per-person shift after a single TMS pulse")
ax.legend(frameon=False); fig.tight_layout(); fig.savefig(f"{FIG}/per_person_post_minus_pre.png", dpi=160); plt.close(fig)

# 2. active vs control (ds008037)
p2 = f"{RES}/ds008037_per_person.csv"
if os.path.exists(p2):
    d2 = pd.read_csv(p2); d2 = d2[d2.excluded == False]
    if len(d2):
        fig, axs = plt.subplots(1, 2, figsize=(8, 4))
        ax = axs[0]
        for _, r in d2.iterrows():
            ax.plot([0, 1], [r.D2_control_UBM, r.D2_premotor_UBM], color="#bbbbbb", lw=0.8)
        ax.plot([0, 1], [d2.D2_control_UBM.median(), d2.D2_premotor_UBM.median()], color=COL["UBM"], lw=2.5, marker="o")
        ax.axhline(0, color="k", lw=0.8); ax.set_xticks([0, 1]); ax.set_xticklabels(["control (shoulder)", "premotor"])
        ax.set_ylabel("post − rest, P(N2)+P(N3) (UBM)"); ax.set_title("ds008037, per person")
        ax = axs[1]
        for i, k in enumerate(["UBM", "PERM", "HAND"]):
            ax.scatter(np.full(len(d2), i) + np.random.default_rng(0).uniform(-0.15, 0.15, len(d2)), d2[f"A_{k}"], color=COL[k], s=14)
            ax.plot([i - 0.25, i + 0.25], [d2[f"A_{k}"].median()] * 2, color="k", lw=2)
        ax.axhline(0, color="k", lw=0.8); ax.set_xticks([0, 1, 2]); ax.set_xticklabels(["UBM", "PERM", "HAND"])
        ax.set_ylabel("premotor post − control post"); ax.set_title("Active minus control")
        fig.tight_layout(); fig.savefig(f"{FIG}/active_vs_control.png", dpi=160); plt.close(fig)

# 3. time course
tc = pd.read_csv(f"{RES}/ds002094_timecourse_per_person.csv")
if len(tc):
    fig, axs = plt.subplots(1, 2, figsize=(9, 3.8), sharex=True)
    for ax, col, lab in [(axs[0], "PN2", "P(N2)"), (axs[1], "S", "P(N2)+P(N3)")]:
        for k in ["UBM", "PERM", "HAND"]:
            t = tc[tc.feat == k]
            piv = t.pivot(index="sub", columns="offset", values=col)
            piv = piv.sub(piv.iloc[:, 0], axis=0)  # relative to first (pure pre) window
            m = piv.mean(); se = piv.std() / np.sqrt(len(piv))
            ctr = m.index.values + 1.0  # window centre
            ax.plot(ctr, m.values, color=COL[k], label=k, marker="o", ms=3)
            ax.fill_between(ctr, (m - se).values, (m + se).values, color=COL[k], alpha=0.15)
        ax.axvline(0, color="k", lw=0.8, ls="--"); ax.axhline(0, color="k", lw=0.5)
        ax.set_xlabel("centre of 2-s window relative to pulse (s)"); ax.set_ylabel(f"change in {lab} vs window at −2.03 s")
    axs[0].legend(frameon=False); axs[0].set_title("Time course (150 pulses/person)")
    fig.tight_layout(); fig.savefig(f"{FIG}/timecourse_PN2.png", dpi=160); plt.close(fig)
print("figures done")
