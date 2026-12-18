"""R3-46 analysis: human probe (K5) then pre-registered trance tests. Usage: python analyze.py <featdir> <outdir> [--human-only]"""
import sys, os, glob, json, numpy as np, pandas as pd
from scipy import stats
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.metrics import roc_auc_score, balanced_accuracy_score
from sklearn.model_selection import GroupKFold

FD, OD = sys.argv[1], sys.argv[2]
HUMAN_ONLY = "--human-only" in sys.argv
os.makedirs(os.path.join(OD, "results"), exist_ok=True)
os.makedirs(os.path.join(OD, "figures"), exist_ok=True)
R = lambda n: os.path.join(OD, "results", n)
KINDS = ["ubm", "hand", "perm"]
STAGES = ["W", "N1", "N2", "N3", "REM"]
summary = {}


def probe():
    return make_pipeline(StandardScaler(), LogisticRegression(C=1.0, class_weight="balanced", max_iter=2000))


# ---------------- human ----------------
parts = pd.read_csv("DATA_DIR/data/ds005555/participants.tsv", sep="\t")
pid = dict(zip(parts.participant_id, parts.pid))
H = {k: [] for k in KINDS}; hs, hrec, hemg = [], [], []
for f in sorted(glob.glob(os.path.join(FD, "human", "*.npz"))):
    z = np.load(f)
    if "skip" in z:
        continue
    sub = os.path.basename(f)[:-4]
    for k in KINDS:
        H[k].append(z[k])
    hs.append(z["stage"]); hrec += [sub] * len(z["stage"]); hemg.append(z["emg"])
H = {k: np.concatenate(v) for k, v in H.items()}
hs = np.concatenate(hs); hrec = np.array(hrec); hemg = np.concatenate(hemg)
hpid = np.array([pid[r] for r in hrec])

# code-map physiology check (pre-reg 1)
delta = H["hand"].reshape(len(hs), 6, 11)[:, :, 0].mean(1)
chk = pd.DataFrame({"code": hs, "emg": np.log(hemg + 1e-12), "delta": delta}).groupby("code").agg(["median", "size"])
chk.to_csv(R("human_code_check.csv"))
med = chk.xs("median", axis=1, level=1)
std_map = {0: "W", 1: "N1", 2: "N2", 3: "N3", 4: "REM"}
codes = [c for c in med.index if c in std_map]
emg_rank = med.loc[codes, "emg"].rank()
ok = (med.loc[codes, "emg"].idxmax() == 0 and emg_rank[4] <= 2 and med.loc[codes, "delta"].idxmax() == 3)
summary["code_map_standard_ok"] = bool(ok)
if not ok:
    # Deviation A6: REM-EMG criterion fails narrowly (pooled rank 3 of 5); W and N3 criteria pass.
    # Within-recording EMG ranks show chin EMG doesn't separate REM from N2/N3 here, so the
    # check can't define an alternative map. The standard Bitbrain coding is kept.
    print("CODE MAP CHECK: REM-EMG criterion failed; standard map kept (deviation A6)", med)
    summary["code_map_override_A6"] = True
keep = np.isin(hs, codes)
y = np.array([std_map.get(c, "X") for c in hs])
upids = np.unique(hpid); rng = np.random.default_rng(7); rng.shuffle(upids)
test_p = set(upids[: int(round(0.2 * len(upids)))])
te = np.array([p in test_p for p in hpid]) & keep
tr = ~np.array([p in test_p for p in hpid]) & keep
summary.update(n_human_recordings=int(len(np.unique(hrec))), n_human_pids=int(len(upids)),
               n_train_windows=int(tr.sum()), n_test_windows=int(te.sum()))
P = {}; hrows = []
for k in KINDS:
    m = probe().fit(H[k][tr], y[tr]); P[k] = m
    pr = m.predict_proba(H[k][te]); cls = list(m.classes_)
    yt = y[te]; nrem = np.isin(yt, ["N1", "N2", "N3"]); wake = yt == "W"
    sel = nrem | wake
    auc = roc_auc_score(wake[sel] == False, 1 - pr[sel, cls.index("W")])
    bacc = balanced_accuracy_score(yt, m.predict(H[k][te]))
    n1rem = pr[:, cls.index("N1")] + pr[:, cls.index("REM")]
    auc_n1rem = roc_auc_score(np.isin(yt, ["N1", "REM"]), n1rem)
    hrows.append(dict(kind=k, wake_vs_nrem_auc=auc, balanced_acc_5class=bacc, n1rem_vs_rest_auc=auc_n1rem))
hdf = pd.DataFrame(hrows); hdf.to_csv(R("human_probe_heldout.csv"), index=False); print(hdf)
k5 = float(hdf.set_index("kind").loc["ubm", "wake_vs_nrem_auc"])
summary["K5_auc_ubm"] = k5; summary["K5_pass"] = k5 >= 0.85
if not summary["K5_pass"] or HUMAN_ONLY:
    json.dump(summary, open(R("summary.json"), "w"), indent=1, default=float); sys.exit(0)


def score(k, X):
    cls = list(P[k].classes_); pr = P[k].predict_proba(X)
    return pr[:, cls.index("N1")] + pr[:, cls.index("REM")], pr[:, cls.index("W")], pr[:, cls.index("N1")]


# ---------------- trance / hypnosis windows ----------------
dfs, T = [], {k: [] for k in KINDS}
for f in sorted(glob.glob(os.path.join(FD, "trance", "*.npz"))):
    z = np.load(f)
    if "skip" in z:
        continue
    d = pd.read_csv(f.replace(".npz", ".csv")); dfs.append(d)
    for k in KINDS:
        T[k].append(z[k])
W = pd.concat(dfs, ignore_index=True); T = {k: np.concatenate(v) for k, v in T.items()}
for k in KINDS:
    W[f"s_{k}"] = score(k, T[k])[0]
W["medium"] = W["sub"]
W.to_csv(R("windows_scored.csv"), index=False)

flat_sessions = W.loc[W.flat, ["mode", "sub", "ses"]].drop_duplicates()
flat_sessions.to_csv(R("flat_sessions.csv"), index=False)
W = W[~W.flat].copy()


def gate(df, pct):
    thr = df[df.cond == "rest"].groupby(["mode", "sub"]).gamma.quantile(pct / 100).rename("thr")
    d = df.join(thr, on=["mode", "sub"])
    return d[d.gamma <= d.thr].drop(columns="thr")


def loss_table(df, g, label):
    a = df.groupby(["mode", "cond"]).size(); b = g.groupby(["mode", "cond"]).size()
    t = pd.DataFrame({"before": a, "after": b}).fillna(0); t["lost"] = t.before - t.after
    t["lost_pct"] = 100 * t.lost / t.before; t["gate"] = label
    return t.reset_index()


def medium_d(df, k):
    """per-medium d = mean over sessions of (mean trance-block score - mean rest-block score)"""
    b = df.groupby(["sub", "ses", "block", "cond"])[f"s_{k}"].mean().reset_index()
    s = b.groupby(["sub", "ses", "cond"])[f"s_{k}"].mean().unstack()
    s = s.dropna(subset=["trance", "rest"])
    return (s.trance - s.rest).groupby("sub").mean()


tr0 = W[W["mode"] == "trance"]; hy0 = W[W["mode"] == "hyp"]
G95 = gate(W, 95); G80 = gate(W, 80)
loss = pd.concat([loss_table(W, G95, "p95"), loss_table(W, G80, "p80")]); loss.to_csv(R("gate_window_loss.csv"), index=False)
per_medium_loss = pd.DataFrame({"before": tr0.groupby(["sub", "cond"]).size(),
                                "after_p95": G95[G95["mode"] == "trance"].groupby(["sub", "cond"]).size()}).fillna(0)
per_medium_loss.to_csv(R("gate_window_loss_per_medium.csv"))
TR = G95[G95["mode"] == "trance"]
D = pd.DataFrame({k: medium_d(TR, k) for k in KINDS}); D.to_csv(R("per_medium_d.csv"))
print(D)
n = len(D)
wil = stats.wilcoxon(D.ubm, alternative="greater")
summary.update(n_mediums=n, mean_d=D.mean().to_dict(), median_d=D.median().to_dict(),
               P1_wilcoxon_p=float(wil.pvalue), P1_wilcoxon_pass=bool(wil.pvalue < 0.01 and D.ubm.median() > 0))
for k in ["hand", "perm"]:
    st = stats.wilcoxon(D[k], alternative="greater"); summary[f"{k}_wilcoxon_p"] = float(st.pvalue)
rng = np.random.default_rng(7); idx = rng.integers(0, n, (10000, n))
for k in ["hand", "perm"]:
    diff = (D.ubm.values - D[k].values)[idx].mean(1)
    lo, hi = np.percentile(diff, [2.5, 97.5])
    summary[f"boot_ubm_minus_{k}_CI"] = [float(lo), float(hi)]; summary[f"boot_vs_{k}_pass"] = bool(lo > 0)
summary["K1_hand_ge_ubm"] = bool(D.hand.mean() >= D.ubm.mean())

# shuffled null (exact per-session label sets, Monte Carlo over sessions)
from itertools import combinations
bl = TR.groupby(["sub", "ses", "block"]).agg(s=("s_ubm", "mean"), cond=("cond", "first")).reset_index()
sess = []
for (s_, se), g in bl.groupby(["sub", "ses"]):
    if len(g) == 6 and (g.cond == "trance").sum() == 3:
        v = g.s.values; sess.append((s_, np.array([v[list(c)].mean() - np.delete(v, list(c)).mean() for c in combinations(range(6), 3)])))
subs = sorted(set(s for s, _ in sess))
draws = np.zeros(10000)
rng = np.random.default_rng(7)
for i in range(10000):
    per = {}
    for s_, opts in sess:
        per.setdefault(s_, []).append(opts[rng.integers(0, 20)])
    draws[i] = np.mean([np.mean(v) for v in per.values()])
summary["shuffle_null_sessions_used"] = len(sess)
summary["shuffle_null_p"] = float((draws >= D.ubm.loc[subs].mean()).mean()) if subs else None

# K4 leave-one-medium-out
lomo = pd.Series({m: D.ubm.drop(m).mean() for m in D.index}); lomo.to_csv(R("lomo_mean_d.csv"))
summary["K4_sign_flip"] = bool((np.sign(lomo) != np.sign(D.ubm.mean())).any())

# K2 strict gate
D80 = pd.DataFrame({k: medium_d(G80[G80["mode"] == "trance"], k) for k in KINDS}); D80.to_csv(R("per_medium_d_gate80.csv"))
w80 = stats.wilcoxon(D80.ubm, alternative="greater")
summary.update(K2_mean_d80=float(D80.ubm.mean()), K2_p80=float(w80.pvalue), K2_pass=bool(w80.pvalue < 0.05 and D80.ubm.mean() > 0))

# twin 1 alpha restriction
GA = TR[TR.alpha_ratio >= 1.5]
DA = pd.DataFrame({k: medium_d(GA, k) for k in KINDS}); DA.to_csv(R("per_medium_d_alpha.csv"))
wa = stats.wilcoxon(DA.ubm, alternative="greater")
summary.update(alpha_n_mediums=len(DA), alpha_mean_d=float(DA.ubm.mean()), alpha_p=float(wa.pvalue),
               alpha_pass=bool(wa.pvalue < 0.05 and DA.ubm.mean() > 0),
               alpha_windows_kept=GA.groupby("cond").size().to_dict(), alpha_windows_before=TR.groupby("cond").size().to_dict())

# K3 mixed model
import statsmodels.formula.api as smf
B = TR.groupby(["sub", "ses", "block"]).agg(score=("s_ubm", "mean"), cond=("cond", "first"),
                                             block_index=("block_index", "first"), line=("line", "mean")).reset_index()
B["trance"] = (B.cond == "trance").astype(int); B.to_csv(R("block_scores.csv"), index=False)
mm = smf.mixedlm("score ~ trance + block_index + line", B, groups=B["sub"], re_formula="1",
                 vc_formula={"ses": "0 + C(ses)"}).fit(reml=True)
summary.update(K3_coef=float(mm.params["trance"]), K3_p=float(mm.pvalues["trance"]),
               K3_block_index_coef=float(mm.params["block_index"]), K3_line_coef=float(mm.params["line"]),
               K3_pass=bool(mm.params["trance"] > 0 and mm.pvalues["trance"] < 0.05))
open(R("mixed_model.txt"), "w").write(str(mm.summary()))

# P3 hypnosis
HY = G95[G95["mode"] == "hyp"]
hb = HY.groupby(["sub", "ses", "cond"]).s_ubm.mean().unstack()
p3 = {}
for c in ["trance", "induction"]:
    if c in hb:
        dd = (hb[c] - hb["rest"]).dropna().groupby("sub").mean(); p3[c] = dd
P3 = pd.DataFrame(p3); P3.to_csv(R("hypnosis_per_person_d.csv"))
if "trance" in P3 and P3.trance.notna().sum() >= 5:
    x = P3.trance.dropna(); wp = stats.wilcoxon(x)
    summary.update(P3_n=int(len(x)), P3_median_d=float(x.median()), P3_p_two_sided=float(wp.pvalue),
                   P3_same_sign=bool(np.sign(x.median()) == np.sign(D.ubm.median())))
    for k in ["hand", "perm"]:
        hk = HY.groupby(["sub", "ses", "cond"])[f"s_{k}"].mean().unstack()
        summary[f"P3_median_d_{k}"] = float((hk["trance"] - hk["rest"]).dropna().groupby("sub").mean().median())
summary["K6_opposite"] = bool(not summary.get("P3_same_sign", True))

# twin 4 drowsiness
sN1 = score("ubm", H["ubm"])[2]
wk = np.where(y == "W")[0]
dz = wk[sN1[wk] >= np.quantile(sN1[wk], 0.9)]
other_w = np.setdiff1d(wk, dz)


Wall = G95
def twin_auc(cond):
    sel = Wall[(Wall["mode"] == "trance") & (Wall.cond == cond)]
    Xa = T["ubm"][sel.index.values]; ga = sel["sub"].values
    Xb = H["ubm"][dz]; gb = hrec[dz]
    X = np.vstack([Xa, Xb]); yy = np.r_[np.ones(len(Xa)), np.zeros(len(Xb))]
    gro = np.r_[ga, gb]
    pr = np.zeros(len(yy))
    for a, b in GroupKFold(5).split(X, yy, gro):
        pr[b] = probe().fit(X[a], yy[a]).predict_proba(X[b])[:, 1]
    return roc_auc_score(yy, pr)
summary["twin4_auc_trance_vs_drowsy"] = float(twin_auc("trance"))
summary["twin4_auc_rest_vs_drowsy"] = float(twin_auc("rest"))
summary["twin4_pass"] = summary["twin4_auc_trance_vs_drowsy"] >= 0.6
summary["twin4_uninformative"] = summary["twin4_auc_rest_vs_drowsy"] >= 0.9
trm = T["ubm"][TR.index.values]
dv = trm[(TR.cond == "trance").values].mean(0) - trm[(TR.cond == "rest").values].mean(0)
hv = H["ubm"][dz].mean(0) - H["ubm"][other_w].mean(0)
summary["twin4_cosine_trance_rest_vs_drowsy_alert"] = float(dv @ hv / np.linalg.norm(dv) / np.linalg.norm(hv))

# P2 exploratory (assumed mapping; NOT confirmatory)
try:
    xl = pd.read_excel("DATA_DIR/dl/meta/Cons-Incorp_levels.xlsx")
    tb = B[B.cond == "trance"].copy()
    tb["ID"] = tb["sub"].str[-2:].astype(int) + 100
    tb["Day"] = tb.ses.str[-1].astype(int); tb["Session"] = tb.block.str[-1].astype(int)
    tb = tb.merge(xl, on=["ID", "Day", "Session"], how="left")
    zs = []
    for s_, g in tb.dropna(subset=["Unc"]).groupby("sub"):
        if len(g) >= 4 and g.Unc.nunique() > 1 and g.score.nunique() > 1:
            zs.append(np.arctanh(np.clip(stats.spearmanr(g.Unc, g.score)[0], -0.999, 0.999)))
    tb.to_csv(R("P2_exploratory_trance_blocks_with_ratings.csv"), index=False)
    summary.update(P2_EXPLORATORY_n=len(zs), P2_EXPLORATORY_mean_rho=float(np.tanh(np.mean(zs))) if zs else None,
                   P2_EXPLORATORY_t_p=float(stats.ttest_1samp(zs, 0).pvalue) if len(zs) > 2 else None)
except Exception as e:
    summary["P2_EXPLORATORY_error"] = str(e)

# verdict
s = summary
if not s["K2_pass"]:
    v = "KILLED"
elif not s["P1_wilcoxon_pass"] or not s["K3_pass"] or s["K4_sign_flip"]:
    v = "NULL"
elif (s["boot_vs_hand_pass"] and s["boot_vs_perm_pass"] and not s["K1_hand_ge_ubm"] and s["alpha_pass"]
      and s["twin4_pass"] and not s["twin4_uninformative"] and not s["K6_opposite"]):
    v = "STRONG"
else:
    v = "WEAK"
s["verdict"] = v
json.dump(s, open(R("summary.json"), "w"), indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o))
print(json.dumps(s, indent=1, default=str))

# figures
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
fig, ax = plt.subplots(1, 3, figsize=(11, 4), sharey=False)
for a, k in zip(ax, KINDS):
    b = TR.groupby(["sub", "ses", "cond"])[f"s_{k}"].mean().unstack().groupby("sub").mean()
    for s_, r in b.iterrows():
        a.plot([0, 1], [r.rest, r.trance], "-o", color="#4a6fa5" if r.trance > r.rest else "#c0504d", alpha=.8, ms=4)
    a.set_xticks([0, 1]); a.set_xticklabels(["rest", "trance"]); a.set_title(f"{k.upper()} probe"); a.set_xlim(-.3, 1.3)
ax[0].set_ylabel("P(N1)+P(REM), per-medium mean")
fig.suptitle("Per-medium paired scores (95th-pct gate); blue = trance higher")
fig.tight_layout(); fig.savefig(os.path.join(OD, "figures", "per_medium_paired.png"), dpi=150); plt.close(fig)
lt = loss[loss["mode"] == "trance"]
fig, ax = plt.subplots(figsize=(5, 3.5))
for i, g in enumerate(["p95", "p80"]):
    t = lt[lt.gate == g].set_index("cond").reindex(["rest", "trance"])
    ax.bar(np.arange(2) + i * 0.38, t.lost_pct, 0.36, label=f"gate {g}", color=["#4a6fa5", "#c0504d"][i])
ax.set_xticks(np.arange(2) + 0.19); ax.set_xticklabels(["rest", "trance"]); ax.set_ylabel("% windows dropped")
ax.set_title("Window loss from the 30-45 Hz gate (ds004040)"); ax.legend(frameon=False)
fig.tight_layout(); fig.savefig(os.path.join(OD, "figures", "gate_window_loss.png"), dpi=150); plt.close(fig)
if "tb" in dir() and tb.Unc.notna().any():
    fig, ax = plt.subplots(figsize=(5, 4))
    ax.scatter(tb.Unc, tb.score, s=14, color="#4a6fa5")
    ax.set_xlabel("Unc rating (assumed ID mapping)"); ax.set_ylabel("block P(N1)+P(REM)")
    ax.set_title("EXPLORATORY: rating vs score (mapping unconfirmed)")
    fig.tight_layout(); fig.savefig(os.path.join(OD, "figures", "rating_vs_score_EXPLORATORY.png"), dpi=150); plt.close(fig)
