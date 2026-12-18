"""Figures for round 2 from results/*.json."""
import json, sys, os
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

R, F = sys.argv[1], sys.argv[2]; os.makedirs(F, exist_ok=True)
J = lambda n: json.load(open(f"{R}/{n}.json"))
A, B, D = J("primary_family_A"), J("kill_family_B"), J("descriptive")
C = {"UBM": "#2a6f97", "PERM": "#a9a9a9", "HAND": "#e07a5f", "DELTA": "#81b29a", "null": "#cccccc"}
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})

# Fig 1: main zero-shot comparisons
af = D["all_features_mouse"]
tasks = [("P1", "NREM vs wake"), ("K2", "NREM vs quiet wake"), ("P4", "REM vs NREM"), ("K9", "REM looks like wake?")]
fig, ax = plt.subplots(figsize=(8, 3.6))
w = 0.2
for j, (f, lab) in enumerate([("UBM", "UBM (human brains)"), ("PERM", "Scrambled weights (best)"), ("HAND", "9 handcrafted"), ("DELTA", "Delta power only")]):
    vals = []
    for t, _ in tasks:
        if f == "PERM": vals.append(max(af[p].get(t, np.nan) for p in ["PERM0", "PERM1", "PERM2"]))
        else: vals.append(af[f].get(t, np.nan))
    ax.bar(np.arange(len(tasks)) + (j - 1.5) * w, vals, w, color=C[f], label=lab)
ax.axhline(0.5, color="k", lw=0.8, ls=":")
ax.set_xticks(range(len(tasks))); ax.set_xticklabels([t[1] for t in tasks]); ax.set_ylim(0.3, 1.0)
ax.set_ylabel("Mean per-mouse AUC (zero-shot)"); ax.legend(frameon=False, fontsize=8, ncol=2, loc="upper right")
ax.set_title("Probe trained only on human sleep, scored on 92 mice from 5 labs")
fig.tight_layout(); fig.savefig(f"{F}/fig1_zero_shot_mouse.png", dpi=200); plt.close(fig)

# Fig 2: per lab
labs = D["K6_per_lab"]["labs"]
fig, ax = plt.subplots(figsize=(7, 3.2))
L = sorted(labs)
for j, f in enumerate(["UBM", "HAND", "DELTA"]):
    ax.bar(np.arange(len(L)) + (j - 1) * 0.25, [labs[l][f]["P1"] for l in L], 0.25, color=C[f], label=f)
ax.axhline(0.5, color="k", lw=0.8, ls=":"); ax.set_xticks(range(len(L)))
ax.set_xticklabels([f"{l}\n(n={labs[l]['n_mice']})" for l in L]); ax.set_ylabel("NREM vs wake AUC"); ax.set_ylim(0.3, 1)
ax.legend(frameon=False, fontsize=8); ax.set_title("Each lab separately (K6)")
fig.tight_layout(); fig.savefig(f"{F}/fig2_per_lab.png", dpi=200); plt.close(fig)

# Fig 3: kill tests that manipulate the input
fig, axs = plt.subplots(1, 3, figsize=(11, 3.6))
k4, k5 = D["K4_time_reversal"], D["K5_position_swap_Oz"]
ax = axs[0]
labels = ["real", "phase-\nrandomised", "time-\nreversed", "declared\nat Oz"]
for i, t in enumerate(["P1", "P4"]):
    v = [k4[t]["real"], B["K3a" if t == "P1" else "K3b"]["surrogate_auc"], k4[t]["reversed"], k5[t]["oz"]]
    ax.plot(range(4), v, "o-", color=["#2a6f97", "#9b5de5"][i], label={"P1": "NREM vs W", "P4": "REM vs NREM"}[t])
ax.set_xticks(range(4)); ax.set_xticklabels(labels, fontsize=8); ax.axhline(0.5, color="k", lw=0.8, ls=":"); ax.set_ylim(0.3, 1)
ax.set_ylabel("UBM AUC"); ax.legend(frameon=False, fontsize=8); ax.set_title("Input manipulations (K3-K5)")
ax = axs[1]
wp = D["K11_time_warp"]; ks = sorted(wp, key=float)
for f in ["UBM", "HAND"]:
    ax.plot([float(k) for k in ks], [wp[k][f]["P1"] for k in ks], "o-", color=C[f], label=f"{f} NREM vs W")
    ax.plot([float(k) for k in ks], [wp[k][f]["P4"] for k in ks], "s--", color=C[f], label=f"{f} REM vs NREM")
ax.set_xscale("log", base=2); ax.set_xticks([0.5, 1, 2, 3]); ax.set_xticklabels(["×0.5\n(slower)", "×1", "×2", "×3\n(faster)"])
ax.axhline(0.5, color="k", lw=0.8, ls=":"); ax.set_ylim(0.15, 1); ax.legend(frameon=False, fontsize=6.5, loc="lower left", ncol=2); ax.set_title("Playback speed (K11)")
ax = axs[2]
ph = D["K10_phantom"]["conditions"]; cs = sorted(ph)
bot = np.zeros(len(cs))
for s, (nm, col) in enumerate([("W", "#f2cc8f"), ("NREM", "#2a6f97"), ("REM", "#9b5de5")]):
    v = np.array([ph[c]["mean_p_W_NREM_REM"][s] for c in cs]); ax.bar(range(len(cs)), v, bottom=bot, color=col, label=nm); bot += v
ax.set_xticks(range(len(cs))); ax.set_xticklabels(cs, rotation=30, fontsize=8); ax.set_ylabel("mean probability")
ax.legend(frameon=False, fontsize=8); ax.set_title("Phantom head, no brain (K10)")
fig.tight_layout(); fig.savefig(f"{F}/fig3_kill_tests.png", dpi=200); plt.close(fig)
print("figures written")

# Fig 4 (exploratory, post hoc): declared electrode position sweep
pp = f"{R}/exploratory_position_sweep.json"
if os.path.exists(pp):
    E = json.load(open(pp))["results"]; ks = list(E)
    fig, ax = plt.subplots(figsize=(7.5, 3.4))
    ax.plot(range(len(ks)), [E[k]["P1"] for k in ks], "o-", color=C["UBM"], label="UBM NREM vs wake")
    ax.plot(range(len(ks)), [E[k]["P4"] for k in ks], "s--", color="#9b5de5", label="UBM REM vs NREM")
    ax.axhline(af["HAND"]["P1"], color=C["HAND"], lw=1.2, label=f"handcrafted NREM vs wake ({af['HAND']['P1']:.2f}, position-free)")
    ax.axhline(af["DELTA"]["P4"], color=C["DELTA"], lw=1.2, ls="--", label=f"delta-only REM vs NREM ({af['DELTA']['P4']:.2f}, position-free)")
    ax.axhline(0.5, color="k", lw=0.8, ls=":")
    ax.set_xticks(range(len(ks))); ax.set_xticklabels([k + (" (pre-reg)" if k == "Fp1" else "") for k in ks])
    ax.set_ylim(0, 1); ax.set_ylabel("Mean per-mouse AUC"); ax.set_xlabel("Position the mouse electrode is declared at (same signal)")
    ax.set_title("Exploratory: a made-up coordinate swings the answer"); ax.legend(frameon=False, fontsize=7, loc="lower left")
    fig.tight_layout(); fig.savefig(f"{F}/fig4_position_sweep_exploratory.png", dpi=200); plt.close(fig)
    print("fig4 written")

# Fig 5 (round 3 position audit)
p3 = f"{R}/round3_position_audit.json"
if os.path.exists(p3):
    S3 = json.load(open(p3))["summary"]
    titles = {"Q1_within_site_EEG": "Q1 within-site, mouse EEG", "Q2_within_site_EMG": "Q2 within-site, mouse EMG as 'EEG'",
              "Q3_zero_shot_matched": "Q3 zero-shot, human and mouse\ndeclared at the same position"}
    fig, axs = plt.subplots(1, 3, figsize=(12, 3.8), sharey=True)
    for ax, q in zip(axs, titles):
        for task, col, mk in [("NREM_vs_W", C["UBM"], "o-"), ("REM_vs_NREM", "#9b5de5", "s--")]:
            d = S3[q][task]; ks = list(d["ubm_by_position"])
            ax.plot(range(len(ks)), [d["ubm_by_position"][k] for k in ks], mk, color=col, label=f"UBM {task.replace('_', ' ')} (R={d['R']:.2f}, {d['call']})")
            ax.axhline(d["hand"], color=col, lw=0.9, ls=":", alpha=0.8)
        ax.axhline(0.5, color="k", lw=0.6, ls=":")
        ax.set_xticks(range(len(ks))); ax.set_xticklabels(ks, fontsize=8); ax.set_ylim(0, 1); ax.set_title(titles[q], fontsize=9)
        ax.legend(frameon=False, fontsize=6.5, loc="lower left")
    axs[0].set_ylabel("Mean per-mouse AUC (dotted = handcrafted)")
    fig.suptitle("Round 3: does the made-up electrode position change the answer?", fontsize=10)
    fig.tight_layout(); fig.savefig(f"{F}/fig5_round3_position_audit.png", dpi=200); plt.close(fig)
    print("fig5 written")
