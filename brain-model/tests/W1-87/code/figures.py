"""Figures for idea #87. usage: python figures.py <resultsdir> <figdir>"""
import os, sys, json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

res, fig = sys.argv[1], sys.argv[2]
os.makedirs(fig, exist_ok=True)
R = json.load(open(os.path.join(res, "main_results.json")))
S = json.load(open(os.path.join(res, "subject_scores_cross_pair.json")))
COL = {"ubm": "#2b6cb0", "perm": "#a0aec0", "hand": "#dd6b20", "alpha": "#38a169"}
LAB = {"ubm": "UBM", "perm": "PERM", "hand": "HAND", "alpha": "ALPHA only"}

# 1. AUC bars: within, cross, alpha-matched
f, ax = plt.subplots(1, 3, figsize=(12, 3.6), sharey=True)
panels = [("Within pair (H1)", R["H1_within_pair_subject_auc"]),
          ("Cross pair (H2)", R["H2_cross_pair_subject_auc"]),
          ("Cross pair, alpha-matched (K2)", R["K2_alpha_matched_subject_auc"])]
for a, (title, d) in zip(ax, panels):
    keys = list(d)
    for i, ft in enumerate(COL):
        vals = [d[k].get(ft, np.nan) if isinstance(d[k], dict) else np.nan for k in keys]
        a.bar(np.arange(len(keys)) + (i - 1.5) * 0.2, vals, 0.2, color=COL[ft], label=LAB[ft])
    a.set_xticks(range(len(keys))); a.set_xticklabels(keys); a.set_title(title, fontsize=10)
    a.axhline(0.5, color="k", lw=0.6, ls=":"); a.set_ylim(0, 1.02)
    a.spines[["top", "right"]].set_visible(False)
ax[0].set_ylabel("Subject-level AUC (infant vs adult)")
ax[2].legend(frameon=False, fontsize=8, loc="lower right")
plt.tight_layout(); plt.savefig(os.path.join(fig, "auc_overview.png"), dpi=150); plt.close()

# 2. Where do alpha-removed and eyes-open adults land on the infant axis?
f, ax = plt.subplots(figsize=(7, 3.4))
rows = []
for k, d in R["K3_synthetic_alpha_removal"].items():
    rows.append((f"Synthetic alpha removal ({k})", d))
rows.append(("Eyes closed -> open (probe A)", R["K4_natural_eyes_closed_to_open"]))
for j, (name, d) in enumerate(rows):
    for i, ft in enumerate(COL):
        ax.barh(j + (i - 1.5) * 0.2, d[ft]["F"], 0.2, color=COL[ft], label=LAB[ft] if j == 0 else None)
ax.axvline(0.5, color="k", ls="--", lw=0.8); ax.axvline(0, color="k", lw=0.6)
ax.set_yticks(range(len(rows))); ax.set_yticklabels([r[0] for r in rows], fontsize=8)
ax.set_xlabel("Fraction of the adult-to-infant gap moved (F)")
ax.legend(frameon=False, fontsize=8); ax.spines[["top", "right"]].set_visible(False)
plt.tight_layout(); plt.savefig(os.path.join(fig, "alpha_twin_fraction.png"), dpi=150); plt.close()

# 3. subject scores cross-pair, UBM vs HAND
f, ax = plt.subplots(1, 2, figsize=(9, 3.4), sharey=True)
for a, key in zip(ax, ["A->B", "B->A"]):
    for i, ft in enumerate(["ubm", "hand", "alpha"]):
        d = S[f"{key}|{ft}"]
        for inf, mk in ((1, "o"), (0, "s")):
            v = [r["score"] for r in d if r["infant"] == inf]
            a.scatter(np.full(len(v), i + (0.15 if inf else -0.15)) + np.random.default_rng(0).uniform(-.05, .05, len(v)),
                      v, s=10, marker=mk, color=COL[ft], alpha=0.7 if inf else 0.35)
    a.set_xticks(range(3)); a.set_xticklabels(["UBM", "HAND", "ALPHA"]); a.set_title(f"Train {key[0]}, test {key[-1]}  (o infant, s adult)", fontsize=9)
    a.spines[["top", "right"]].set_visible(False)
ax[0].set_ylabel("Subject mean P(infant)")
plt.tight_layout(); plt.savefig(os.path.join(fig, "subject_scores.png"), dpi=150); plt.close()
print("figures written")
