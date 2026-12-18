"""Holm correction over the 7 pre-registered tests, verdicts, and figures."""
import json

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

import common as C  # noqa: E402

R = "DATA_DIR/ubm-discovery/results"
FIG = "DATA_DIR/ubm-discovery/figures"
BLUE, ORANGE, AQUA, GREY, INK, INK2 = "#257de0", "#f47230", "#00b894", "#9c9c9c", "#191919", "#666666"
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2,
                     "font.family": "DejaVu Sans"})

e1 = json.load(open(f"{R}/exp1_plants.json"))
e2 = json.load(open(f"{R}/exp2_volcano_ts1.0.json"))
e3 = json.load(open(f"{R}/exp3_seizure_volcano.json"))

tests = []
for i, t in enumerate(["T1_light", "T2_rain", "T3_humidity", "T4_temperature", "T5_response"]):
    r = e1[t]
    bp = r["best_perm"]
    tests.append(dict(id=f"P{i + 1}", exp="1 plants", task=t, ubm=r["UBM-small"]["pooled_auc"], perm=r[bp]["pooled_auc"],
                      hand=r["HAND"]["pooled_auc"], diff=r[f"UBM-small_vs_{bp}"]["diff"],
                      ci=r[f"UBM-small_vs_{bp}"]["ci95"], p=r[f"UBM-small_vs_{bp}"]["p_one_sided"],
                      p_hand=r["UBM-small_vs_HAND"]["p_one_sided"], shuf_p=r["shuf"]["p"],
                      consistency=r["direction_consistency_vs_best_perm"]))
bp = e2["best_perm"]
tests.append(dict(id="P6", exp="2 volcano", task="LP/VT/NTR cross-campaign", ubm=e2["models"]["UBM-small"]["pooled_auc"],
                  perm=e2["models"][bp]["pooled_auc"], hand=e2["models"]["HAND"]["pooled_auc"],
                  diff=e2[f"UBM-small_vs_{bp}"]["diff"], ci=e2[f"UBM-small_vs_{bp}"]["ci95"],
                  p=e2[f"UBM-small_vs_{bp}"]["p_one_sided"], p_hand=e2["UBM-small_vs_HAND"]["p_one_sided"],
                  shuf_p=max(v["p"] for v in e2["shuf"].values()), consistency=None))
bp = e3["best_perm"]
m3 = e3["models"]
tests.append(dict(id="P7", exp="3 seizure->volcano", task="zero-shot events vs noise",
                  ubm=m3["UBM-small"]["zeroshot_auc_events_vs_noise"], perm=m3[bp]["zeroshot_auc_events_vs_noise"],
                  hand=m3["HAND"]["zeroshot_auc_events_vs_noise"], diff=e3[f"UBM-small_vs_{bp}"]["diff"],
                  ci=e3[f"UBM-small_vs_{bp}"]["ci95"], p=e3[f"UBM-small_vs_{bp}"]["p_one_sided"],
                  p_hand=e3["UBM-small_vs_HAND"]["p_one_sided"], shuf_p=e3["zeroshot_label_perm_p"], consistency=None))
adj = C.holm([t["p"] for t in tests])
for t, a in zip(tests, adj):
    t["p_holm"] = float(a)

lines = ["| Test | Experiment / task | UBM-small AUC | best PERM AUC | HAND AUC | UBM−PERM [95% CI] | p (raw) | p (Holm) | UBM>HAND p | label-shuffle p |",
         "|---|---|---|---|---|---|---|---|---|---|"]
for t in tests:
    lines.append(f"| {t['id']} | {t['exp']}: {t['task']} | {t['ubm']:.3f} | {t['perm']:.3f} | {t['hand']:.3f} | "
                 f"{t['diff']:+.3f} [{t['ci'][0]:+.3f}, {t['ci'][1]:+.3f}] | {t['p']:.4f} | {t['p_holm']:.4f} | "
                 f"{t['p_hand']:.3f} | {t['shuf_p']:.4f} |")
open(f"{R}/primary_tests_table.md", "w").write("\n".join(lines) + "\n")
json.dump(tests, open(f"{R}/primary_tests.json", "w"), indent=1, default=float)
print("\n".join(lines))


def bars(ax, rows, title, chance=0.5):
    x = np.arange(len(rows))
    w = 0.26
    for k, (key, col, lab) in enumerate([("ubm", BLUE, "UBM pretrained on human brains"),
                                         ("perm", ORANGE, "Same network, weights scrambled"),
                                         ("hand", AQUA, "Handcrafted spectral features")]):
        vals = [r[key] for r in rows]
        ax.bar(x + (k - 1) * w, vals, w - 0.03, color=col, label=lab, zorder=2)
        for xi, v in zip(x + (k - 1) * w, vals):
            ax.text(xi, v + 0.008, f"{v:.2f}", ha="center", va="bottom", fontsize=6.5, color=INK2)
    ax.axhline(chance, color=GREY, lw=1, ls="--", zorder=1)
    ax.text(-0.45, chance + 0.005, "chance", ha="left", va="bottom", fontsize=7, color=INK2)
    ax.set_xticks(x, [r["label"] for r in rows])
    ax.set_ylim(0.4, 1.02)
    ax.set_ylabel("held-out AUC")
    ax.set_title(title, loc="left", fontsize=10, color=INK)
    for xi, r in zip(x, rows):
        star = "*" if r["p_holm"] < 0.05 else "n.s."
        ax.text(xi, 1.0, f"UBM vs scrambled: {star}", ha="center", fontsize=6.5, color=INK)


labels = {"T1_light": "Day vs night\n(ivy)", "T2_rain": "Rain vs dry\n(ivy)", "T3_humidity": "Humid vs dry air\n(ivy)",
          "T4_temperature": "Warm vs cool\n(ivy)", "T5_response": "Before vs after\nstimulus (18 genera)",
          "LP/VT/NTR cross-campaign": "Volcano event type\n(train 1 yr, test other)",
          "zero-shot events vs noise": "Seizure detector on\nvolcano (zero-shot)"}
for t in tests:
    t["label"] = labels[t["task"]]

fig, axes = plt.subplots(1, 2, figsize=(11, 3.8), gridspec_kw={"width_ratios": [5, 2.3]})
bars(axes[0], tests[:5], "Exp 1 · Plants read by a human-brain model")
bars(axes[1], tests[5:], "Exp 2–3 · Volcanoes")
axes[0].legend(loc="lower left", fontsize=7, frameon=False, ncol=3, bbox_to_anchor=(0, -0.32))
fig.text(0.01, 0.005, "AUC on held-out plants / campaigns. * = pretrained beats best of 3 scrambled-weight copies, "
         "Holm-corrected over 7 pre-registered tests. Values above bars.", fontsize=7, color=INK2)
fig.tight_layout(rect=(0, 0.03, 1, 1))
fig.savefig(f"{FIG}/fig1_primary_results.png", dpi=200)
print("saved fig1")

# Fig 2: per-plant consistency for ivy tasks
fig, ax = plt.subplots(figsize=(6.5, 3.2))
tasks = ["T1_light", "T2_rain", "T3_humidity", "T4_temperature"]
for j, t in enumerate(tasks):
    r = e1[t]
    bp = r["best_perm"]
    for k, (pu, pp) in enumerate(zip(r["UBM-small"]["per_fold_auc"], r[bp]["per_fold_auc"])):
        xx = j + (k - 1.5) * 0.15
        ax.plot([xx, xx], [pp, pu], color=GREY, lw=1, zorder=1)
        ax.scatter([xx], [pu], s=28, color=BLUE, zorder=3, edgecolor="white", linewidth=1.5,
                   label="UBM pretrained" if (j, k) == (0, 0) else None)
        ax.scatter([xx], [pp], s=28, color=ORANGE, zorder=3, edgecolor="white", linewidth=1.5,
                   label="best scrambled copy" if (j, k) == (0, 0) else None)
ax.axhline(0.5, color=GREY, ls="--", lw=1)
ax.set_xticks(range(4), [labels[t].replace("\n(ivy)", "") for t in tasks])
ax.set_ylabel("AUC, each held-out ivy plant")
ax.set_title("Exp 1a · Each dot pair is one plant left out of training (P1, P2, P3, P5)", loc="left", fontsize=9)
ax.legend(frameon=False, fontsize=7, loc="lower right")
fig.tight_layout()
fig.savefig(f"{FIG}/fig2_ivy_per_plant.png", dpi=200)

# Fig 3: seizure scores by volcano class, per model
d = np.load(f"{R}/exp3_scores.npz")
fig, ax = plt.subplots(figsize=(6.5, 3.2))
names = [("UBM-small", BLUE, "UBM pretrained"), (e3["best_perm"], ORANGE, "scrambled"), ("HAND", AQUA, "handcrafted")]
cls = ["LP", "VT", "NTR"]
for j, (m, col, lab) in enumerate(names):
    for k in range(3):
        v = d[m][d["y"] == k]
        pos = k + (j - 1) * 0.25
        bp_ = ax.boxplot([v], positions=[pos], widths=0.2, patch_artist=True, showfliers=False)
        for b in bp_["boxes"]:
            b.set(facecolor=col, edgecolor=col, alpha=0.85)
        for el in ["medians"]:
            for b in bp_[el]:
                b.set(color="white", lw=1.5)
        for el in ["whiskers", "caps"]:
            for b in bp_[el]:
                b.set(color=col)
    ax.plot([], [], color=col, lw=6, label=lab)
ax.set_xticks(range(3), ["Long-period\n(fluid resonance)", "Volcano-tectonic\n(rock fracture)", "Background\nnoise"])
ax.set_ylabel("predicted P(seizure)")
ax.set_title("Exp 3 · A newborn-EEG seizure detector shown volcano seismograms", loc="left", fontsize=9)
ax.legend(frameon=False, fontsize=7)
fig.tight_layout()
fig.savefig(f"{FIG}/fig3_seizure_scores_volcano.png", dpi=200)
print("saved all")

# Fig 4: exploratory confound checks (post hoc)
ex = json.load(open(f"{R}/exp1_exploratory.json"))
rows = [("E1_T2_rain_leave_plant_and_month_out", "Rain\n(new plant +\nnew month)"),
        ("E2_rain_within_humid_RH85", "Rain\n(humid air only)"),
        ("E3_rain_at_night_only", "Rain\n(night only)"),
        ("E1_T3_humidity_leave_plant_and_month_out", "Humidity\n(new plant +\nnew month)"),
        ("E4_humidity_in_dry_windows_only", "Humidity\n(no rain ±2 h)"),
        ("E1_T1_light_leave_plant_and_month_out", "Day/night\n(new plant +\nnew month)"),
        ("E1_T4_temperature_leave_plant_and_month_out", "Temperature\n(new plant +\nnew month)")]
fig, ax = plt.subplots(figsize=(11, 3.6))
x = np.arange(len(rows))
w = 0.26
for k, (key, col, lab) in enumerate([("UBM-small", BLUE, "UBM pretrained on human brains"),
                                     ("perm", ORANGE, "Same network, weights scrambled (best of 3)"),
                                     ("HAND", AQUA, "Handcrafted spectral features")]):
    vals = [ex[r][ex[r]["best_perm"]] if key == "perm" else ex[r][key] for r, _ in rows]
    ax.bar(x + (k - 1) * w, vals, w - 0.03, color=col, label=lab, zorder=2)
    for xi, v in zip(x + (k - 1) * w, vals):
        ax.text(xi, v + 0.008, f"{v:.2f}", ha="center", va="bottom", fontsize=6.5, color=INK2)
ax.axhline(0.5, color=GREY, ls="--", lw=1)
ax.set_xticks(x, [l for _, l in rows], fontsize=7.5)
ax.set_ylim(0.4, 1.02)
ax.set_ylabel("held-out AUC")
ax.set_title("Exploratory (post hoc) confound checks, ivy · rain and humidity survive; day/night and temperature do not",
             loc="left", fontsize=9.5)
ax.legend(frameon=False, fontsize=7, ncol=3, loc="upper right")
fig.tight_layout()
fig.savefig(f"{FIG}/fig4_confound_checks.png", dpi=200)

# Fig 5: what the model sees - one rainy and one dry 26.7-min ivy window (preprocessed input)
import plants_data as P  # noqa: E402
d = P.ivy_windows()
m, y = P.ivy_labels(d)["T2_rain"]
rng = np.random.default_rng(3)
i_rain = rng.choice(np.where(m & (y == 1) & (d["plant"] == "P2"))[0])
i_dry = rng.choice(np.where(m & (y == 0) & (d["plant"] == "P2") & (d["radiation"] < 1))[0])
fig, axes = plt.subplots(2, 1, figsize=(8, 3.6), sharex=True)
tmin = np.arange(1600) / 60
for ax, i, lab, col in [(axes[0], i_rain, "raining", BLUE), (axes[1], i_dry, "dry (night)", INK2)]:
    ax.plot(tmin, d["x"][i, 0], lw=0.8, color=col)
    ax.set_ylabel("scaled\nvoltage", fontsize=7)
    ax.set_title(f"Ivy plant P2, {d['t0'][i][:16]} · {lab} · precip {float(d['precip'][i]):.1f} mm, RH {float(d['rh'][i]):.0f}%",
                 loc="left", fontsize=8)
axes[1].set_xlabel("minutes (one 8-s model window = 26.7 min of plant time)")
fig.tight_layout()
fig.savefig(f"{FIG}/fig5_example_windows.png", dpi=200)
print("saved fig4, fig5")
