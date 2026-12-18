"""Static figures for the write-up (matplotlib). Palette: reference categorical slots 1-2 (blue #257de0, orange #f47230)."""
import json, os, numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."); FIG = os.path.join(ROOT, "figures"); os.makedirs(FIG, exist_ok=True)
BLUE, ORANGE, INK, INK2, GRID = "#257de0", "#f47230", "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({"font.size": 9, "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2,
                     "axes.spines.top": False, "axes.spines.right": False, "font.family": "DejaVu Sans"})

def forest(rows, title, xlabel, path, caveat, xlim=None, ticks=(0.8, 0.9, 1, 1.1, 1.2, 1.3)):
    """rows: list of (label, period, est, lo, hi). period in {discovery, replication}."""
    labels = list(dict.fromkeys(r[0] for r in rows))
    fig, ax = plt.subplots(figsize=(7.2, 0.45 * len(labels) + 1.9), dpi=200)
    for i, lab in enumerate(labels):
        for r in rows:
            if r[0] != lab: continue
            off, col = (-0.14, BLUE) if r[1] == "discovery" else (0.14, ORANGE)
            y = len(labels) - 1 - i + off
            ax.plot([r[3], r[4]], [y, y], color=col, lw=2, solid_capstyle="round")
            ax.plot(r[2], y, "o", ms=6, color=col, mec="white", mew=1.2)
    ax.axvline(1, color=INK2, lw=1, ls=(0, (3, 3)))
    ax.set_yticks(range(len(labels))); ax.set_yticklabels(labels[::-1], color=INK)
    ax.set_xscale("log"); ax.set_xlabel(xlabel)
    if xlim: ax.set_xlim(*xlim)
    ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
    ax.xaxis.set_major_locator(matplotlib.ticker.FixedLocator(ticks))
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:g}"))
    ax.grid(axis="x", color=GRID, lw=0.8); ax.set_axisbelow(True)
    ax.plot([], [], "o-", color=BLUE, label="Discovery period"); ax.plot([], [], "o-", color=ORANGE, label="Replication period")
    ax.legend(frameon=False, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2, fontsize=8)
    fig.suptitle(title, x=0.01, ha="left", color=INK, fontsize=10.5, fontweight="bold")
    fig.text(0.01, 0.005, caveat, fontsize=7, color=INK2, ha="left", va="bottom", wrap=True)
    fig.tight_layout(rect=(0, 0.07, 1, 0.97)); fig.savefig(path); plt.close(fig)

# --- Study B ---
B = json.load(open(os.path.join(ROOT, "results/B/results_B.json")))
rows = []
for per in ["discovery", "replication"]:
    b1 = B[per]["B1"]; naive = b1["mean_storm"] / b1["mean_quiet"]
    rows.append(("Raw ratio, no seasonal control (night, migration)", per, naive, naive, naive))
    for k, lab in [("B1", "B1 Night, migration season (primary)"), ("B2", "B2 All strikes, all year"), ("B3", "B3 Per +1 Kp (dose)"),
                   ("explor_north", "Exploratory: northern states"), ("explor_south", "Exploratory: southern states")]:
        v = B[per][k]; rows.append((lab, per, v["rr"], v["lo"], v["hi"]))
forest(rows, "Aircraft bird strikes: geomagnetic-storm days vs quiet days, US 1990–2025", "Rate ratio (log scale; 1 = no difference)",
       os.path.join(FIG, "fig_B_forest.png"),
       "Adjusted models: negative binomial, year×month, week-of-year, weekday and holiday effects. Discovery 1990–2007 (n≈12k primary-outcome strikes); "
       "replication 2008–2025 (n≈35k). Top row is the raw ratio with no seasonal control.", xlim=(0.75, 1.35))

# --- Study C exploratory event plot ---
e = pd.read_csv(os.path.join(ROOT, "results/C/exploratory_top10_outage_events.csv"))
fig, ax = plt.subplots(figsize=(7.2, 4.0), dpi=200)
y = np.arange(len(e))[::-1]
for yi, (o, x) in zip(y, zip(e.outage_mention_0to3d, e.expected)):
    ax.plot([x, o], [yi, yi], color=GRID, lw=2)
ax.plot(e.expected, y, "o", color=BLUE, ms=6, mec="white", mew=1.2, label="Expected (pre-event baseline)")
ax.plot(e.outage_mention_0to3d, y, "o", color=ORANGE, ms=6, mec="white", mew=1.2, label="Observed, days 0–3")
ax.set_yticks(y); ax.set_yticklabels([f"{d}  ({c/1e6:.1f}M out)" for d, c in zip(e.date, e.avg_customers_out)], color=INK)
ax.set_xlabel("FDA device reports mentioning a power outage/failure")
ax.grid(axis="x", color=GRID, lw=0.8); ax.set_axisbelow(True); ax.legend(frameon=False, fontsize=8, loc="lower right")
fig.suptitle("FDA device reports around the 10 largest US outage days, 2015–2024", x=0.01, ha="left", fontsize=10.5, fontweight="bold", color=INK)
fig.text(0.01, 0.005, "Exploratory, not pre-registered. MAUDE counts by event date (openFDA); outage size = EAGLE-I mean customers out that UTC day.",
         fontsize=7, color=INK2)
fig.tight_layout(rect=(0, 0.04, 1, 0.97)); fig.savefig(os.path.join(FIG, "fig_C_events.png")); plt.close(fig)

# --- Study A (if available) ---
pa = os.path.join(ROOT, "results/A/results_A.json")
if os.path.exists(pa):
    A = json.load(open(pa))
    if "replication" in A:
        rows = []
        for per in ["discovery", "replication"]:
            for k, lab in [("A1", "A1 Signalized-intersection crash (primary)"), ("A2", "A2 Pedestrian killed, in darkness (primary)"),
                           ("M1", "Check: signal coded 'not functioning'"), ("M2", "Check: dark coded 'not lighted' (urban)")]:
                v = A[per]["primary"][k]; rows.append((lab, per, v["OR"], v["lo"], v["hi"]))
        forest(rows, "Fatal-crash mix when ≥10% of a county's customers have no power", "Odds ratio (log scale; 1 = no difference)",
               os.path.join(FIG, "fig_A_forest.png"),
               "Crash-level logistic models with state, year, month, hour, weekday, weather, road surface, rural/urban (and light) controls; "
               "county-clustered SEs. Discovery 2015–2018, replication 2019–2023 (FARS × EAGLE-I).", ticks=(0.5, 1, 2, 5, 10, 30, 100))
print("figures written")

# --- Study E ---
if os.path.exists(os.path.join(ROOT, "results/E/replication.json")):
    rows = []
    for per in ["discovery", "replication"]:
        E = json.load(open(os.path.join(ROOT, f"results/E/{per}.json")))
        rows.append(("Raw ratio, no fixed effects", per, E["raw_rate_ratio"], E["raw_rate_ratio"], E["raw_rate_ratio"]))
        for k, lab in [("E1", "E1 Any smoke over airport (primary)"), ("E2_heavy", "E2 Medium or heavy smoke"), ("E3_damage", "E3 Damaging strikes only"),
                       ("E4_placebo_f14", "E4 Placebo: smoke 14 days later"), ("S1_west", "West of 100°W"), ("S1_east", "East of 100°W"),
                       ("S2_migration_months", "Migration months only")]:
            v = E[k]; rows.append((lab, per, v["rr"], v["lo"], v["hi"]))
    forest(rows, "Bird strikes at 100 US airports: satellite-mapped smoke days vs clear days", "Rate ratio (log scale; 1 = no difference)",
           os.path.join(FIG, "fig_E_forest.png"),
           "Poisson with airport × year-month and weekday fixed effects (conditional likelihood). Discovery 2006–2014 (≈54k strikes); "
           "replication 2015–2024 (≈84k). Top row has no seasonal control.", xlim=(0.75, 1.9), ticks=(0.8, 0.9, 1, 1.2, 1.4, 1.7))

# --- Study D ---
if os.path.exists(os.path.join(ROOT, "results/D/replication.json")):
    rows = []
    for per in ["discovery", "replication"]:
        Dd = json.load(open(os.path.join(ROOT, f"results/D/{per}.json")))
        for k, lab in [("D1", "D1 All reports (primary)"), ("D4_serious", "D4 Serious reports"), ("D3_placebo_future", "D3 Placebo: attention 3–4 weeks later"),
                       ("S1_drop_two_largest", "Without two largest supplements"), ("S2_single_lag", "One-week lag only"), ("S3_drop_quiet_quarters", "Without quiet quarters")]:
            v = Dd[k]; rows.append((lab, per, v["rr"], v["lo"], v["hi"]))
        v = Dd["D2_old_onset"]
        if "or_" in v: rows.append(("D2 Odds report is about an old event", per, v["or_"], v["lo"], v["hi"]))
    lo_ = min(r[3] for r in rows); hi_ = max(r[4] for r in rows)
    forest(rows, "Supplement adverse-event reports after a 2.7-fold rise in Wikipedia attention", "Rate ratio per 2.7-fold rise in weekly pageviews (log scale)",
           os.path.join(FIG, "fig_D_forest.png"),
           "Negative binomial, supplement × year and calendar-week fixed effects; attention = mean log pageviews 1–2 weeks earlier. "
           "Discovery Jul 2015–2019; replication 2020–2024.", xlim=(min(0.5, lo_ * 0.95), max(2, hi_ * 1.05)), ticks=(0.5, 0.7, 1, 1.4, 2, 3))
