import os, json, numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
os.chdir(os.environ.get("R31ROOT", "DATA_DIR/r31")); os.makedirs("figures", exist_ok=True)
C = {"ubm": "#2a6fdb", "hand": "#e07b39", "perm": "#9a9a9a", "routeA": "#56a36c"}
la = pd.read_csv("results/loco_auc.csv")
ctry = [c for c in la.country.unique()]
fig, ax = plt.subplots(figsize=(8, 4)); w = 0.2
for i, a in enumerate(["ubm", "hand", "perm", "routeA"]):
    v = la[la.arm == a].set_index("country").loc[ctry, "auc"]
    ax.bar(np.arange(len(ctry)) + (i - 1.5) * w, v, w, label=a.upper() if a != "routeA" else "Route A", color=C[a])
ax.axhline(0.5, color="k", lw=0.8, ls="--"); ax.set_xticks(range(len(ctry))); ax.set_xticklabels([c.capitalize() if c != "POOLED" else "Pooled (31 sites)" for c in ctry])
ax.set_ylabel("Site-level AUC (held-out country)"); ax.set_ylim(0, 1.05); ax.legend(frameon=False, ncol=4, fontsize=8)
ax.set_title("Leave-one-country-out: healthy vs degraded"); fig.tight_layout(); fig.savefig("figures/fig1_loco_auc.png", dpi=150)
ms = pd.read_csv("results/moreton_scores.csv"); s = json.load(open("results/summary.json"))
fig, axs = plt.subplots(1, 2, figsize=(8, 3.5), sharey=False)
for ax, a in zip(axs, ["ubm", "hand"]):
    g = ms[ms.arm == a]
    for k, x in [("H", 0), ("D", 1)]:
        v = g[g.cls == k].score; ax.scatter(np.full(len(v), x) + np.random.default_rng(0).uniform(-.08, .08, len(v)), v, color=C[a] if k == "H" else "#555", s=25)
    ax.set_xticks([0, 1]); ax.set_xticklabels(["Healthy (Myora)", "Degraded (Goat Is.)"]); ax.set_title(f"{a.upper()}: Moreton AUC = {s['P2'][a]:.2f}")
    ax.set_ylabel("Model score (+ = healthy)")
fig.suptitle("Transfer: trained on all MARRS, tested on Moreton Bay files"); fig.tight_layout(); fig.savefig("figures/fig2_moreton_transfer.png", dpi=150)
rp = pd.read_csv("results/site_scores_loco.csv"); rp = rp[rp.arm == "ubm"]
cs = [c for c in rp[rp.cls == "R"].country.unique()]
fig, axs = plt.subplots(1, len(cs), figsize=(3 * len(cs), 3.5))
for ax, c in zip(np.atleast_1d(axs), cs):
    g = rp[rp.country == c]
    for k, x, col in [("H", 0, "#2a6fdb"), ("R", 1, "#56a36c"), ("D", 2, "#c0392b")]:
        v = g[g.cls == k].loco_score; ax.scatter(np.full(len(v), x), v, color=col, s=30); 
        if len(v): ax.hlines(v.mean(), x - .25, x + .25, color=col)
    ax.set_xticks([0, 1, 2]); ax.set_xticklabels(["H", "R", "D"]); ax.set_title(c.capitalize())
np.atleast_1d(axs)[0].set_ylabel("UBM LOCO score (+ = healthy)")
fig.suptitle("Restored sites on the H-D axis learned without them"); fig.tight_layout(); fig.savefig("figures/fig3_restored_placement.png", dpi=150)
nu = pd.read_csv("results/perm_null.csv")
fig, ax = plt.subplots(figsize=(5, 3.2)); ax.hist(nu.null_ubm, 30, color="#bbb"); ax.axvline(s["loco"]["ubm"]["pooled_auc"], color=C["ubm"], lw=2, label="UBM observed")
ax.axvline(s["loco"]["hand"]["pooled_auc"], color=C["hand"], lw=2, ls="--", label="HAND observed"); ax.set_xlabel("Pooled LOCO AUC"); ax.legend(frameon=False, fontsize=8)
ax.set_title("Site-label permutation null (UBM, 200 reps)"); fig.tight_layout(); fig.savefig("figures/fig4_perm_null.png", dpi=150)
print("figures ok")
