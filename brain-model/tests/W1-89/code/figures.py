"""Two static figures from results JSON. Usage: figures.py RESULTS_DIR OUT_DIR"""
import json, sys, os
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
R, O = sys.argv[1], sys.argv[2]
fp = lambda p: "<0.001" if p < 0.001 else f"{p:.3f}"
BLUE, GREY, INK, INK2 = "#257de0", "#c8c8c8", "#1f1f1f", "#6b6b6b"
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": GREY,
                     "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2, "axes.titlecolor": INK})
s1 = json.load(open(f"{R}/s1_sleep_probe.json"))["results"]
names = {"ubm": "UBM", "perm0": "PERM s0", "perm1": "PERM s1", "perm2": "PERM s2", "hand": "HAND13", "ubm4": "UBM C/O only", "hand4": "HAND C/O only"}
ks = [k for k in names if k in s1]
fig, ax = plt.subplots(1, 2, figsize=(9, 3.4), dpi=200)
for a, met, t in ((ax[0], "macro_auc", "5-stage macro AUC"), (ax[1], "n1_vs_rest_auc", "N1 vs rest AUC")):
    v = [s1[k][met] for k in ks]
    a.barh(range(len(ks)), v, color=[BLUE if k == "ubm" else GREY for k in ks], height=0.6)
    for i, x in enumerate(v): a.text(x + 0.005, i, f"{x:.3f}", va="center", color=INK, fontsize=8)
    a.set_yticks(range(len(ks))); a.set_yticklabels([names[k] for k in ks]); a.invert_yaxis()
    a.set_xlim(0.5, 1.0); a.set_title(t, loc="left", fontsize=10); a.axvline(0.5, color=GREY, lw=0.8)
fig.suptitle("Sleep probe on held-out BOAS people (5-fold, grouped by person)", x=0.01, ha="left", color=INK, fontsize=11)
fig.tight_layout(); fig.savefig(f"{O}/fig1_sleep_probe_S1.png"); plt.close(fig)
pr = json.load(open(f"{R}/ds004572_primary.json"))["by_feature_set"]
cmp = [k for k in ["ubm", "hand", "ta", "perm0"] if k in pr]
fig, ax = plt.subplots(1, len(cmp), figsize=(3.0 * len(cmp), 3.2), dpi=200)
lab = {"ubm": "UBM probe P(N1)", "hand": "HAND13 probe P(N1)", "ta": "log theta/alpha", "perm0": "PERM s0 probe P(N1)"}
for a, k in zip(ax, cmp):
    sm = pr[k]["segment_means"]; cm = pr[k]["condition_means"]
    xs = ["rest", "sham", "true"]; vals = [sm.get("rest"), cm.get("0.0", cm.get("0")), cm.get("1.0", cm.get("1"))]
    a.plot(range(3), vals, "o-", color=BLUE, lw=2, ms=8, mec="white", mew=2)
    a.set_xticks(range(3)); a.set_xticklabels(["eyes-closed\nrest", "sham\ninduction", "true\nhypnosis"])
    p1 = pr[k]["P1_true_vs_sham"]; p2 = pr[k]["P2_vs_time_matched_rest"]
    a.set_title(f"{lab[k]}\nP1 dz={p1['dz_adj']:.2f} p={fp(p1['p_perm_one_sided'])}; P2 dz={p2['dz']:.2f} p={fp(p2['p_signflip_one_sided'])}", loc="left", fontsize=8.5)
    a.margins(x=0.2)
fig.suptitle("ds004572: mean over subjects (P1 = true vs sham, position-adjusted; P2 = trials vs time-matched rest)", x=0.01, ha="left", fontsize=10, color=INK)
fig.tight_layout(); fig.savefig(f"{O}/fig2_ds004572_conditions.png"); plt.close(fig)
print("figures written")
