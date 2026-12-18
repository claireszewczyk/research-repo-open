"""R3-61 analysis: human probes, S1 gate, worm scores, P1-P3, twins, kill tests, verdict, figures.
Usage: python analyze.py   (reads DATA_DIR/feat/{human,worm}; writes results/, figures/)"""
import os, glob, json, sys, urllib.request
import numpy as np, pandas as pd
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.metrics import roc_auc_score, balanced_accuracy_score
from scipy.signal import welch

R = "DATA_DIR/r3-61"; RES = f"{R}/results"; FIG = f"{R}/figures"
HF = "DATA_DIR/feat/human"; WE = "DATA_DIR/feat/worm/emb"; WP = "DATA_DIR/feat/worm/prep"
DRY = os.environ.get("DRYRUN")
if DRY:  # code test only: labels shuffled, outputs to scratch, never reported
    RES = FIG = DRY; os.makedirs(DRY, exist_ok=True)
    _inv = pd.read_csv(f"{R}/results/worm_inventory.csv")
    _inv["label"] = np.random.default_rng(999).permutation(_inv.label.values)
    _inv.to_csv(f"{DRY}/worm_inventory.csv", index=False)
    NPERM_OVERRIDE = 200
os.makedirs(RES, exist_ok=True); os.makedirs(FIG, exist_ok=True)
STAGES = ["W", "N1", "N2", "N3", "REM"]
MONT = ["AVAL", "AVAR", "AIBL", "AIBR", "VB2", "RMED"]
NPERM, NBOOT = (200, 200) if os.environ.get("DRYRUN") else (5000, 2000)
summary = {}

# ---------------- human probes ----------------
pt = "DATA_DIR/data/boas/participants.tsv"
if not os.path.exists(pt):
    urllib.request.urlretrieve("https://s3.amazonaws.com/openneuro.org/ds005555/participants.tsv", pt)
parts = pd.read_csv(pt, sep="\t")
parts["sub"] = parts.participant_id.str.replace("sub-", "").astype(int)
pidcol = "pid" if "pid" in parts.columns else [c for c in parts.columns if "pid" in c.lower()][0]
H = {k: [] for k in ["real", "perm", "hand", "stage", "sub"]}
for f in sorted(glob.glob(f"{HF}/sub-*.npz"), key=lambda p: int(p.split("sub-")[1].split(".")[0])):
    s = int(f.split("sub-")[1].split(".")[0]); d = np.load(f)
    for k in ["real", "perm", "hand", "stage"]: H[k].append(d[k])
    H["sub"].append(np.full(len(d["stage"]), s))
H = {k: np.concatenate(v) for k, v in H.items()}
subs = np.unique(H["sub"])
pid_of = dict(zip(parts["sub"], parts[pidcol]))
pids = np.array(sorted({pid_of[s] for s in subs}, key=str))
rng = np.random.default_rng(0); permp = rng.permutation(len(pids))
test_p = set(pids[permp[: int(round(0.2 * len(pids)))]])
is_test = np.array([pid_of[s] in test_p for s in H["sub"]])
summary["human"] = dict(n_recordings=int(len(subs)), n_participants=int(len(pids)), n_test_participants=len(test_p),
                        n_windows_train=int((~is_test).sum()), n_windows_test=int(is_test.sum()),
                        stage_counts={STAGES[i]: int((H["stage"] == i).sum()) for i in range(5)})
pd.DataFrame(dict(sub=subs, pid=[pid_of[s] for s in subs], split=["test" if pid_of[s] in test_p else "train" for s in subs])
             ).to_csv(f"{RES}/human_subjects.csv", index=False)

def fit(X, y):
    m = make_pipeline(StandardScaler(), LogisticRegression(C=1.0, class_weight="balanced", max_iter=3000))
    return m.fit(X, y)

probes, s1 = {}, []
for k in ["real", "perm", "hand"]:
    X = H[k]; y = H["stage"]
    probes[k] = fit(X[~is_test], y[~is_test])
    P = probes[k].predict_proba(X[is_test]); yt = y[is_test]
    sc = P[:, 2] + P[:, 3]
    m1 = np.isin(yt, [0, 2, 3]); a1 = roc_auc_score(np.isin(yt[m1], [2, 3]), sc[m1])
    m2 = np.isin(yt, [0, 1, 2, 3]); a2 = roc_auc_score(np.isin(yt[m2], [1, 2, 3]), (P[:, 1] + sc)[m2])
    ba = balanced_accuracy_score(yt, P.argmax(1))
    s1.append(dict(features={"real": "UBM", "perm": "PERM", "hand": "HAND"}[k], auc_wake_vs_N2N3=a1,
                   auc_wake_vs_N1N2N3=a2, balanced_acc_5class=ba))
s1 = pd.DataFrame(s1); s1.to_csv(f"{RES}/s1_human_gate.csv", index=False); print(s1)
S1_PASS = bool(s1.loc[s1.features == "UBM", "auc_wake_vs_N2N3"].iloc[0] >= 0.85)
summary["S1"] = dict(pass_=S1_PASS, table=s1.to_dict("records"))

# ---------------- worm scores ----------------
inv = pd.read_csv(f"{RES}/worm_inventory.csv")
rows = []
for _, w in inv.iterrows():
    f = f"{WE}/{w.wid}.npz"
    if not os.path.exists(f): continue
    d = np.load(f)
    for key in d.files:
        tag, kind = key.split("|")
        P = probes[kind if kind in probes else "real"].predict_proba(d[key])
        nrem = P[:, 2] + P[:, 3]
        for i, v in enumerate(nrem):
            rows.append(dict(wid=w.wid, tag=tag, kind=kind, win=i, nrem=v, pW=P[i, 0], pN1=P[i, 1], pN2=P[i, 2],
                             pN3=P[i, 3], pREM=P[i, 4]))
win = pd.DataFrame(rows)
win.to_csv(f"{RES}/worm_window_probs.csv.gz", index=False)
ws = win.groupby(["wid", "tag", "kind"]).agg(score=("nrem", "mean"), n_windows=("win", "size")).reset_index()
ws = ws.merge(inv[["wid", "source", "file", "genotype", "label", "included", "has_RIS"]], on="wid")
ws.to_csv(f"{RES}/worm_scores.csv", index=False)

def auc(df):
    if df.label.nunique() < 2: return np.nan
    return roc_auc_score(df.label, df.score)

def perm_p(df, n=NPERM, seed=1):
    obs = auc(df); r = np.random.default_rng(seed); cnt = 0
    lab = df.label.values; g = df.genotype.values; sc = df.score.values
    for _ in range(n):
        l2 = lab.copy()
        for gg in np.unique(g):
            m = g == gg; l2[m] = r.permutation(l2[m])
        cnt += roc_auc_score(l2, sc) >= obs
    return (1 + cnt) / (n + 1)

def boot(dfs, fn, n=NBOOT, seed=2):
    """Stratified (genotype x label) worm bootstrap of fn over aligned frames (same worms, same order)."""
    r = np.random.default_rng(seed); base = dfs[0]
    strata = [np.where((base.genotype == g) & (base.label == l))[0] for g in base.genotype.unique() for l in [0, 1]]
    strata = [s for s in strata if len(s)]
    out = []
    for _ in range(n):
        idx = np.concatenate([r.choice(s, len(s), replace=True) for s in strata])
        out.append(fn(*[d.iloc[idx] for d in dfs]))
    out = np.array(out); return np.nanpercentile(out, [2.5, 97.5])

def get(tag, kind="real", source="Nichols2017", main=True, wids=None):
    d = ws[(ws.tag == tag) & (ws.kind == kind) & (ws.source == source)]
    if main: d = d[d.included]
    if wids is not None: d = d.set_index("wid").loc[wids].reset_index()
    return d.sort_values("wid").reset_index(drop=True)

res = []
def rec(name, d, p=True, ci=True, **extra):
    a = auc(d)
    row = dict(analysis=name, n=len(d), n_pos=int(d.label.sum()), auc=a,
               p_perm=perm_p(d) if p and len(d) else np.nan, **extra)
    if ci and len(d):
        lo, hi = boot([d], auc); row.update(ci_lo=lo, ci_hi=hi)
    res.append(row); return row

# P1 primary
u20 = get("main_s20", "real"); wids = list(u20.wid)
p20 = get("main_s20", "perm", wids=wids); h20 = get("main_s20", "hand", wids=wids)
P1u = rec("P1 UBM 20x Nichols pooled", u20); P1p = rec("PERM 20x Nichols pooled", p20); P1h = rec("HAND 20x Nichols pooled", h20)
dP = boot([u20, p20], lambda a, b: auc(a) - auc(b)); dH = boot([u20, h20], lambda a, b: auc(a) - auc(b))
margins = pd.DataFrame([dict(comparison="UBM - PERM", diff=P1u["auc"] - P1p["auc"], ci_lo=dP[0], ci_hi=dP[1]),
                        dict(comparison="UBM - HAND", diff=P1u["auc"] - P1h["auc"], ci_lo=dH[0], ci_hi=dH[1])])
margins.to_csv(f"{RES}/p1_margins.csv", index=False)
p1_ok = (P1u["auc"] > 0.5 and P1u["p_perm"] < 0.01 and all((margins["diff"] >= 0.05) & (margins.ci_lo > 0)))
# P2
p2 = {}
for g in ["N2", "npr1"]:
    for kind, nm in [("real", "UBM"), ("perm", "PERM"), ("hand", "HAND")]:
        d = get("main_s20", kind, wids=wids); d = d[d.genotype == g]
        r_ = rec(f"P2 {nm} 20x within {g}", d)
        if kind == "real": p2[g] = r_["auc"]
P2_ok = all(v > 0.5 for v in p2.values())
K5 = (p2["N2"] - 0.5) * (p2["npr1"] - 0.5) < 0
# P3 Skora
for kind, nm in [("real", "UBM"), ("perm", "PERM"), ("hand", "HAND")]:
    rec(f"P3 {nm} 20x Skora starved vs fasted", get("main_s20", kind, source="Skora2018"))
for s in [5, 10, 40]:
    rec(f"P3 UBM {s}x Skora", get(f"main_s{s}", "real", source="Skora2018"), ci=False)
p3u = [r for r in res if r["analysis"].startswith("P3 UBM 20x")][0]
# Sweep
sweep = []
for s in [5, 10, 20, 40]:
    for kind, nm in [("real", "UBM"), ("perm", "PERM"), ("hand", "HAND")]:
        d = get(f"main_s{s}", kind)
        r_ = rec(f"sweep {nm} {s}x Nichols pooled", d); sweep.append(dict(speed=s, features=nm, **{k: r_[k] for k in ["auc", "p_perm", "ci_lo", "ci_hi", "n"]}))
sweep = pd.DataFrame(sweep); sweep.to_csv(f"{RES}/speed_sweep.csv", index=False)
# Direct summary scores (unsupervised, native time)
srows = []
for wd in wids:
    z = np.load(f"{WP}/{wd}.npz"); names = list(z["names"]); dt = float(z["dt"])
    X = np.array([z["data"][names.index(n)] for n in MONT if n in names])
    f_, pxx = welch(X, fs=1 / dt, nperseg=min(X.shape[1], int(200 / dt)), axis=-1)
    m = (f_ >= 0.01) & (f_ <= 0.1)
    C = np.corrcoef(X); iu = np.triu_indices(len(X), 1)
    srows.append(dict(wid=wd, mean_activity=X.mean(), variance=X.var(1).mean(), slow_power=pxx[:, m].mean(),
                      mean_pairwise_corr=C[iu].mean()))
summ = pd.DataFrame(srows).merge(u20[["wid", "label", "genotype"]], on="wid").sort_values("wid").reset_index(drop=True)
summ.to_csv(f"{RES}/worm_summary_features.csv", index=False)
sum_tab = []
for c in ["mean_activity", "variance", "slow_power", "mean_pairwise_corr"]:
    d = summ.assign(score=summ[c]); a = auc(d)
    sign = 1 if a >= 0.5 else -1
    d2 = summ.assign(score=sign * summ[c])
    lo, hi = boot([d2], auc)
    sum_tab.append(dict(score=c, auc_raw=a, auc_max=max(a, 1 - a), direction="higher in lethargus" if sign > 0 else "lower in lethargus",
                        p_perm_two_sided=min(1, 2 * min(perm_p(d), perm_p(d.assign(score=-d.score)))), ci_lo=lo, ci_hi=hi))
sum_tab = pd.DataFrame(sum_tab); sum_tab.to_csv(f"{RES}/twin1_summary_scores.csv", index=False)
# Phase randomisation
ph = []
for kind_tag in ["phind", "phjoint"]:
    for sd in range(100, 110):
        for kind, nm in [("real", "UBM"), ("hand", "HAND")]:
            d = get(f"{kind_tag}{sd}_s20", kind, wids=wids)
            ph.append(dict(type="independent" if kind_tag == "phind" else "joint", seed=sd, features=nm, auc=auc(d)))
ph = pd.DataFrame(ph); ph.to_csv(f"{RES}/twin2_phase_randomisation.csv", index=False)
phs = ph.groupby(["type", "features"]).auc.agg(["mean", "std", "min", "max"]).reset_index()
phs.to_csv(f"{RES}/twin2_phase_summary.csv", index=False)
ind_mean = phs[(phs.type == "independent") & (phs.features == "UBM")]["mean"].iloc[0]
K2 = ind_mean > P1u["auc"] - 0.05
# RIS positive control (Nichols worms with RIS, regardless of main-montage inclusion)
ris = []
for s in [5, 10, 20, 40]:
    for kind, nm in [("real", "UBM"), ("perm", "PERM"), ("hand", "HAND")]:
        d = get(f"ris_s{s}", kind, main=False)
        r_ = rec(f"RIS-only {nm} {s}x Nichols", d, ci=(s == 20))
        ris.append(dict(speed=s, features=nm, auc=r_["auc"], p_perm=r_["p_perm"], n=r_["n"], ci_lo=r_.get("ci_lo"), ci_hi=r_.get("ci_hi")))
ris = pd.DataFrame(ris); ris.to_csv(f"{RES}/twin3_ris_positive_control.csv", index=False)
ris20 = ris[(ris.speed == 20) & (ris.features == "UBM")].auc.iloc[0]
K6 = ris20 < 0.70
# Electrode permutations
ep = pd.DataFrame([dict(perm=i, auc=auc(get(f"eperm{i:02d}_s20", "real", wids=wids))) for i in range(20)])
ep["delta"] = ep.auc - P1u["auc"]; ep.to_csv(f"{RES}/twin4_electrode_permutations.csv", index=False)
spread = float(ep.delta.abs().max())
# Crop to min windows
k = int(win[(win.tag == "main_s20") & (win.kind == "real") & win.wid.isin(wids)].groupby("wid").size().min())
cw = win[(win.tag == "main_s20") & (win.kind == "real") & win.wid.isin(wids) & (win.win < k)]
crop = cw.groupby("wid").nrem.mean().rename("score").reset_index().merge(u20[["wid", "label", "genotype"]], on="wid").sort_values("wid")
cr = rec(f"twin5 crop to first {k} windows UBM 20x", crop.reset_index(drop=True))
# HAND window-count check: n windows by group
nw = u20.groupby("label").n_windows.describe(); nw.to_csv(f"{RES}/twin5_window_counts.csv")

res = pd.DataFrame(res); res.to_csv(f"{RES}/all_aucs.csv", index=False)

# ---------------- kill tests & verdict ----------------
K1_hand = P1h["auc"] >= P1u["auc"]
K1_sum = bool((sum_tab.auc_max >= P1u["auc"]).any())
K1 = K1_hand or K1_sum
prim_pass_any = {s: bool(sweep[(sweep.speed == s) & (sweep.features == "UBM")].pipe(lambda d: (d.auc.iloc[0] > 0.5) and (d.p_perm.iloc[0] < 0.01))) for s in [5, 10, 20, 40]}
K3 = (not prim_pass_any[20]) and any(prim_pass_any[s] for s in [5, 10, 40])
K4 = spread > 0.10
tw4_cap = 0.05 < spread <= 0.10
tw5_cap = cr["auc"] < P1u["auc"] - 0.05
K7 = not S1_PASS
kills = pd.DataFrame([
    dict(test="K7 S1 human gate fails", fired=K7, value=float(s1.loc[s1.features == 'UBM', 'auc_wake_vs_N2N3'].iloc[0]), threshold="AUC < 0.85"),
    dict(test="K6 RIS-only positive control fails", fired=K6, value=ris20, threshold="AUC < 0.70"),
    dict(test="K1a HAND >= UBM", fired=K1_hand, value=P1h["auc"], threshold=f"UBM AUC {P1u['auc']:.3f}"),
    dict(test="K1b summary score >= UBM", fired=K1_sum, value=float(sum_tab.auc_max.max()), threshold=f"UBM AUC {P1u['auc']:.3f}"),
    dict(test="K2 independent phase-rand within 0.05", fired=K2, value=ind_mean, threshold=f"> {P1u['auc'] - 0.05:.3f}"),
    dict(test="K3 effect only at non-primary speed", fired=K3, value=json.dumps(prim_pass_any), threshold="20x fails, other passes"),
    dict(test="K4 electrode-mapping spread > 0.10", fired=K4, value=spread, threshold="> 0.10 (0.05-0.10 caps WEAK)"),
    dict(test="K5 genotypes opposite sides of 0.5", fired=K5, value=json.dumps(p2), threshold="opposite signs"),
    dict(test="twin5 crop drop > 0.05", fired=tw5_cap, value=cr["auc"], threshold=f"< {P1u['auc'] - 0.05:.3f}"),
])
kills.to_csv(f"{RES}/kill_tests.csv", index=False)
p1_sig = P1u["auc"] > 0.5 and P1u["p_perm"] < 0.01
if K7 or K6:
    verdict = "NULL (not testable: pipeline stop)"
elif K4:
    verdict = "KILLED"
elif (not p1_sig) or K5:
    verdict = "NULL"
elif p1_ok and P2_ok and not (K1 or K2 or K3 or tw4_cap or tw5_cap):
    verdict = "STRONG"
else:
    verdict = "WEAK"
summary.update(P1=dict(ubm=P1u, perm=P1p, hand=P1h, margins=margins.to_dict("records"), met=bool(p1_ok)),
               P2=dict(aucs=p2, met=bool(P2_ok)), P3=p3u, electrode_spread=spread, crop=cr, phase=phs.to_dict("records"),
               ris20=ris20, kills=kills.to_dict("records"), verdict=verdict)
with open(f"{RES}/summary.json", "w") as fh: json.dump(summary, fh, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o))
print(kills.to_string(index=False)); print("VERDICT:", verdict)

# ---------------- figures ----------------
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
BLUE, ORANGE, GRAY, INK, INK2 = "#257de0", "#f47230", "#9c9c9c", "#191919", "#666666"
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": INK2,
                     "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2, "figure.dpi": 150})
def strip(ax, d, title):
    groups = [("N2", 0), ("N2", 1), ("npr1", 0), ("npr1", 1)] if "genotype" in d and d.genotype.isin(["N2"]).any() else [("WT", 0), ("WT", 1)]
    for i, (g, l) in enumerate(groups):
        v = d[(d.genotype == g) & (d.label == l)].score.values
        x = i + np.random.default_rng(i).uniform(-0.12, 0.12, len(v))
        ax.scatter(x, v, s=36, color=ORANGE if l else BLUE, edgecolor="white", linewidth=1, zorder=3)
        ax.hlines(np.median(v) if len(v) else np.nan, i - 0.25, i + 0.25, color=INK, lw=2)
    lab = {("N2", 0): "N2\npre-leth.", ("N2", 1): "N2\nlethargus", ("npr1", 0): "npr-1\npre-leth.", ("npr1", 1): "npr-1\nlethargus",
           ("WT", 0): "fasted", ("WT", 1): "starved"}
    ax.set_xticks(range(len(groups))); ax.set_xticklabels([lab[g] for g in groups])
    ax.set_ylabel("worm score: mean P(N2)+P(N3)"); ax.set_title(title, loc="left", fontsize=10, color=INK)
fig, axs = plt.subplots(1, 3, figsize=(13, 4.2), gridspec_kw=dict(width_ratios=[2, 2, 1.2]))
strip(axs[0], u20, f"UBM probe, Nichols 20x (AUC {P1u['auc']:.2f}, p={P1u['p_perm']:.3f})")
strip(axs[1], h20, f"HAND probe, Nichols 20x (AUC {P1h['auc']:.2f})")
strip(axs[2], get("main_s20", "real", source="Skora2018"), f"UBM, Skora 20x (AUC {p3u['auc']:.2f})")
fig.text(0.01, 0.01, "Dots = worms; bar = median. Skora: same lab (Zimmer), different paper and paradigm.", color=INK2, fontsize=8)
fig.tight_layout(rect=(0, 0.03, 1, 1)); fig.savefig(f"{FIG}/per_worm_scores.png"); plt.close(fig)
fig, ax = plt.subplots(figsize=(6.5, 4))
for nm, c in [("UBM", BLUE), ("PERM", GRAY), ("HAND", ORANGE)]:
    d = sweep[sweep.features == nm]
    ax.errorbar(d.speed, d.auc, yerr=[d.auc - d.ci_lo, d.ci_hi - d.auc], color=c, lw=2, marker="o", ms=7, capsize=3, label=nm)
    ax.annotate(nm, (d.speed.iloc[-1], d.auc.iloc[-1]), xytext=(6, 0), textcoords="offset points", color=INK2, va="center")
ax.axhline(0.5, color=GRAY, lw=1, ls="--"); ax.set_xscale("log", base=2); ax.set_xticks([5, 10, 20, 40]); ax.set_xticklabels(["5x", "10x", "20x\n(primary)", "40x"])
ax.set_ylabel("AUC lethargus vs pre-lethargus"); ax.set_title("Speed-up sweep, Nichols pooled (95% bootstrap CI)", loc="left", fontsize=10)
ax.legend(frameon=False, loc="lower left"); fig.tight_layout(); fig.savefig(f"{FIG}/speed_sweep.png"); plt.close(fig)
fig, ax = plt.subplots(figsize=(6.5, 4))
cats = [("intact", P1u["auc"], 0, BLUE)]
for t in ["joint", "independent"]:
    d = ph[(ph.type == t) & (ph.features == "UBM")]
    cats.append((f"{t}\nphase-rand.", d.auc.mean(), d.auc.std(), BLUE))
for i, (n_, v, sd, c) in enumerate(cats):
    ax.bar(i, v, width=0.6, color=c, edgecolor="white", linewidth=2)
    if sd: ax.errorbar(i, v, yerr=sd, color=INK, capsize=4)
    ax.text(i, v + 0.02 + sd, f"{v:.2f}", ha="center", color=INK)
    if i: ax.scatter(i + np.random.default_rng(i).uniform(-0.15, 0.15, 10), ph[(ph.type == n_.split("\n")[0]) & (ph.features == "UBM")].auc, s=14, color=INK2, zorder=3)
ax.axhline(0.5, color=GRAY, ls="--", lw=1); ax.axhline(P1u["auc"] - 0.05, color=ORANGE, lw=1, ls=":")
ax.text(2.35, P1u["auc"] - 0.05, "K2 line", color=ORANGE, va="bottom", ha="right", fontsize=8)
ax.set_xticks(range(3)); ax.set_xticklabels([c[0] for c in cats]); ax.set_ylim(0, 1.05)
ax.set_ylabel("UBM AUC (20x)"); ax.set_title("Twin 2: does coordination matter? (10 surrogates each, mean ± SD)", loc="left", fontsize=10)
fig.tight_layout(); fig.savefig(f"{FIG}/phase_randomisation.png"); plt.close(fig)
fig, axs = plt.subplots(1, 2, figsize=(11, 4.2), gridspec_kw=dict(width_ratios=[1.4, 1]))
strip(axs[0], get("ris_s20", "real", main=False), f"RIS-only positive control, UBM 20x (AUC {ris20:.2f})")
for nm, c in [("UBM", BLUE), ("PERM", GRAY), ("HAND", ORANGE)]:
    d = ris[ris.features == nm]; axs[1].plot(d.speed, d.auc, color=c, lw=2, marker="o", ms=7, label=nm)
axs[1].axhline(0.7, color=ORANGE, ls=":", lw=1); axs[1].text(40, 0.71, "K6 line", color=ORANGE, ha="right", fontsize=8)
axs[1].axhline(0.5, color=GRAY, ls="--", lw=1); axs[1].set_xscale("log", base=2); axs[1].set_xticks([5, 10, 20, 40]); axs[1].set_xticklabels(["5x", "10x", "20x", "40x"])
axs[1].set_ylabel("AUC"); axs[1].legend(frameon=False); axs[1].set_title("RIS-only AUC by speed-up", loc="left", fontsize=10)
fig.tight_layout(); fig.savefig(f"{FIG}/ris_positive_control.png"); plt.close(fig)
fig, ax = plt.subplots(figsize=(6.5, 3.6))
ax.scatter(ep.perm, ep.auc, color=BLUE, s=30, zorder=3); ax.axhline(P1u["auc"], color=INK, lw=2, label="primary map")
ax.axhspan(P1u["auc"] - 0.05, P1u["auc"] + 0.05, color=GRAY, alpha=0.2, label="±0.05"); ax.axhline(0.5, color=GRAY, ls="--", lw=1)
ax.set_xlabel("random neuron-to-electrode permutation"); ax.set_ylabel("UBM AUC (20x)"); ax.legend(frameon=False)
ax.set_title(f"Twin 4: electrode mapping (max |Δ| = {spread:.3f})", loc="left", fontsize=10); fig.tight_layout()
fig.savefig(f"{FIG}/electrode_permutations.png"); plt.close(fig)
print("done")
