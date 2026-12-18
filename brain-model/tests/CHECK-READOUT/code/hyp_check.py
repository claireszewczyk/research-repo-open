"""CHECK on #89 (hypnosis reads as N1). usage:
  hyp_check.py tokens ENC        -> tokens for all BOAS nights and ds004572 subjects (small, small_perm0, base, base_perm0)
  hyp_check.py run ARM RO        -> S1 (held-out people) + P1/P3 on ds004572 for ARM (ENC | hand | ta) and readout a-d"""
import sys, os, glob, json, time, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ubmtok, readouts as R
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold
C_ = "DATA_DIR/data/hypcache"; OUT = "DATA_DIR/data/check/hyp"; RES = "DATA_DIR/check/results/hyp"
os.makedirs(OUT, exist_ok=True); os.makedirs(RES, exist_ok=True)
CGRID = [1e-3, 1e-2, 1e-1, 1.0, 10.0]
BF = sorted(glob.glob(f"{C_}/boas_*.npz"), key=lambda f: int(f.split("sub-")[1][:-4]))
conds = pd.read_csv("DATA_DIR/hyp/ds004572_conditions.csv")
HF = [f for f in sorted(glob.glob(f"{C_}/h4572_*.npz")) if not conds[conds.bids_id == int(f.split("sub-")[1][:-4])].empty]
# NB the original sorted BOAS files lexicographically (glob sorted): keep that order for identical GroupKFold folds
BF = sorted(glob.glob(f"{C_}/boas_*.npz"))

def stack(files, key):
    return np.concatenate([np.load(f, allow_pickle=True)[key] for f in files])

cmd = sys.argv[1]
if cmd == "tokens":
    enc = sys.argv[2]; size = enc.split("_")[0]
    if enc == "base_perm0" and os.environ.get("FORCE_BASE_PERM") != "1":
        print("D8: hypnosis base_perm0 tokens only if a base cell passes; skipped", flush=True); sys.exit(0)
    perm = int(enc.split("perm")[1]) if "perm" in enc else None
    for tag, files in (("boas", BF), ("h4572", HF)):
        x = stack(files, "x"); pos = stack(files, "pos")
        T = ubmtok.tokens_to_memmap(x, pos, f"{OUT}/{tag}_{enc}.npy", size, perm, batch=64); print(tag, enc, T.shape, flush=True)
    sys.exit(0)

arm, ro = sys.argv[2], sys.argv[3]; RNG = np.random.default_rng(89); t0 = time.time()
yb = stack(BF, "stage").astype(int); gb = np.concatenate([np.full(len(np.load(f)["stage"]), int(np.load(f)["pid"])) for f in BF])
def fit_lr(X, y, C):
    sc = StandardScaler().fit(X); m = LogisticRegression(C=C, class_weight="balanced", max_iter=3000).fit(sc.transform(X), y)
    return lambda Z: m.predict_proba(sc.transform(Z))
def macro_auc(y, P): return roc_auc_score(y, P, multi_class="ovr", average="macro", labels=np.arange(P.shape[1]))
def choose_C(X, y, g):
    best, bc = -1, None
    for C in CGRID:
        P = np.zeros((len(y), 5))
        for tr, te in GroupKFold(3).split(X, y, g): P[te] = fit_lr(X[tr], y[tr], C)(X[te])
        s = macro_auc(y, P)
        if s > best: best, bc = s, C
    return bc
if arm == "hand":
    XB, XH = stack(BF, "hand").astype(np.float64), stack(HF, "hand").astype(np.float64)
elif arm != "ta":
    TB = np.load(f"{OUT}/boas_{arm}.npy", mmap_mode="r"); TH = np.load(f"{OUT}/h4572_{arm}.npy", mmap_mode="r")
    if ro != "c":
        pb, ph = ubmtok.pooled(TB, 6), ubmtok.pooled(TH, 6)
        sel = (lambda p: p["mean"]) if ro == "a" else (lambda p: np.hstack([p["mean"], p["std"], p["max"]]))
        if ro == "cp": sel = lambda p: p["chmean"]
        XB, XH = sel(pb).astype(np.float64), sel(ph).astype(np.float64)
def fit(idx, C=None):
    """-> scorer(B or H, idx) returning (n,5) probabilities, chosen C"""
    if ro in ("a", "b", "cp"):
        C = C if C is not None else choose_C(XB[idx], yb[idx], gb[idx]); f = fit_lr(XB[idx], yb[idx], C)
        return (lambda which, ii: f((XB if which == "B" else XH)[ii])), C
    if ro == "d":
        f = R.fit_hgb(XB[idx], yb[idx]); return (lambda which, ii: f((XB if which == "B" else XH)[ii])), None
    f = R.fit_attn(TB, yb, idx); return (lambda which, ii: f(ii, None if which == "B" else TH)), None
res = {"arm": arm, "readout": ro, "n_boas_windows": int(len(yb)), "n_people": int(len(np.unique(gb)))}
if arm != "ta":
    P = np.zeros((len(yb), 5)); Cs = []
    for tr, te in GroupKFold(5).split(np.zeros(len(yb)), yb, gb):
        sc, C = fit(tr); Cs.append(C); P[te] = sc("B", te)
    res["S1"] = {"macro_auc": macro_auc(yb, P), "n1_vs_rest_auc": roc_auc_score(yb == 1, P[:, 1]), "fold_C": Cs}
    np.save(f"{RES}/S1_heldP_{arm}_{ro}.npy", P)
    print(arm, ro, "S1", round(res["S1"]["macro_auc"], 4), round(res["S1"]["n1_vs_rest_auc"], 4), f"{time.time()-t0:.0f}s", flush=True)
    sc, Cf = fit(np.arange(len(yb))); res["final_C"] = Cf
    pn1 = sc("H", np.arange(len(stack(HF, "ta"))))[:, 1]
else:
    pn1 = stack(HF, "ta")
# ds004572 trial table, P1 / P3 exactly as #89 analysis.py
rows = []; o = 0
for f in HF:
    d = np.load(f, allow_pickle=True); sub = "sub-" + f.split("sub-")[1][:-4]; n = len(d["seg"])
    r = conds[conds.bids_id == int(sub.split("-")[1])].iloc[0]
    df = pd.DataFrame({"sub": sub, "seg": d["seg"].astype(str), "pos": d["tpos"].astype(int), "y_": pn1[o:o + n]}); o += n
    df["true"] = [np.nan if p in (0, 5) else float(str(r[f"trial_type_{p}"]).upper() == "TRUE") for p in df.pos]
    df["labhyp"] = [np.nan if p in (0, 5) else float(str(r[f"description_type_{p}"]).lower() == "hypnosis") for p in df.pos]
    rows.append(df)
HD = pd.concat(rows, ignore_index=True)
HD["part"] = np.where(HD.seg.str.startswith("induction"), "induction", np.where(HD.seg.str.startswith("experience"), "experience", "rest"))
def trial_table(df, col):
    t = df[df.part.isin(("induction", "experience"))].groupby(["sub", "pos"]).agg(y=(col, "mean"), true=("true", "first"), labhyp=("labhyp", "first")).reset_index()
    ok = t.groupby("sub").true.transform(lambda s: s.notna().all() and s.sum() == 2 and len(s) == 4)
    return t[ok.astype(bool)].reset_index(drop=True)
def fe_coef(t, which):
    yd = t.y - t.groupby("sub").y.transform("mean"); cols = [which, "labhyp" if which == "true" else "true", "pos"]
    X = np.column_stack([t[c] - t.groupby("sub")[c].transform("mean") for c in cols])
    return float(np.linalg.lstsq(X, yd.values, rcond=None)[0][0])
def perm_within(t, which, n=10000):
    subs = t["sub"].values; obs = fe_coef(t, which); null = np.empty(n); tt = t.copy()
    groups = [np.where(subs == s)[0] for s in np.unique(subs)]
    for i in range(n):
        v = tt[which].values.copy()
        for g in groups: v[g] = v[g][RNG.permutation(len(g))]
        tt[which] = v; null[i] = fe_coef(tt, which)
    return obs, float((np.sum(null >= obs) + 1) / (n + 1))
def dz_adj(t, which):
    other = "labhyp" if which == "true" else "true"; tt = t.copy(); yd = tt.y - tt.groupby("sub").y.transform("mean")
    X = np.column_stack([tt[c] - tt.groupby("sub")[c].transform("mean") for c in (other, "pos")])
    tt["r"] = yd.values - X @ np.linalg.lstsq(X, yd.values, rcond=None)[0]
    d = tt.groupby("sub").apply(lambda g: g.r[g[which] == 1].mean() - g.r[g[which] == 0].mean())
    return float(d.mean() / d.std(ddof=1))
t = trial_table(HD, "y_")
b1, p1 = perm_within(t, "true"); b3, p3 = perm_within(t, "labhyp")
res["n_subjects"] = int(t["sub"].nunique())
res["P1_true_vs_sham"] = {"b": b1, "p_perm_one_sided": p1, "dz_adj": dz_adj(t, "true")}
res["P3_label_hyp_vs_control"] = {"b": b3, "p_perm_one_sided": p3, "dz_adj": dz_adj(t, "labhyp")}
print(arm, ro, "P1 b=%.4f p=%.4f | P3 b=%.4f p=%.4f  (%ds)" % (b1, p1, b3, p3, time.time() - t0), flush=True)
json.dump(res, open(f"{RES}/{arm}_{ro}.json", "w"), indent=1, default=float)
