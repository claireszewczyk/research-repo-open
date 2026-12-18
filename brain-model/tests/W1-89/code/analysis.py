"""#89 analysis: human sleep-stage probe (BOAS) on frozen UBM embeddings, applied zero-shot to hypnosis EEG.
Implements docs/preregistration.md exactly. Usage: analysis.py [--cache DIR] [--out DIR] [--nnull N] [--nperm N]
Every number written to OUT/*.json. Nulls included."""
import argparse, glob, json, os, sys, time, warnings
warnings.filterwarnings("ignore")
os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
from joblib import Parallel, delayed
import numpy as np, pandas as pd
from scipy import stats
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold
from sklearn.preprocessing import StandardScaler

ap = argparse.ArgumentParser()
ap.add_argument("--cache", default="DATA_DIR/work/cache")
ap.add_argument("--out", default="DATA_DIR/work/results")
ap.add_argument("--conds", default="DATA_DIR/work/results/ds004572_conditions.csv")
ap.add_argument("--nnull", type=int, default=200)      # shuffled-stage probe refits (K5 / S1 null)
ap.add_argument("--nperm", type=int, default=10000)    # within-subject condition permutations
ap.add_argument("--nboot", type=int, default=5000)
ap.add_argument("--jobs", type=int, default=4)
a = ap.parse_args()
os.makedirs(a.out, exist_ok=True)
RNG = np.random.default_rng(89)
CGRID = [1e-3, 1e-2, 1e-1, 1.0, 10.0]
FEATS = ["ubm", "perm0", "perm1", "perm2", "hand", "ubm4", "hand4"]
KEY = {"ubm": "emb_ubm", "perm0": "emb_perm0", "perm1": "emb_perm1", "perm2": "emb_perm2", "hand": "hand",
       "ubm4": "emb_ubm4", "hand4": "hand4", "ubm_perfile": "emb_ubm_perfile"}
T0 = time.time()

def log(*x):
    print(f"[{time.time() - T0:7.0f}s]", *x, flush=True)

def dump(name, obj):
    p = f"{a.out}/{name}.json"
    with open(p + ".tmp", "w") as f:
        json.dump(obj, f, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o))
    os.replace(p + ".tmp", p)

def fit_lr(X, y, C):
    sc = StandardScaler().fit(X)
    m = LogisticRegression(C=C, class_weight="balanced", max_iter=3000).fit(sc.transform(X), y)
    return lambda Z: m.predict_proba(sc.transform(Z))

def macro_auc(y, P):
    return roc_auc_score(y, P, multi_class="ovr", average="macro", labels=np.arange(P.shape[1]))

def choose_C(X, y, g):
    best, bc = -1, None
    for C in CGRID:
        P = np.zeros((len(y), 5))
        for tr, te in GroupKFold(3).split(X, y, g):
            P[te] = fit_lr(X[tr], y[tr], C)(X[te])
        s = macro_auc(y, P)
        if s > best: best, bc = s, C
    return bc

# ---------------------------------------------------------------- BOAS (training)
B = [dict(np.load(f, allow_pickle=True)) for f in sorted(glob.glob(f"{a.cache}/boas_*.npz"))]
log("BOAS nights", len(B))
yb = np.concatenate([b["stage"] for b in B]).astype(int)
gb = np.concatenate([np.full(len(b["stage"]), int(b["pid"])) for b in B])
nightb = np.concatenate([np.full(len(b["stage"]), i) for i, b in enumerate(B)])
XB = {k: np.concatenate([b[KEY[k]] for b in B]).astype(np.float64) for k in FEATS}

# stage-key sanity: relative delta (hand[:,0]) should be N3 > N2 > N1 and W lowest-or-near; alpha (hand[:,2]) W>N2
H = XB["hand"]
key_check = {s: {"rel_delta": float(H[yb == i, 0].mean()), "rel_alpha": float(H[yb == i, 2].mean()),
                 "rel_beta": float(H[yb == i, 3].mean()), "n": int((yb == i).sum())}
             for i, s in enumerate(["W", "N1", "N2", "N3", "R"])}
kc = key_check
key_ok = kc["N3"]["rel_delta"] > kc["N2"]["rel_delta"] > kc["N1"]["rel_delta"] and kc["W"]["rel_beta"] > kc["N3"]["rel_beta"]
dump("boas_stage_key_check", {"per_stage": key_check, "passes": bool(key_ok)})

# S1: held-out-person sleep staging per feature set; C chosen by inner grouped CV on training folds
s1, heldP, Cfinal = {}, {}, {}
outer = list(GroupKFold(5).split(XB["ubm"], yb, gb))
def s1_job(k):
    P = np.zeros((len(yb), 5)); Cs = []
    for tr, te in outer:
        C = choose_C(XB[k][tr], yb[tr], gb[tr]); Cs.append(C)
        P[te] = fit_lr(XB[k][tr], yb[tr], C)(XB[k][te])
    return k, P, Cs, choose_C(XB[k], yb, gb)
for k, P, Cs, Cf in Parallel(n_jobs=a.jobs)(delayed(s1_job)(k) for k in FEATS):
    heldP[k] = P; Cfinal[k] = Cf
    s1[k] = {"macro_auc": macro_auc(yb, P), "n1_vs_rest_auc": roc_auc_score(yb == 1, P[:, 1]),
             "per_stage_auc": {s: roc_auc_score(yb == i, P[:, i]) for i, s in enumerate(["W", "N1", "N2", "N3", "R"])},
             "fold_C": Cs, "final_C": Cfinal[k],
             "confusion_argmax": pd.crosstab(yb, P.argmax(1)).values.tolist()}
    log("S1", k, round(s1[k]["macro_auc"], 3), "N1", round(s1[k]["n1_vs_rest_auc"], 3))

def boot_auc_diff(fa, fb, col=1, n=2000):
    ug = np.unique(gb); idx = {g: np.where(gb == g)[0] for g in ug}; d = []
    for _ in range(n):
        ii = np.concatenate([idx[g] for g in RNG.choice(ug, len(ug))])
        yy = yb[ii] == col
        if yy.all() or (~yy).all(): continue
        d.append(roc_auc_score(yy, heldP[fa][ii, col]) - roc_auc_score(yy, heldP[fb][ii, col]))
    d = np.array(d)
    return {"diff": roc_auc_score(yb == col, heldP[fa][:, col]) - roc_auc_score(yb == col, heldP[fb][:, col]),
            "ci95": [float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))], "p_one_sided": float((d <= 0).mean())}
bestperm = max(["perm0", "perm1", "perm2"], key=lambda k: s1[k]["n1_vs_rest_auc"])
s1_cmp = {"ubm_minus_hand_N1": boot_auc_diff("ubm", "hand"), f"ubm_minus_{bestperm}_N1": boot_auc_diff("ubm", bestperm)}
gate = {"ubm_macro_ge_0.80": s1["ubm"]["macro_auc"] >= 0.80, "ubm_n1_ge_0.70": s1["ubm"]["n1_vs_rest_auc"] >= 0.70}
gate["passes"] = all(gate.values())
dump("s1_sleep_probe", {"n_windows": int(len(yb)), "n_people": int(len(np.unique(gb))), "n_nights": len(B),
                        "stage_counts": np.bincount(yb, minlength=5).tolist(), "results": s1, "comparisons": s1_cmp,
                        "gate_K7": gate})

# final probes on all BOAS
PROBE = {k: fit_lr(XB[k], yb, Cfinal[k]) for k in FEATS}

# ---------------------------------------------------------------- ds004572
conds = pd.read_csv(a.conds)
Hs = []
for f in sorted(glob.glob(f"{a.cache}/h4572_*.npz")):
    d = dict(np.load(f, allow_pickle=True)); sub = os.path.basename(f)[6:-4]
    bid = int(sub.split("-")[1]); row = conds[conds.bids_id == bid]
    if row.empty: continue
    df = pd.DataFrame({"sub": sub, "seg": d["seg"].astype(str), "pos": d["pos"].astype(int),
                       "t_in_seg": d["t_in_seg"], "t_session": d["t_session"], "blinks": d["blinks"],
                       "ta": d["ta"], "hf": d["hand"][:, 4], "lvar": d["hand"][:, 5], "occ_alpha": d["hand"][:, 11]})
    for k in FEATS + ["ubm_perfile"]:
        if KEY[k] in d:
            P = PROBE["ubm" if k == "ubm_perfile" else k](d[KEY[k]].astype(np.float64))
            df[f"pN1_{k}"] = P[:, 1]; df[f"arg_{k}"] = P.argmax(1)
    r = row.iloc[0]
    df["true"] = [np.nan if p in (0, 5) else float(str(r[f"trial_type_{p}"]).upper() == "TRUE") for p in df.pos]
    df["labhyp"] = [np.nan if p in (0, 5) else float(str(r[f"description_type_{p}"]).lower() == "hypnosis") for p in df.pos]
    df["depth"] = [np.nan if p in (0, 5) else pd.to_numeric(r[f"hypnosis_depth_{p}"], errors="coerce") for p in df.pos]
    df["alpha_check"] = json.dumps(dict(zip(d["alpha_seg_names"].astype(str).tolist(), d["alpha_seg_vals"].tolist())))
    Hs.append(df)
HD = pd.concat(Hs, ignore_index=True)
HD["part"] = np.where(HD.seg.str.startswith("induction"), "induction", np.where(HD.seg.str.startswith("experience"), "experience", "rest"))
log("ds004572 subjects", HD["sub"].nunique(), "windows", len(HD))

# alignment check: our C3/C4 absolute alpha per segment vs the authors' CZ_alpha_<segment> (within-subject Spearman)
align = []
master = conds.set_index("bids_id")
for sub, g in HD.groupby("sub"):
    ac = json.loads(g.alpha_check.iloc[0]); bid = int(sub.split("-")[1])
    pairs = [(v, pd.to_numeric(master.loc[bid].get(f"CZ_alpha_{s}", np.nan), errors="coerce")) for s, v in ac.items()]
    pairs = [(x, y) for x, y in pairs if np.isfinite(y)]
    if len(pairs) >= 5: align.append(stats.spearmanr(*zip(*pairs))[0])
align = np.array(align, float)
dump("ds004572_alignment_check", {"n_subjects": int(np.isfinite(align).sum()), "mean_within_subject_spearman": float(np.nanmean(align)) if len(align) else None,
                                  "passes_ge_0.5": bool(len(align) and np.nanmean(align) >= 0.5), "per_subject": align.tolist()})

def trial_table(df, col, parts=("induction", "experience")):
    t = df[df.part.isin(parts)].groupby(["sub", "pos"]).agg(y=(col, "mean"), true=("true", "first"),
                                                         labhyp=("labhyp", "first"), depth=("depth", "first")).reset_index()
    ok = t.groupby("sub").true.transform(lambda s: s.notna().all() and s.sum() == 2 and len(s) == 4)
    return t[ok.astype(bool)].reset_index(drop=True)

def fe_coef(t, which, use_pos=True, use_other=True):
    """Fixed-effects OLS: y ~ subject + true + labhyp + pos; returns coefficient of `which`."""
    yd = t.y - t.groupby("sub").y.transform("mean")
    cols = [which] + (["labhyp" if which == "true" else "true"] if use_other else []) + (["pos"] if use_pos else [])
    X = np.column_stack([t[c] - t.groupby("sub")[c].transform("mean") for c in cols])
    return float(np.linalg.lstsq(X, yd.values, rcond=None)[0][0])

def perm_within(t, which, stat_fn, n):
    """Null: within each subject, re-assign `which` among its 4 trials keeping 2/2 balance."""
    subs = t["sub"].values; obs = stat_fn(t); null = np.empty(n); tt = t.copy()
    groups = [np.where(subs == s)[0] for s in np.unique(subs)]
    for i in range(n):
        v = tt[which].values.copy()
        for g in groups: v[g] = v[g][RNG.permutation(len(g))]
        tt[which] = v; null[i] = stat_fn(tt)
    return obs, float((np.sum(null >= obs) + 1) / (n + 1)), null

def dz_adj(t, which="true"):
    other = "labhyp" if which == "true" else "true"
    tt = t.copy(); yd = tt.y - tt.groupby("sub").y.transform("mean")
    X = np.column_stack([tt[c] - tt.groupby("sub")[c].transform("mean") for c in (other, "pos")])
    beta = np.linalg.lstsq(X, yd.values, rcond=None)[0]; tt["r"] = yd.values - X @ beta
    d = tt.groupby("sub").apply(lambda g: g.r[g[which] == 1].mean() - g.r[g[which] == 0].mean())
    return float(d.mean() / d.std(ddof=1)), d.values

def signflip(d, n):
    d = np.asarray(d, float); d = d[np.isfinite(d)]; obs = d.mean()
    null = np.array([(d * RNG.choice([-1, 1], len(d))).mean() for _ in range(n)])
    return float(obs), float((np.sum(null >= obs) + 1) / (n + 1))

def rest_matched(df, col):
    """Per subject: mean over 4 trials of (trial mean - rest line interpolated between baseline1 (pos 0) and baseline2 (pos 5))."""
    out = {}
    for sub, g in df.groupby("sub"):
        b1 = g[g.seg == "baseline1"][col].mean(); b2 = g[g.seg == "baseline2"][col].mean()
        tr = g[g.part != "rest"].groupby("pos")[col].mean()
        if not np.isfinite(b1) or not np.isfinite(b2) or len(tr) < 4: continue
        out[sub] = float(np.mean([v - (b1 + (b2 - b1) * p / 5) for p, v in tr.items()]))
    return pd.Series(out)

cols = {k: f"pN1_{k}" for k in FEATS + ["ubm_perfile"] if f"pN1_{k}" in HD} | {"ta": "ta"}
res = {}
for k, col in cols.items():
    t = trial_table(HD, col)
    b_true, p_true, _ = perm_within(t, "true", lambda x: fe_coef(x, "true"), a.nperm)
    b_lab, p_lab, _ = perm_within(t, "labhyp", lambda x: fe_coef(x, "labhyp"), a.nperm)
    dz_t, d_t = dz_adj(t, "true"); dz_l, _ = dz_adj(t, "labhyp")
    rm = rest_matched(HD, col); rm_obs, rm_p = signflip(rm.values, a.nperm)
    raw_d = t.groupby("sub").apply(lambda g: g.y[g.true == 1].mean() - g.y[g.true == 0].mean())
    res[k] = {"n_subjects": int(t["sub"].nunique()),
              "P1_true_vs_sham": {"b": b_true, "p_perm_one_sided": p_true, "dz_adj": dz_t, "raw_mean_diff": float(raw_d.mean()),
                                  "wilcoxon_p_one_sided": float(stats.wilcoxon(raw_d, alternative="greater").pvalue)},
              "P3_label_hyp_vs_control": {"b": b_lab, "p_perm_one_sided": p_lab, "dz_adj": dz_l},
              "P2_vs_time_matched_rest": {"mean_diff": rm_obs, "p_signflip_one_sided": rm_p,
                                          "dz": float(rm.mean() / rm.std(ddof=1)), "n": int(len(rm))},
              "segment_means": HD.groupby("part")[col].mean().to_dict(),
              "condition_means": t.groupby("true").y.mean().to_dict()}
    log("ds004572", k, "P1 b=%.4f p=%.4f dz=%.2f | P2 %.4f p=%.4f" % (b_true, p_true, dz_t, rm_obs, rm_p))

def boot_dz(kA, others, n):
    tA = trial_table(HD, cols[kA]); subs = tA["sub"].unique()
    tabs = {k: trial_table(HD, cols[k]) for k in [kA] + others}
    obs = dz_adj(tabs[kA])[0] - max(dz_adj(tabs[k])[0] for k in others); d = []
    for _ in range(n):
        s = RNG.choice(subs, len(subs))
        def sub_t(tt):
            parts = [tt[tt["sub"] == x].assign(sub=f"{x}_{j}") for j, x in enumerate(s)]
            return pd.concat(parts, ignore_index=True)
        try:
            d.append(dz_adj(sub_t(tabs[kA]))[0] - max(dz_adj(sub_t(tabs[k]))[0] for k in others))
        except Exception:
            continue
    d = np.array(d)
    return {"obs": float(obs), "ci95": [float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))], "p_one_sided": float((d <= 0).mean())}

P4 = boot_dz("ubm", ["hand", "ta"], min(a.nboot, 2000))
P5 = boot_dz("ubm", ["perm0", "perm1", "perm2"], min(a.nboot, 2000))
log("P4", P4, "P5", P5)

# H3 (secondary): within-subject Spearman of self-rated depth vs trial mean P(N1)
h3 = {}
for k in ["ubm", "hand", "ta", "perm0"]:
    t = trial_table(HD, cols[k]); rs = []
    for sub, g in t.groupby("sub"):
        if g.depth.notna().sum() == 4 and g.depth.nunique() > 1 and g.y.nunique() > 1:
            rs.append(stats.spearmanr(g.depth, g.y)[0])
    o, p = signflip(rs, a.nperm); h3[k] = {"mean_rho": o, "p_signflip_one_sided": p, "n": len(rs)}

# ---------------------------------------------------------------- kill tests (ds004572, UBM)
kill = {}
tU = trial_table(HD, cols["ubm"])
# K2 eyes
bl = trial_table(HD, "blinks"); oa = trial_table(HD, "occ_alpha")
def paired(t):
    d = t.groupby("sub").apply(lambda g: g.y[g.true == 1].mean() - g.y[g.true == 0].mean()).dropna()
    return {"mean_diff": float(d.mean()), "wilcoxon_p_two_sided": float(stats.wilcoxon(d).pvalue) if (d != 0).any() else 1.0}
kill["K2_eyes"] = {"blinks_per_window_true_minus_sham": paired(bl), "occ_rel_alpha_true_minus_sham": paired(oa),
                   "blinks_per_window_by_part": HD.groupby("part").blinks.mean().to_dict(),
                   "share_windows_zero_blinks_by_part": HD.groupby("part").blinks.apply(lambda s: float((s == 0).mean())).to_dict()}
t0 = trial_table(HD[HD.blinks == 0], cols["ubm"])
b, p, _ = perm_within(t0, "true", lambda x: fe_coef(x, "true"), a.nperm)
kill["K2_eyes"]["P1_blink_free_windows"] = {"b": b, "p": p, "n_subjects": int(t0["sub"].nunique())}
rm0 = rest_matched(HD[HD.blinks == 0], cols["ubm"]); o, pp = signflip(rm0.values, a.nperm)
kill["K2_eyes"]["P2_blink_free_windows"] = {"mean_diff": o, "p": pp}
# K3 time-in-session
k3 = {}
for parts in (("induction",), ("experience",)):
    tt = trial_table(HD, cols["ubm"], parts); b, p, _ = perm_within(tt, "true", lambda x: fe_coef(x, "true"), a.nperm)
    k3[parts[0]] = {"b": b, "p": p}
b, p, _ = perm_within(tU, "true", lambda x: fe_coef(x, "true", use_pos=False), a.nperm); k3["no_position_covariate"] = {"b": b, "p": p}
drift = HD[HD.part == "rest"].groupby(["sub", "seg"])[cols["ubm"]].mean().unstack()
dd = (drift["baseline2"] - drift["baseline1"]).dropna(); o, p = signflip(dd.values, a.nperm)
k3["rest_drift_baseline2_minus_baseline1"] = {"mean": o, "p_one_sided": p, "n": int(len(dd))}
pos_eff = tU.groupby("pos").y.mean().to_dict(); k3["trial_mean_by_position"] = pos_eff
kill["K3_time"] = k3
# K4 EMG / amplitude: residualise window P(N1) on rel 30-75 Hz power and log variance within subject
Hk = HD.copy()
for c in ["hf", "lvar", cols["ubm"]]:
    Hk[c + "_d"] = Hk[c] - Hk.groupby("sub")[c].transform("mean")
Xr = Hk[["hf_d", "lvar_d"]].values; beta = np.linalg.lstsq(Xr, Hk[cols["ubm"] + "_d"].values, rcond=None)[0]
Hk["pN1_res"] = Hk[cols["ubm"] + "_d"] - Xr @ beta
tk = trial_table(Hk, "pN1_res"); b, p, _ = perm_within(tk, "true", lambda x: fe_coef(x, "true"), a.nperm)
rmk = rest_matched(Hk, "pN1_res"); o, pp = signflip(rmk.values, a.nperm)
kill["K4_emg_amplitude"] = {"P1": {"b": b, "p": p}, "P2": {"mean_diff": o, "p": pp}, "beta_hf_lvar": beta.tolist(),
                            "hf_true_minus_sham": paired(trial_table(HD, "hf"))}
# K6 C/O-only probe
kill["K6_no_frontal"] = {"P1": res.get("ubm4", {}).get("P1_true_vs_sham"), "P2": res.get("ubm4", {}).get("P2_vs_time_matched_rest"),
                         "S1_ubm4": s1["ubm4"]["n1_vs_rest_auc"]}
# K8 domain sanity
arg = HD[HD.part == "rest"]["arg_ubm"]
kill["K8_domain"] = {"rest_argmax_share": {s: float((arg == i).mean()) for i, s in enumerate(["W", "N1", "N2", "N3", "R"])},
                     "all_argmax_share": {s: float((HD.arg_ubm == i).mean()) for i, s in enumerate(["W", "N1", "N2", "N3", "R"])},
                     "passes_N2N3_lt_0.30": bool(((arg == 2) | (arg == 3)).mean() < 0.30)}
# K9 jackknife
subs = tU["sub"].unique(); jk = [fe_coef(tU[tU["sub"] != s], "true") for s in subs]
kill["K9_jackknife"] = {"share_same_sign": float(np.mean(np.sign(jk) == np.sign(res["ubm"]["P1_true_vs_sham"]["b"]))),
                        "min": float(np.min(jk)), "max": float(np.max(jk))}
# K10 per-file scaling
if "pN1_ubm_perfile" in HD:
    kill["K10_perfile_scaling"] = {"P1": res["ubm_perfile"]["P1_true_vs_sham"], "P2": res["ubm_perfile"]["P2_vs_time_matched_rest"]}
dump("ds004572_kill_tests_partial", kill)

# K5 + S1 null: 200 probes trained on stage labels shuffled within night (fixed C = UBM final C)
log("K5 shuffled-stage probes", a.nnull)
tr_idx = np.isin(gb, np.unique(gb)[RNG.permutation(len(np.unique(gb)))[: int(0.8 * len(np.unique(gb)))]])
real_split = fit_lr(XB["ubm"][tr_idx], yb[tr_idx], Cfinal["ubm"])(XB["ubm"][~tr_idx])
real_split_auc = roc_auc_score(yb[~tr_idx] == 1, real_split[:, 1])
H_ubm = np.concatenate([dict(np.load(f, allow_pickle=True))["emb_ubm"] for f in sorted(glob.glob(f"{a.cache}/h4572_*.npz"))
                        if not conds[conds.bids_id == int(os.path.basename(f)[6:-4].split("-")[1])].empty]).astype(np.float64)
assert len(H_ubm) == len(HD)
base_tab = HD[["sub", "pos", "seg", "part", "true", "labhyp", "depth"]].copy()
def null_job(i, seed):
    rng = np.random.default_rng(seed); ys = yb.copy()
    for n in np.unique(nightb):
        ii = np.where(nightb == n)[0]; ys[ii] = ys[ii][rng.permutation(len(ii))]
    pr = fit_lr(XB["ubm"][tr_idx], ys[tr_idx], Cfinal["ubm"])
    au = roc_auc_score(yb[~tr_idx] == 1, pr(XB["ubm"][~tr_idx])[:, 1])
    pr_all = fit_lr(XB["ubm"], ys, Cfinal["ubm"])
    tmp = base_tab.copy(); tmp["pn"] = pr_all(H_ubm)[:, 1]
    return au, fe_coef(trial_table(tmp, "pn"), "true"), float(rest_matched(tmp, "pn").mean())
outs = Parallel(n_jobs=a.jobs, verbose=5)(delayed(null_job)(i, 1000 + i) for i in range(a.nnull))
null_auc = [o[0] for o in outs]; null_b = [o[1] for o in outs]; null_rm = [o[2] for o in outs]
null_b, null_rm, null_auc = map(np.array, (null_b, null_rm, null_auc))
obs_b = res["ubm"]["P1_true_vs_sham"]["b"]; obs_rm = res["ubm"]["P2_vs_time_matched_rest"]["mean_diff"]
kill["K5_shuffled_stage_probes"] = {
    "n": int(a.nnull), "S1_split_real_N1_auc": float(real_split_auc), "S1_null_N1_auc_mean": float(null_auc.mean()),
    "S1_null_N1_auc_95pct": float(np.percentile(null_auc, 95)), "S1_p": float((np.sum(null_auc >= real_split_auc) + 1) / (a.nnull + 1)),
    "P1_obs_b": obs_b, "P1_null_95pct": float(np.percentile(null_b, 95)), "P1_p": float((np.sum(null_b >= obs_b) + 1) / (a.nnull + 1)),
    "P2_obs": obs_rm, "P2_null_95pct": float(np.percentile(null_rm, 95)), "P2_p": float((np.sum(null_rm >= obs_rm) + 1) / (a.nnull + 1))}
dump("ds004572_kill_tests", kill)

# ---------------------------------------------------------------- ds006437 (second dataset)
S = []
for f in sorted(glob.glob(f"{a.cache}/h6437_*.npz")):
    d = dict(np.load(f, allow_pickle=True)); sub = os.path.basename(f)[6:-4]
    df = pd.DataFrame({"sub": sub, "ses": d["ses"], "kind": d["kind"].astype(str), "phase": d["phase"].astype(str),
                       "t_in_seg": d["t_in_seg"], "t_since": d["t_since_phase"], "ta": d["ta"], "blinks": d["blinks"]})
    for k in FEATS:
        if KEY[k] in d: df[f"pN1_{k}"] = PROBE[k](d[KEY[k]].astype(np.float64))[:, 1]
    S.append(df)
second = {}
if S:
    SD = pd.concat(S, ignore_index=True)
    # deep phase: after D_pressed + 60 s (stair count finished) until A_pressed; early induction: first 180 s after I_pressed
    deep_letters = set("DPSCLRNB")
    SD["deep"] = SD.phase.isin(deep_letters) & ~((SD.phase == "D") & (SD.t_since < 60))
    SD["early"] = (SD.phase == "I") & (SD.t_since <= 180)
    for k in ["ubm", "perm0", "perm1", "perm2", "hand", "ta", "ubm4"]:
        col = cols[k] if k != "ta" else "ta"
        per = []
        for (sub, ses), g in SD[SD.kind == "hyp"].groupby(["sub", "ses"]):
            if g.deep.sum() >= 5 and g.early.sum() >= 5:
                per.append((sub, g[g.deep][col].mean() - g[g.early][col].mean()))
        ps = pd.DataFrame(per, columns=["sub", "d"]).groupby("sub").d.mean()
        o, p = signflip(ps.values, a.nperm)
        vb = []
        for (sub, ses), g in SD.groupby(["sub", "ses"]):
            if (g.kind == "baseline").sum() >= 5 and g.deep.sum() >= 5:
                vb.append((sub, g[g.deep][col].mean() - g[g.kind == "baseline"][col].mean()))
        vb = pd.DataFrame(vb, columns=["sub", "d"]).groupby("sub").d.mean()
        o2, p2 = signflip(vb.values, a.nperm)
        second[k] = {"P6_deep_minus_early_induction": {"mean": o, "p_signflip_one_sided": p, "n_subjects": int(len(ps)),
                                                       "dz": float(ps.mean() / ps.std(ddof=1)) if len(ps) > 1 else None},
                     "desc_deep_minus_eyes_open_baseline": {"mean": o2, "p": p2, "n": int(len(vb))},
                     "phase_means": SD[SD.kind == "hyp"].groupby("phase")[col].mean().to_dict()}
    second["blinks_per_window"] = {"baseline": float(SD[SD.kind == "baseline"].blinks.mean()),
                                   "early": float(SD[SD.early].blinks.mean()), "deep": float(SD[SD.deep].blinks.mean())}
    second["n_subjects"] = int(SD["sub"].nunique()); second["n_windows"] = int(len(SD))
dump("ds006437_second_dataset", second)

# ---------------------------------------------------------------- Holm family P1..P6 and verdict inputs
fam = {"P1": res["ubm"]["P1_true_vs_sham"]["p_perm_one_sided"], "P2": res["ubm"]["P2_vs_time_matched_rest"]["p_signflip_one_sided"],
       "P3": res["ubm"]["P3_label_hyp_vs_control"]["p_perm_one_sided"], "P4": P4["p_one_sided"], "P5": P5["p_one_sided"],
       "P6": second.get("ubm", {}).get("P6_deep_minus_early_induction", {}).get("p_signflip_one_sided", 1.0)}
names = list(fam); pv = np.array([fam[n] for n in names]); order = np.argsort(pv); adj = np.empty(len(pv)); run = 0
for r, i in enumerate(order):
    run = max(run, (len(pv) - r) * pv[i]); adj[i] = min(1.0, run)
holm = {n: {"p": float(fam[n]), "p_holm": float(adj[i]), "pass": bool(adj[i] < 0.05)} for i, n in enumerate(names)}
dump("ds004572_primary", {"by_feature_set": res, "P4_ubm_vs_hand_ta": P4, "P5_ubm_vs_perm": P5, "H3_depth": h3, "holm": holm})
log("HOLM", holm)
log("done")
