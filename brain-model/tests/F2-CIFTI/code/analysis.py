"""F2: preregistered decoding analysis (docs/preregistration.md + docs/deviations.md).

Usage: python -I analysis.py <ds> [--quick]       primary, kill tests, secondaries for one dataset (T1 [+T2, +S3])
       python -I analysis.py site [--quick]       S4 site-ID diagnostic across D3/D4/D5
       python -I analysis.py base <ds> [--quick]  S7 UBM-base
--quick scrambles labels at load time (code smoke test only; no real result is seen).
Builds on P-B fMRI side code/analysis.py (arms, zsub, tangent, folds, sign-flip, Holm).
"""
import io, json, os, sys, time, warnings, hashlib
os.environ["PYTHONWARNINGS"] = "ignore"  # also silences joblib worker processes
from pathlib import Path
import numpy as np, pandas as pd
from joblib import Parallel, delayed
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.compose import ColumnTransformer
from sklearn.decomposition import PCA
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import balanced_accuracy_score
from sklearn.model_selection import GroupKFold
from nilearn.connectome import ConnectivityMeasure
from sklearn.covariance import LedoitWolf

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[1]
FEAT, RES = ROOT / "cache" / "feat", ROOT / "results"
DS = {"ds000009": "D3", "ds001242": "D4", "ds001748": "D5"}
NJOBS = 4
QUICK = "--quick" in sys.argv
SUF = "_quick" if QUICK else ""
C_GRID = [0.001, 0.01, 0.1, 1.0]
K_GRID = [64, 256]
GBM_GRID = [dict(learning_rate=lr, max_leaf_nodes=m) for lr in (0.05, 0.1) for m in (15, 31)]
TRIU = np.triu_indices(20, 1)
FAMILIES = {"HAND": ["static", "corr", "tan"], "PTS": ["pts"], "HAND+PTS": ["static", "corr", "tan", "pts"],
            # D3 deviation: full parcel time series without PCA (LR only)
            "PTSF": ["ptsf"], "HAND+PTSF": ["static", "corr", "tan", "ptsf"]}
LR_ONLY = {"PTSF", "HAND+PTSF"}
T0 = time.time()


def log(*a):
    print(f"[{time.time() - T0:6.0f}s]", *a, flush=True)


# ------------------------------------------------------------------ loading
def load(ds, prefix="", extra_dir=None):
    """prefix '' = T1 native, 'b_' = T2 blocks, 'rs_' = T1 resampled input."""
    files = sorted((FEAT / ds).glob("sub-*.npz"))
    files = [f for f in files if not f.name.endswith(".tmp.npz")]
    parts = []
    for i, f in enumerate(files):
        d = np.load(f)
        mk = "b_meta" if prefix == "b_" else "meta"
        if mk not in d.files or prefix + "ubm_pooled" not in d.files:
            continue
        m = pd.read_json(io.StringIO(str(d[mk])))
        m["sub"], m["g"] = f.stem, i
        p = dict(meta=m)
        for k in ("hand_mean", "hand_sd", "region_ts", "pts", "ubm_pooled", "perm_pooled", "ubm_time", "perm_time"):
            if prefix + k in d.files:
                p[k] = d[prefix + k].astype(np.float32)
        if extra_dir is not None:
            e = np.load(extra_dir / ds / f.name)
            p["base_pooled"] = e["base_pooled"].astype(np.float32)
        parts.append(p)
    keys = [k for k in parts[0] if k != "meta" and all(k in q for q in parts)]
    out = {k: np.concatenate([p[k] for p in parts]) for k in keys}
    out["meta"] = pd.concat([p["meta"] for p in parts], ignore_index=True)
    if QUICK:
        rng = np.random.default_rng(123)
        m = out["meta"]
        for s in m["g"].unique():
            r = np.where(m["g"] == s)[0]
            m.loc[r, "label"] = m["label"].to_numpy()[rng.permutation(r)]
            m.loc[r, "run"] = m["run"].to_numpy()[rng.permutation(r)]
    return out


def zsub(X, g):
    """Per-subject z-score over all that subject's rows (label-free)."""
    X = np.array(X, dtype=np.float32, copy=True)
    for s in np.unique(g):
        r = g == s
        mu, sd = X[r].mean(0), X[r].std(0)
        X[r] = (X[r] - mu) / np.where(sd > 0, sd, 1)
    return X


def corr_feats(ts):
    out = np.empty((len(ts), len(TRIU[0])), np.float32)
    for i, t in enumerate(ts):
        out[i] = np.nan_to_num(np.corrcoef(t.T)[TRIU])
    return out


def outer_folds(g, k=6):
    subs = np.unique(g)
    order = np.random.default_rng(0).permutation(subs)
    fold_of = {s: i % k for i, s in enumerate(order)}
    f = np.array([fold_of[s] for s in g])
    return [(np.where(f != i)[0], np.where(f == i)[0]) for i in range(k)]


class Data:
    """Feature blocks for a set of rows. Fold-dependent blocks: 'tan' (tangent fit on training rows).
    'pts' is always placed last and reduced by a PCA fitted inside the model pipeline."""

    def __init__(self, D, rows, label_col="label"):
        self.m = D["meta"].iloc[rows].reset_index(drop=True)
        self.g = self.m["g"].to_numpy()
        self.y = self.m[label_col].to_numpy()
        self.ts = D["region_ts"][rows].astype(np.float64)
        m = self.m
        self.raw = {"static": np.hstack([D["hand_mean"][rows], D["hand_sd"][rows]]),
                    "corr": corr_feats(self.ts),
                    "pts": D["pts"][rows].reshape(len(rows), -1),
                    "ptsf": D["pts"][rows].reshape(len(rows), -1),
                    "fd": m[["fd_mean", "fd_max"]].to_numpy(np.float32),
                    "gs": m[["gs_mean", "gs_sd"]].to_numpy(np.float32),
                    "pos": m[["k", "start"]].to_numpy(np.float32)}
        for k in ("ubm_pooled", "perm_pooled", "ubm_time", "perm_time", "base_pooled"):
            if k in D:
                self.raw[{"ubm_pooled": "ubm", "perm_pooled": "perm", "ubm_time": "ubmt",
                          "perm_time": "permt", "base_pooled": "base"}[k]] = D[k][rows]
        self._z, self._tan = {}, {}
        self.folds = outer_folds(self.g)

    def block(self, name, z, fold=None, train=None):
        if name == "tan":
            key = (fold, z) if fold is not None else (hashlib.md5(np.asarray(train).tobytes()).hexdigest(), z)
            if key not in self._tan:
                cm = ConnectivityMeasure(kind="tangent", cov_estimator=LedoitWolf(store_precision=False), vectorize=True)
                tr = self.folds[fold][0] if fold is not None else train
                cm.fit([np.asarray(t) for t in self.ts[tr]])
                T = np.asarray(cm.transform([np.asarray(t) for t in self.ts]), dtype=np.float32)
                self._tan[key] = zsub(T, self.g) if z else T
            return self._tan[key]
        if not z:
            return self.raw[name]
        if name not in self._z:
            self._z[name] = zsub(self.raw[name], self.g)
        return self._z[name]

    def X(self, blocks, z, fold=None, train=None):
        blocks = sorted(blocks, key=lambda b: b == "pts")  # pts last
        mats = [self.block(b, z, fold, train) for b in blocks]
        X = np.hstack(mats).astype(np.float32)
        npts = mats[-1].shape[1] if blocks[-1] == "pts" else 0
        return X, npts


# ------------------------------------------------------------------ models
class CappedPCA(PCA):
    """PCA whose size is capped at fit time by the number of training rows (tiny few-label folds)."""
    def fit_transform(self, X, y=None):
        self.n_components = int(min(self.n_components, X.shape[0] - 1, X.shape[1]))
        return super().fit_transform(X, y)

    def fit(self, X, y=None):
        self.fit_transform(X, y)
        return self


def make(clf, p, npts, nfeat):
    steps = []
    if npts:
        k = int(min(p.get("k", 64), p.get("kmax", 10 ** 9)))
        steps.append(ColumnTransformer([("pca", CappedPCA(k, svd_solver="randomized", random_state=0),
                                         np.arange(nfeat - npts, nfeat))], remainder="passthrough"))
    if clf == "LR":
        steps += [StandardScaler(), LogisticRegression(C=p["C"], max_iter=3000)]
    else:
        steps.append(HistGradientBoostingClassifier(max_iter=300, early_stopping=True, validation_fraction=0.1,
                                                    random_state=0, learning_rate=p["learning_rate"],
                                                    max_leaf_nodes=p["max_leaf_nodes"]))
    return make_pipeline(*steps)


def grid(clf, npts):
    if clf == "LR":
        return [dict(C=c, k=k) for c in C_GRID for k in (K_GRID if npts else [0])]
    return [dict(p, k=64) for p in GBM_GRID]


def tune(clf, X, y, g, npts):
    best, best_s = None, -1
    for p in grid(clf, npts):
        s = []
        for a, b in GroupKFold(3).split(X, y, g):
            s.append(balanced_accuracy_score(y[b], make(clf, p, npts, X.shape[1]).fit(X[a], y[a]).predict(X[b])))
        if np.mean(s) > best_s:
            best, best_s = p, np.mean(s)
    return best


def per_sub_ba(y, yhat, g):
    return {int(s): balanced_accuracy_score(y[g == s], yhat[g == s]) for s in np.unique(g)}


def run_fold(A, blocks, clf, z, i, params=None, sel=None, y=None):
    y = A.y if y is None else y
    tr, te = A.folds[i]
    X, npts = A.X(blocks, z, fold=i)
    if sel is not None:
        tr, te = tr[sel[tr]], te[sel[te]]
    p = params if params is not None else tune(clf, X[tr], y[tr], A.g[tr], npts)
    yhat = make(clf, p, npts, X.shape[1]).fit(X[tr], y[tr]).predict(X[te])
    return per_sub_ba(y[te], yhat, A.g[te]), p


def cv(A, blocks, clf, z, params=None, sel=None):
    # tangent blocks are computed in the parent so workers share them
    if "tan" in blocks:
        for i in range(len(A.folds)):
            A.block("tan", z, fold=i)
    res = Parallel(NJOBS)(delayed(run_fold)(A, blocks, clf, z, i, None if params is None else params[i], sel)
                          for i in range(len(A.folds)))
    ba = {}
    for r, _ in res:
        ba.update(r)
    return pd.Series(ba).sort_index(), [p for _, p in res]


def signflip(d, n=10000, seed=0, two_sided=False):
    d = np.asarray(d, float)
    null = (np.random.default_rng(seed).choice([-1, 1], size=(n, len(d))) * d).mean(1)
    obs = d.mean()
    if two_sided:
        return float((np.sum(np.abs(null) >= abs(obs)) + 1) / (n + 1))
    return float((np.sum(null >= obs) + 1) / (n + 1))


def holm(ps):
    order = np.argsort(ps)
    adj, m, run = np.empty(len(ps)), len(ps), 0
    for r, i in enumerate(order):
        run = max(run, (m - r) * ps[i]); adj[i] = min(1, run)
    return adj.tolist()


def name(fam, z, clf, add=None):
    zz = "z" if z else ""
    base = "+".join(f"{f}{zz}" for f in fam.split("+"))
    return (f"{add}{zz}+" if add else "") + base + f"|{clf}"


# ------------------------------------------------------------------ shuffled-label null
def _null_fold(A, blocks, clf, z, i, p, ys_list):
    """Fit the label-free transforms (PCA, scaler) once per fold, then refit the classifier per rep."""
    tr, te = A.folds[i]
    X, npts = A.X(blocks, z, fold=i)
    model = make(clf, p, npts, X.shape[1])
    pre = model[:-1]
    Xtr = pre.fit(X[tr]).transform(X[tr]) if len(model) > 1 else X[tr]
    Xte = pre.transform(X[te]) if len(model) > 1 else X[te]
    out = []
    for ys in ys_list:
        est = model[-1].__class__(**model[-1].get_params())
        yhat = est.fit(Xtr, ys[tr]).predict(Xte)
        out.append(per_sub_ba(ys[te], yhat, A.g[te]))
    return out


def shuffled_null(A, combo_blocks, base_blocks, clf, z, p_combo, p_base, reps):
    ys_list = []
    for rep in range(reps):
        rng = np.random.default_rng(rep)
        ys = A.y.copy()
        for s in np.unique(A.g):
            r = np.where(A.g == s)[0]
            ys[r] = ys[rng.permutation(r)]
        ys_list.append(ys)
    for b in (combo_blocks, base_blocks):
        if "tan" in b:
            for i in range(6):
                A.block("tan", z, fold=i)
    chunks = [ys_list[j:j + 50] for j in range(0, reps, 50)]
    res = {}
    for nm, blocks, P in (("combo", combo_blocks, p_combo), ("base", base_blocks, p_base)):
        jobs = [(i, c) for i in range(6) for c in range(len(chunks))]
        outs = Parallel(NJOBS)(delayed(_null_fold)(A, blocks, clf, z, i, P[i], chunks[c]) for i, c in jobs)
        per_rep = [dict() for _ in range(reps)]
        for (i, c), o in zip(jobs, outs):
            for j, d in enumerate(o):
                per_rep[c * 50 + j].update(d)
        res[nm] = [np.mean(list(d.values())) for d in per_rep]
        log(f"null {nm} done")
    return np.array(res["combo"]) - np.array(res["base"])


# ------------------------------------------------------------------ main analysis per dataset
def select_and_compare(A, out, per_sub, params, tag, families=FAMILIES, null_reps=None):
    """Runs every baseline family x z x clf, picks best-HAND, runs UBM/PERM combos. Returns primary dict."""
    def arm(nm, blocks, clf, z, **kw):
        if nm in per_sub:
            return per_sub[nm]
        ba, p = cv(A, blocks, clf, z, **kw)
        per_sub[nm], params[nm] = ba, p
        out["arms"][nm] = float(ba.mean())
        log(f"[{tag}] {nm}: {ba.mean():.4f}")
        return ba

    for clf in ("LR", "GBM"):
        for z in (False, True):
            for fam, blocks in families.items():
                if clf == "GBM" and fam in LR_ONLY:
                    continue
                arm(name(fam, z, clf), blocks, clf, z)
            for u in (["ubm"], ["perm"]):
                if u[0] in A.raw:
                    arm(name(u[0].upper(), z, clf), u, clf, z)
    base_names = [name(f, z, c) for f in families for z in (False, True) for c in ("LR", "GBM")
                  if not (c == "GBM" and f in LR_ONLY)]
    best = max(base_names, key=lambda k: out["arms"][k])
    fam = best.split("|")[0].replace("z", "")
    bz, bclf = best.split("|")[0].endswith("z"), best.split("|")[1]
    bblocks = families[fam]
    combo, permc = name(fam, bz, bclf, "UBM"), name(fam, bz, bclf, "PERM")
    arm(combo, bblocks + ["ubm"], bclf, bz)
    arm(permc, bblocks + ["perm"], bclf, bz)
    # classifier-flip lesson: the same comparison with the other classifier
    oclf = "GBM" if bclf == "LR" else "LR"
    if fam in LR_ONLY:  # no GBM for full time series: other-classifier check uses the PCA version
        ofam, oblocks = fam.replace("PTSF", "PTS"), families[fam.replace("PTSF", "PTS")]
    else:
        ofam, oblocks = fam, bblocks
    arm(name(ofam, bz, oclf), oblocks, oclf, bz)
    arm(name(ofam, bz, oclf, "UBM"), oblocks + ["ubm"], oclf, bz)
    d = per_sub[combo] - per_sub[best]
    dperm = per_sub[combo] - per_sub[permc]
    dflip = per_sub[name(ofam, bz, oclf, "UBM")] - per_sub[name(ofam, bz, oclf)]
    prim = {"best_hand": best, "best_hand_ba": out["arms"][best], "combo": combo, "combo_ba": out["arms"][combo],
            "perm_combo": permc, "perm_combo_ba": out["arms"][permc], "delta": float(d.mean()),
            "delta_sd": float(d.std(ddof=1)), "frac_sub_positive": float((d > 0).mean()), "p_signflip": signflip(d),
            "delta_vs_perm": float(dperm.mean()), "p_vs_perm": signflip(dperm),
            "ceiling": bool(out["arms"][best] >= 0.98), "n_subjects": int(len(d)),
            "other_clf": {"clf": oclf, "base": name(ofam, bz, oclf), "base_ba": out["arms"][name(ofam, bz, oclf)],
                          "combo_ba": out["arms"][name(ofam, bz, oclf, "UBM")], "delta": float(dflip.mean()),
                          "p_signflip": signflip(dflip)},
            "_fam": fam, "_z": bz, "_clf": bclf}
    if null_reps:
        reps = null_reps if bclf == "LR" else min(null_reps, 200)
        null = shuffled_null(A, bblocks + ["ubm"], bblocks, bclf, bz, params[combo], params[best], reps)
        prim.update(null_delta_mean=float(null.mean()), null_delta_sd=float(null.std()), null_reps=reps,
                    p_shuffled_null=float((np.sum(null >= prim["delta"]) + 1) / (reps + 1)))
    return prim


def analyse(ds):
    D = load(ds)
    rows = np.where(D["meta"]["kind"] == "task")[0]
    A = Data(D, rows)
    out = {"dataset": ds, "n_subjects": int(len(np.unique(A.g))), "n_windows": int(len(A.y)),
           "class_counts": A.m["label"].value_counts().to_dict(), "arms": {}}
    per_sub, params = {}, {}

    def arm(nm, blocks, clf, z, **kw):
        if nm in per_sub:
            return per_sub[nm]
        ba, p = cv(A, blocks, clf, z, **kw)
        per_sub[nm], params[nm] = ba, p
        out["arms"][nm] = float(ba.mean())
        log(f"[{ds}] {nm}: {ba.mean():.4f}")
        return ba

    prim = select_and_compare(A, out, per_sub, params, ds, null_reps=100 if QUICK else 1000)
    out["primary"] = prim
    fam, bz, bclf = prim["_fam"], prim["_z"], prim["_clf"]
    bblocks, best, combo = FAMILIES[fam], prim["best_hand"], prim["combo"]
    d = per_sub[combo] - per_sub[best]
    json.dump(out, open(RES / f"analysis_{ds}{SUF}.json", "w"), indent=1, default=str)

    # ---------------- kill tests
    kill = {}
    for nm, cols in (("FD_only", ["fd"]), ("GS_only", ["gs"]), ("POS_only", ["pos"])):
        kill[nm] = {clf: float(cv(A, cols, clf, False)[0].mean()) for clf in ("LR", "GBM")}
        log(f"[{ds}] kill {nm}: {kill[nm]}")
    for nm, cols in (("vs_B+FD", ["fd"]), ("vs_B+GS", ["gs"]), ("vs_B+POS", ["pos"]), ("vs_B+ALL", ["fd", "gs", "pos"])):
        bh, _ = cv(A, bblocks + cols, bclf, bz)
        bc, _ = cv(A, bblocks + cols + ["ubm"], bclf, bz)
        dd = bc - bh
        kill[nm] = {"base_nuis_ba": float(bh.mean()), "combo_nuis_ba": float(bc.mean()), "delta": float(dd.mean()),
                    "p_signflip": signflip(dd)}
        log(f"[{ds}] kill {nm}: {dd.mean():+.4f} p={signflip(dd):.4f}")
    fdm = A.m["fd_mean"].to_numpy()
    thr = 0.2 if (fdm <= 0.2).mean() >= 0.5 else float(np.median(fdm))
    sel = fdm <= thr
    bh, _ = cv(A, bblocks, bclf, bz, sel=sel)
    bc, _ = cv(A, bblocks + ["ubm"], bclf, bz, sel=sel)
    common = bh.index.intersection(bc.index)
    dd = bc[common] - bh[common]
    kill["FD_gate"] = {"threshold_mm": thr, "windows_kept": int(sel.sum()), "of": int(len(sel)),
                       "base_ba": float(bh.mean()), "combo_ba": float(bc.mean()), "delta": float(dd.mean()),
                       "p_signflip": signflip(dd)}
    top = d.sort_values(ascending=False).index[: max(1, round(0.1 * len(d)))]
    kill["drop_top10pct"] = {"dropped": int(len(top)), "delta_rest": float(d.drop(top).mean())}
    # K6: UBM over HAND+PTS (best normalisation/classifier within that family)
    hp = {n: out["arms"][n] for n in [name("HAND+PTS", z, c) for z in (False, True) for c in ("LR", "GBM")]
          + [name("HAND+PTSF", z, "LR") for z in (False, True)]}
    hpb = max(hp, key=hp.get)
    hfam = hpb.split("|")[0].replace("z", "")
    hz, hclf = hpb.split("|")[0].endswith("z"), hpb.split("|")[1]
    hc = arm(name(hfam, hz, hclf, "UBM"), FAMILIES[hfam] + ["ubm"], hclf, hz)
    hcp = arm(name(hfam, hz, hclf, "PERM"), FAMILIES[hfam] + ["perm"], hclf, hz)
    d6 = hc - per_sub[hpb]
    kill["K6_vs_HAND+PTS"] = {"base": hpb, "base_ba": hp[hpb], "combo_ba": float(hc.mean()), "delta": float(d6.mean()),
                              "p_signflip": signflip(d6), "perm_combo_ba": float(hcp.mean()),
                              "delta_vs_perm": float((hc - hcp).mean())}
    log(f"[{ds}] K6: {d6.mean():+.4f} p={signflip(d6):.4f}")
    out["kill"] = kill
    json.dump(out, open(RES / f"analysis_{ds}{SUF}.json", "w"), indent=1, default=str)

    # ---------------- secondary
    sec = {}
    ubms = {k: out["arms"][k] for k in (name("UBM", z, c) for z in (False, True) for c in ("LR", "GBM"))}
    bu = max(ubms, key=ubms.get)
    du = per_sub[bu] - per_sub[best]
    sec["S1_UBM_alone_vs_bestHAND"] = {"best_ubm": bu, "ubm_ba": ubms[bu], "best_hand_ba": out["arms"][best],
                                        "delta": float(du.mean()), "p_two_sided": signflip(du, two_sided=True)}
    # UBM time tokens (LR C=0.1, PCA 64 if PTS)
    fixed = [dict(C=0.1, k=64)] * 6
    bt, _ = cv(A, bblocks + ["ubmt"], "LR", True, params=fixed)
    bp, _ = cv(A, bblocks + ["permt"], "LR", True, params=fixed)
    bh, _ = cv(A, bblocks, "LR", True, params=fixed)
    sec["UBMt_LR_C0.1"] = {"base_z": float(bh.mean()), "UBMt+base_z": float(bt.mean()), "PERMt+base_z": float(bp.mean()),
                           "delta": float((bt - bh).mean()), "p_signflip": signflip(bt - bh)}
    log(f"[{ds}] UBMt: {sec['UBMt_LR_C0.1']}")
    sec["S2_few_labels"] = few_labels(A, bblocks)
    sec["S5_run_identity"] = run_identity(D, ds)
    if ds == "ds001242":
        sec["T2_within_run"] = t2(ds)
    if ds == "ds000009":
        sec["S3_native_vs_resampled"] = resampled(ds, prim, per_sub, out)
    out["secondary"] = sec
    out["per_subject"] = {k: v.round(4).to_dict() for k, v in per_sub.items()}
    out["params"] = {k: [str(p) for p in v] for k, v in params.items()}
    out["runtime_s"] = time.time() - T0
    json.dump(out, open(RES / f"analysis_{ds}{SUF}.json", "w"), indent=1, default=str)
    return out


def _few(A, blocks, tr, te):
    X, npts = A.X(blocks, True, train=tr)
    p = dict(C=0.1, k=64, kmax=len(tr) - 1)
    yhat = make("LR", p, npts, X.shape[1]).fit(X[tr], A.y[tr]).predict(X[te])
    return float(np.mean(list(per_sub_ba(A.y[te], yhat, A.g[te]).values())))


def few_labels(A, bblocks):
    res = {}
    rng = np.random.default_rng(0)
    for N in (2, 4, 8):
        jobs = []
        for tr, te in A.folds:
            subs = np.unique(A.g[tr])
            for _ in range(5 if QUICK else 20):
                pick = rng.choice(subs, min(N, len(subs)), replace=False)
                jobs.append((tr[np.isin(A.g[tr], pick)], te))
        r = {}
        arms = {"HANDz": FAMILIES["HAND"], "PTSz": ["pts"], "UBMz": ["ubm"], "UBMz+Bz": bblocks + ["ubm"],
                "PERMz+Bz": bblocks + ["perm"], "Bz": bblocks}
        for nm, blocks in arms.items():
            if "tan" in blocks:  # tangent per training subset
                for tr, _ in jobs:
                    A.block("tan", True, train=tr)
            r[nm] = float(np.mean(Parallel(NJOBS)(delayed(_few)(A, blocks, a, b) for a, b in jobs)))
        res[f"N={N}"] = r
        log(f"few-labels N={N}: {r}")
    return res


def run_identity(D, ds):
    pairs = {"ds000009": [("task-emotionalregulation_run-1", "task-emotionalregulation_run-2"),
                          ("task-stopsignal_run-1", "task-stopsignal_run-2")],
             "ds001242": [("task-spatialdetection_run-01", "task-spatialdetection_run-05")]}.get(ds, [])
    res = {}
    for a, b in pairs:
        rows = np.where((D["meta"]["kind"] == "task") & D["meta"]["run"].isin([a, b]))[0]
        A = Data(D, rows, label_col="run")
        r = {}
        for nm, blocks in (("HANDz", FAMILIES["HAND"]), ("PTSz", ["pts"]), ("UBMz", ["ubm"]), ("PERMz", ["perm"])):
            ba, _ = cv(A, blocks, "LR", True, params=[dict(C=0.1, k=64)] * 6)
            r[nm] = float(ba.mean())
        res[f"{a} vs {b}"] = r
        log(f"[{ds}] run-identity {a} vs {b}: {r}")
    return res


def t2(ds):
    D = load(ds, prefix="b_")
    A = Data(D, np.arange(len(D["meta"])))
    out = {"n_subjects": int(len(np.unique(A.g))), "n_windows": int(len(A.y)),
           "class_counts": A.m["label"].value_counts().to_dict(), "arms": {}}
    per_sub, params = {}, {}
    prim = select_and_compare(A, out, per_sub, params, ds + "-T2")
    out["primary"] = prim
    out["per_subject"] = {k: v.round(4).to_dict() for k, v in per_sub.items()}
    return out


def resampled(ds, prim, per_sub_native, out_native):
    D = load(ds, prefix="rs_")
    A = Data(D, np.where(D["meta"]["kind"] == "task")[0])
    fam, bz, bclf = prim["_fam"], prim["_z"], prim["_clf"]
    bblocks = FAMILIES[fam]
    r = {}
    bh, _ = cv(A, bblocks, bclf, bz)
    bc, _ = cv(A, bblocks + ["ubm"], bclf, bz)
    bu = prim_best_ubm = max((name("UBM", z, c) for z in (False, True) for c in ("LR", "GBM")),
                             key=lambda k: out_native["arms"][k])
    uz, uclf = bu.split("|")[0].endswith("z"), bu.split("|")[1]
    ua, _ = cv(A, ["ubm"], uclf, uz)
    dn = per_sub_native[bu] - ua
    r = {"best_hand_family": prim["best_hand"], "resampled_base_ba": float(bh.mean()),
         "resampled_combo_ba": float(bc.mean()), "resampled_delta": float((bc - bh).mean()),
         "resampled_p_signflip": signflip(bc - bh), "native_delta": prim["delta"],
         "ubm_alone_arm": bu, "ubm_alone_native": out_native["arms"][bu], "ubm_alone_resampled": float(ua.mean()),
         "ubm_native_minus_resampled": float(dn.mean()), "p_two_sided": signflip(dn, two_sided=True)}
    log(f"[{ds}] S3 resampled: {r}")
    return r


# ------------------------------------------------------------------ S4 site-ID and S7 base
def site():
    parts, per_ds = [], {}
    for j, ds in enumerate(DS):
        D = load(ds)
        rows = np.where(D["meta"]["kind"] == "task")[0]
        per_ds[ds] = (D, rows)
    nmin = min(len(r) for _, r in per_ds.values())
    rng = np.random.default_rng(0)
    X = {k: [] for k in ("UBM", "PERM", "HAND", "PTS")}
    lab, grp = [], []
    for j, (ds, (D, rows)) in enumerate(per_ds.items()):
        # subsample whole subjects to the smallest dataset's window count (balanced site classes)
        subs = rng.permutation(np.unique(D["meta"]["g"].to_numpy()[rows]))
        keep = []
        for s in subs:
            rs = rows[D["meta"]["g"].to_numpy()[rows] == s]
            if len(keep) + len(rs) > nmin:
                break
            keep += list(rs)
        keep = np.array(keep)
        X["UBM"].append(D["ubm_pooled"][keep]); X["PERM"].append(D["perm_pooled"][keep])
        X["HAND"].append(np.hstack([D["hand_mean"][keep], D["hand_sd"][keep], corr_feats(D["region_ts"][keep].astype(np.float64))]))
        X["PTS"].append(D["pts"][keep].reshape(len(keep), -1))
        lab += [j] * len(keep); grp += list(1000 * j + D["meta"]["g"].to_numpy()[keep])
    lab, grp = np.array(lab), np.array(grp)
    if QUICK:
        lab = lab[np.random.default_rng(1).permutation(len(lab))]
    res = {"windows_per_site": int(nmin)}
    for k, mats in X.items():
        M = np.vstack(mats).astype(np.float32)
        s = []
        for a, b in GroupKFold(6).split(M, lab, grp):
            mdl = make("LR", dict(C=0.1, k=64), M.shape[1] if k == "PTS" else 0, M.shape[1])
            s.append(balanced_accuracy_score(lab[b], mdl.fit(M[a], lab[a]).predict(M[b])))
        res[k] = float(np.mean(s))
        log(f"site-ID {k}: {res[k]:.3f}")
    json.dump(res, open(RES / f"site_id{SUF}.json", "w"), indent=1)


def base(ds):
    D = load(ds, extra_dir=ROOT / "cache" / "feat_base")
    A = Data(D, np.where(D["meta"]["kind"] == "task")[0])
    prim = json.load(open(RES / f"analysis_{ds}{SUF}.json"))["primary"]
    fam, bz, bclf = prim["_fam"], prim["_z"], prim["_clf"]
    bblocks = FAMILIES[fam]
    bh, _ = cv(A, bblocks, bclf, bz)
    bc, _ = cv(A, bblocks + ["base"], bclf, bz)
    bs, _ = cv(A, bblocks + ["ubm"], bclf, bz)
    ua, _ = cv(A, ["base"], bclf, bz)
    d = bc - bh
    res = {"best_hand": prim["best_hand"], "base_ba": float(bh.mean()), "UBMbase+B": float(bc.mean()),
           "UBMsmall+B": float(bs.mean()), "UBMbase_alone": float(ua.mean()), "delta_base": float(d.mean()),
           "p_signflip": signflip(d), "delta_small_same_run": float((bs - bh).mean()),
           "base_minus_small_combo": float((bc - bs).mean()), "p_base_vs_small_two_sided": signflip(bc - bs, two_sided=True)}
    log(f"[{ds}] S7 base: {res}")
    json.dump(res, open(RES / f"base_{ds}{SUF}.json", "w"), indent=1)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if args[0] == "site":
        site()
    elif args[0] == "base":
        base(args[1])
    else:
        analyse(args[0])
