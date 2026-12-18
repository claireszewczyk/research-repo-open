"""Holm table over the addendum's 12 tests (K1-K12) and figures 6-8."""
import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

import common as C  # noqa: E402

R = "DATA_DIR/ubm-discovery/results"
FIG = "DATA_DIR/ubm-discovery/figures"
BLUE, ORANGE, AQUA, GREY, INK, INK2 = "#257de0", "#f47230", "#00b894", "#9c9c9c", "#191919", "#666666"
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2,
                     "font.family": "DejaVu Sans"})
FLOOR = 1 / 2000  # bootstrap / permutation resolution

k1 = json.load(open(f"{R}/kills_part1.json"))
k7 = json.load(open(f"{R}/kills_K7_synthpop.json"))
s2 = json.load(open(f"{R}/site2_vitis.json"))
mt = k1["maintenance"]["deviation7_primary_gap_scale"]
rows = [
    ("K1", "Timing: rain probe flags the window ending at the first gauge tip (no recorded rain yet) vs humid dry", k1["K1_lead_tau0"]["auc"], None, k1["K1_lead_tau0"]["p_one_sided"]),
    ("K2", "Timing: window holding the first 10 min of recorded rain vs humid dry", k1["K2_onset_tau10"]["auc"], None, k1["K2_onset_tau10"]["p_one_sided"]),
    ("K3", "Dew: rain probe flags likely dew mornings vs RH-matched humid nights", k1["dew"]["K3"]["auc"], None, k1["dew"]["K3"]["p_one_sided"]),
    ("K4", "Pops: pop count separates rain from dry", k1["K4_pop_count_rain_vs_dry"]["auc"], None, k1["K4_pop_count_rain_vs_dry"]["p_one_sided"]),
    ("K5", "Pops: UBM still beats scrambled weights + pop features", k1["K5_ubm_vs_perm_plus_pops"]["auc_ubm"], k1["K5_ubm_vs_perm_plus_pops"]["diff"], k1["K5_ubm_vs_perm_plus_pops"]["p_one_sided"]),
    ("K6", "Pops: UBM beats scrambled weights in windows with no pops", k1["K6_zero_pop_windows"]["auc_ubm"], k1["K6_zero_pop_windows"]["diff"], k1["K6_zero_pop_windows"]["p_one_sided"]),
    ("K7", "Pops: human-EEG pop probe (synthetic pops), UBM beats scrambled, zero-shot on ivy", k7["zero_shot_ivy_rain_auc"]["UBM-small"], k7["K7_ubm_vs_best_perm"]["diff"], k7["K7_ubm_vs_best_perm"]["p_one_sided"]),
    ("K8", "Maintenance (Dev. 7): UBM beats scrambled after dropping gap / scale-jump days", mt["UBM-small"], mt["vs_best_perm"]["diff"], mt["vs_best_perm"]["p_one_sided"]),
    ("K9", "Maintenance (Dev. 7): UBM beats handcrafted after dropping those days", mt["UBM-small"], mt["vs_hand"]["diff"], mt["vs_hand"]["p_one_sided"]),
    ("K10", "Second site (vineyard): ivy probe, unchanged, AUC > 0.5", s2["K10_ubm_auc_above_half"]["auc"], None, s2["K10_ubm_auc_above_half"]["p_one_sided"]),
    ("K11", "Second site: UBM beats scrambled", s2["auc"]["UBM-small"], s2["K11_ubm_vs_best_perm"]["diff"], s2["K11_ubm_vs_best_perm"]["p_one_sided"]),
    ("K12", "Second site: UBM beats handcrafted", s2["auc"]["UBM-small"], s2["K12_ubm_vs_hand"]["diff"], s2["K12_ubm_vs_hand"]["p_one_sided"]),
]
raw = np.array([max(r[4], FLOOR) for r in rows])
adj = C.holm(raw)
table = ["| Test | Question | UBM AUC | Difference | p (raw) | p (Holm) | Result |", "|---|---|---|---|---|---|---|"]
out = []
for r, pr, pa in zip(rows, raw, adj):
    res = "significant" if pa < 0.05 else "null"
    fmt = lambda p: "< 0.001" if p <= FLOOR else f"{p:.3f}"  # noqa: E731
    table.append(f"| {r[0]} | {r[1]} | {r[2]:.3f} | {'' if r[3] is None else f'{r[3]:+.3f}'} | {fmt(pr)} | {fmt(pa)} | {res} |")
    out.append(dict(id=r[0], question=r[1], auc=r[2], diff=r[3], p_raw=pr, p_holm=pa, significant=bool(pa < 0.05)))
sig = {o["id"]: o["significant"] for o in out}
if not sig["K8"]:
    verdict = "DIED"
elif not sig["K9"] or not sig["K10"]:
    verdict = "WEAKER"
elif sig["K10"] and (sig["K11"] or sig["K12"]):
    verdict = "STRONGER"
else:
    verdict = "UNCHANGED"
open(f"{R}/kills_tests_table.md", "w").write("\n".join(table) + f"\n\nPre-registered verdict rule: **{verdict}**\n")
json.dump({"tests": out, "verdict": verdict}, open(f"{R}/kills_tests.json", "w"), indent=1, default=float)
print("\n".join(table), "\nverdict", verdict)

# ---- Fig 6: timing
cur = k1["timing_curve_auc_vs_humid_dry"]
taus = sorted(int(t) for t in cur)
fig, ax = plt.subplots(figsize=(7.2, 3.4))
bp = max(["PERM0", "PERM1", "PERM2"], key=lambda m: cur["0"][m])
for key, col, lab in [("UBM-small", BLUE, "UBM pretrained on human brains"), (bp, ORANGE, "Scrambled weights"), ("HAND", AQUA, "Handcrafted features")]:
    ax.plot(taus, [cur[str(t)][key] for t in taus], color=col, lw=2, marker="o", ms=4, label=lab, zorder=3)
ax.axvspan(0, max(taus) + 5, color="#eeeeee", zorder=0)
ax.text(2, 0.42, "gauge has recorded rain\n(window end after first tip)", fontsize=7, color=INK2, va="bottom")
ax.axhline(0.5, color=GREY, ls="--", lw=1)
ax.set_xlabel("window end, minutes relative to the start of the 10-min bin with the first gauge tip")
ax.set_ylabel("AUC vs humid dry windows")
ax.set_ylim(0.4, 1.0)
ax.set_xlim(min(taus) - 5, max(taus) + 5)
ax.set_title("Rain-probe AUC around rain onsets (ivy; 99 onset-plant pairs; held-out plant and month)", loc="left", fontsize=9.5)
ax.legend(frameon=False, fontsize=7, loc="upper left")
fig.tight_layout()
fig.savefig(f"{FIG}/fig6_timing.png", dpi=200)

# ---- Fig 7: what's left of the brain-model advantage
k5 = k1["K5_ubm_vs_perm_plus_pops"]
bars = [("All ivy rain/dry\n(month + plant held out)", k1["reference_T2_lopmo"]["UBM-small"],
         max(k1["reference_T2_lopmo"][m] for m in ["PERM0", "PERM1", "PERM2"]), k1["reference_T2_lopmo"]["HAND"], k5["auc_perm_plus_pop"]),
        ("After dropping\ngap / scale-jump days", mt["UBM-small"], mt[mt["best_perm"]], mt["HAND"], None),
        ("Vineyard, ivy probe\nunchanged", s2["auc"]["UBM-small"], s2["auc"][s2["K11_ubm_vs_best_perm"]["best_perm"]], s2["auc"]["HAND"], None),
        ("Human-EEG pop probe,\nzero-shot on ivy", k7["zero_shot_ivy_rain_auc"]["UBM-small"],
         k7["zero_shot_ivy_rain_auc"][k7["K7_ubm_vs_best_perm"]["best_perm"]], k7["zero_shot_ivy_rain_auc"]["HAND"], None)]
fig, ax = plt.subplots(figsize=(9, 3.6))
x = np.arange(len(bars))
w = 0.2
for k, (col, lab) in enumerate([(BLUE, "UBM pretrained on human brains"), (ORANGE, "Scrambled weights (best of 3)"),
                                (AQUA, "Handcrafted features"), ("#8a5cf5", "Scrambled weights + pop counts")]):
    for xi, b in zip(x, bars):
        v = b[1 + k]
        if v is None:
            continue
        ax.bar(xi + (k - 1.5) * w, v, w - 0.03, color=col, label=lab if xi == 0 else None, zorder=2)
        ax.text(xi + (k - 1.5) * w, v + 0.008, f"{v:.2f}", ha="center", va="bottom", fontsize=6.5, color=INK2)
ax.axhline(0.5, color=GREY, ls="--", lw=1)
ax.set_xticks(x, [b[0] for b in bars], fontsize=7.5)
ax.set_ylim(0.4, 1.02)
ax.set_ylabel("AUC, rain vs dry")
ax.set_title("Rain detection under the new checks", loc="left", fontsize=9.5)
ax.legend(frameon=False, fontsize=7, ncol=2, loc="upper right")
fig.tight_layout()
fig.savefig(f"{FIG}/fig7_kill_checks.png", dpi=200)

# ---- Fig 8: vineyard diagnostic (exploratory)
dg = json.load(open(f"{R}/site2_diagnostic_exploratory.json"))
groups = [("Rain vs dry\n(trained in vineyard)", s2["within_site_leave_one_pair_out_auc"]),
          ("Clock day vs night\n(exploratory)", dg["clock_day_vs_night"]),
          ("Warm vs cool hours\n(exploratory)", dg["station_temp_top_vs_bottom_tercile"])]
fig, ax = plt.subplots(figsize=(7.2, 3.2))
x = np.arange(len(groups))
w = 0.26
for k, (col, lab) in enumerate([(BLUE, "UBM pretrained"), (ORANGE, "Scrambled (best of 3)"), (AQUA, "Handcrafted")]):
    for xi, (_, g) in zip(x, groups):
        v = g["UBM-small"] if k == 0 else (max(g[m] for m in ["PERM0", "PERM1", "PERM2"]) if k == 1 else g["HAND"])
        ax.bar(xi + (k - 1) * w, v, w - 0.03, color=col, label=lab if xi == 0 else None, zorder=2)
        ax.text(xi + (k - 1) * w, v + 0.008, f"{v:.2f}", ha="center", va="bottom", fontsize=6.5, color=INK2)
ax.axhline(0.5, color=GREY, ls="--", lw=1)
ax.set_xticks(x, [g[0] for g in groups], fontsize=7.5)
ax.set_ylim(0.4, 1.0)
ax.set_ylabel("AUC, leave one channel pair out")
ax.set_title("Vineyard: signals track time of day and temperature, not rain", loc="left", fontsize=9.5)
ax.legend(frameon=False, fontsize=7, ncol=3, loc="upper left")
fig.tight_layout()
fig.savefig(f"{FIG}/fig8_vineyard.png", dpi=200)
print("figs done")
