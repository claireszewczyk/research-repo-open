"""P-B fMRI side: preregistered decoding analysis (docs/03_preregistration.md + deviations).

Usage: python -I analysis.py [--quick]   (writes results/*.json, results/*.csv)
"""
import io, json, sys, time, warnings
from pathlib import Path
import numpy as np, pandas as pd
from joblib import Parallel, delayed
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import balanced_accuracy_score
from sklearn.model_selection import GroupKFold
from nilearn.connectome import ConnectivityMeasure
from sklearn.covariance import LedoitWolf

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[1]
FEAT, RES = ROOT / "cache" / "feat", ROOT / "results"
DS = {"ds002790": "D1 PIOP2", "ds002785": "D2 PIOP1"}
N_SUB, NJOBS = 36, 4
QUICK = "--quick" in sys.argv
C_GRID = [0.001, 0.01, 0.1, 1.0]
GBM_GRID = [dict(learning_rate=lr, max_leaf_nodes=m) for lr in (0.05, 0.1) for m in (15, 31)]
TRIU = np.triu_indices(20, 1)


# ------------------------------------------------------------------ loading
def load(ds):
    log = pd.read_csv(RES / f"extract_log_{ds}.tsv", sep="\t", header=None, names=["sub", "msg", "t"])
    subs = [s for s in log["sub"] if (FEAT / ds / f"{s}.npz").exists()]
    subs = list(dict.fromkeys(subs))[:N_SUB]
    parts = []
    for i, s in enumerate(subs):
        d = np.load(FEAT / ds / f"{s}.npz")
        m = pd.read_json(io.StringIO(str(d["meta"])))
        m["sub"], m["g"] = s, i
        parts.append(dict(meta=m, **{k: d[k].astype(np.float32) for k in d.files if k != "meta"}))
    out = {k: np.concatenate([p[k] for p in parts]) for k in parts[0] if k != "meta"}
    out["meta"] = pd.concat([p["meta"] for p in parts], ignore_index=True)
    if QUICK:  # code smoke test only: labels scrambled so no real result is seen
        rng = np.random.default_rng(123)
        for kind in ("task", "block"):
            r = np.where(out["meta"]["kind"] == kind)[0]
            out["meta"].loc[r, "label"] = out["meta"]["label"].to_numpy()[rng.permutation(r)]
    return out


def zsub(X, g):
    """Per-subject z-score over all of that subject's rows (label-free)."""
    X = X.copy()
    for s in np.unique(g):
        r = g == s
        mu, sd = X[r].mean(0), X[r].std(0)
        X[r] = (X[r] - mu) / np.where(sd > 0, sd, 1)
    return X


def corr_feats(ts):
    out = np.empty((len(ts), len(TRIU[0])), np.float32)
    for i, t in enumerate(ts):
        c = np.corrcoef(t.T)
        out[i] = np.nan_to_num(c[TRIU])
    return out


class Arms:
    """Builds every arm's feature matrix for a set of rows; the tangent-space part is
    fit on the training rows of each fold only."""

    def __init__(self, D, rows):
        self.m = D["meta"].iloc[rows].reset_index(drop=True)
        self.g = self.m["g"].to_numpy()
        self.static = np.hstack([D["hand_mean"][rows], D["hand_sd"][rows]])
        self.ts = D["region_ts"][rows].astype(np.float64)
        self.corr = corr_feats(self.ts)
        self.emb = {k: D[k][rows] for k in ("ubm_pooled", "perm_pooled", "ubm_time", "perm_time")}
        m = self.m
        self.nuis = {"fd": m[["fd_mean", "fd_max"]].to_numpy(np.float32),
                     "gs": m[["gs_mean", "gs_sd"]].to_numpy(np.float32),
                     "pos": m[["k", "start"]].to_numpy(np.float32)}

    def tangent(self, train):
        cm = ConnectivityMeasure(kind="tangent", cov_estimator=LedoitWolf(store_precision=False), vectorize=True)
        cm.fit([np.asarray(t) for t in self.ts[train]])
        return cm.transform([np.asarray(t) for t in self.ts]).astype(np.float32)

    def build(self, arm, train, z, nuis=()):
        """arm in {HAND, UBM, PERM, UBM+HAND, PERM+HAND, UBMt+HAND, PERMt+HAND, NUIS}."""
        blocks = []
        if "HAND" in arm:
            blocks += [self.static, self.corr, self.tangent(train)]
        if arm.startswith("UBMt"):
            blocks.append(self.emb["ubm_time"])
        elif arm.startswith("PERMt"):
            blocks.append(self.emb["perm_time"])
        elif arm.startswith("UBM"):
            blocks.append(self.emb["ubm_pooled"])
        elif arm.startswith("PERM"):
            blocks.append(self.emb["perm_pooled"])
        blocks += [self.nuis[n] for n in nuis]
        X = np.hstack(blocks).astype(np.float32)
        return zsub(X, self.g) if z else X


# ------------------------------------------------------------------ models
def make(clf, p):
    if clf == "LR":
        return make_pipeline(StandardScaler(), LogisticRegression(C=p, max_iter=2000))
    return HistGradientBoostingClassifier(max_iter=300, early_stopping=True, validation_fraction=0.1,
                                          random_state=0, **p)


def grid(clf):
    return C_GRID if clf == "LR" else GBM_GRID


def tune(clf, X, y, g):
    gk = GroupKFold(3)
    best, best_s = None, -1
    for p in grid(clf):
        s = []
        for a, b in gk.split(X, y, g):
            s.append(balanced_accuracy_score(y[b], make(clf, p).fit(X[a], y[a]).predict(X[b])))
        if np.mean(s) > best_s:
            best, best_s = p, np.mean(s)
    return best


def per_sub_ba(y, yhat, g):
    return {int(s): balanced_accuracy_score(y[g == s], yhat[g == s]) for s in np.unique(g)}


def outer_folds(g, k=6):
    subs = np.unique(g)
    rng = np.random.default_rng(0)
    order = rng.permutation(subs)
    fold_of = {s: i % k for i, s in enumerate(order)}
    f = np.array([fold_of[s] for s in g])
    return [(np.where(f != i)[0], np.where(f == i)[0]) for i in range(k)]


def run_fold(A, y, arm, clf, z, tr, te, nuis=(), params=None, sel=None):
    X = A.build(arm, tr, z, nuis)
    if sel is not None:  # row subset (e.g. FD gate): restrict both sides
        tr, te = tr[sel[tr]], te[sel[te]]
    p = params if params is not None else tune(clf, X[tr], y[tr], A.g[tr])
    yhat = make(clf, p).fit(X[tr], y[tr]).predict(X[te])
    return per_sub_ba(y[te], yhat, A.g[te]), p


def cv(A, y, arm, clf, z, nuis=(), params=None, sel=None):
    folds = outer_folds(A.g)
    res = Parallel(NJOBS)(delayed(run_fold)(A, y, arm, clf, z, tr, te, nuis,
                                            None if params is None else params[i], sel)
                          for i, (tr, te) in enumerate(folds))
    ba = {}
    for r, _ in res:
        ba.update(r)
    return pd.Series(ba).sort_index(), [p for _, p in res]


def signflip(d, n=10000, seed=0, two_sided=False):
    d = np.asarray(d, float)
    rng = np.random.default_rng(seed)
    null = (rng.choice([-1, 1], size=(n, len(d))) * d).mean(1)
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


# ------------------------------------------------------------------ main analysis per dataset
def analyse(ds):
    t0 = time.time()
    D = load(ds)
    meta = D["meta"]
    task_rows = np.where(meta["kind"] == "task")[0]
    A = Arms(D, task_rows)
    y = A.m["label"].to_numpy()
    out = {"dataset": ds, "n_subjects": int(len(np.unique(A.g))), "n_windows": int(len(y)),
           "class_counts": A.m["label"].value_counts().to_dict(), "arms": {}}
    per_sub, params = {}, {}

    def arm_run(name, arm, clf, z, **kw):
        ba, p = cv(A, y, arm, clf, z, **kw)
        per_sub[name], params[name] = ba, p
        out["arms"][name] = float(ba.mean())
        print(f"[{ds}] {name}: {ba.mean():.4f}  ({time.time() - t0:.0f}s)", flush=True)
        return ba

    # all arms x both classifiers
    for clf in ("LR", "GBM"):
        for z in (False, True):
            zz = "z" if z else ""
            for arm in ("HAND", "UBM", "PERM", "UBM+HAND", "PERM+HAND"):
                arm_run(f"{arm.replace('UBM', 'UBM' + zz).replace('PERM', 'PERM' + zz).replace('HAND', 'HAND' + zz)}|{clf}",
                        arm, clf, z)
    hands = {k: v for k, v in out["arms"].items() if k.split("|")[0] in ("HAND", "HANDz")}
    best = max(hands, key=hands.get)
    bz = best.startswith("HANDz")
    bclf = best.split("|")[1]
    zz = "z" if bz else ""
    combo, permc = f"UBM{zz}+HAND{zz}|{bclf}", f"PERM{zz}+HAND{zz}|{bclf}"
    d = per_sub[combo] - per_sub[best]
    dperm = per_sub[combo] - per_sub[permc]
    prim = {"best_hand": best, "best_hand_ba": out["arms"][best], "combo": combo, "combo_ba": out["arms"][combo],
            "perm_combo": permc, "perm_combo_ba": out["arms"][permc],
            "delta": float(d.mean()), "delta_sd": float(d.std(ddof=1)), "frac_sub_positive": float((d > 0).mean()),
            "p_signflip": signflip(d), "delta_vs_perm": float(dperm.mean()), "p_vs_perm": signflip(dperm),
            "ceiling": bool(out["arms"][best] >= 0.98)}
    # shuffled-label null (200 reps), fixed hyperparameters from the real-label folds
    nrep = 20 if QUICK else 200
    null = []
    for rep in range(nrep):
        rng = np.random.default_rng(rep)
        ys = y.copy()
        for s in np.unique(A.g):
            r = np.where(A.g == s)[0]
            ys[r] = ys[rng.permutation(r)]
        dd = []
        for arm, name in (("UBM+HAND", combo), ("HAND", best)):
            ba, _ = cv_y(A, ys, arm, bclf, bz, params[name])
            dd.append(ba)
        null.append(float((dd[0] - dd[1]).mean()))
        if rep % 20 == 0:
            print(f"[{ds}] null rep {rep}: {null[-1]:+.4f} ({time.time() - t0:.0f}s)", flush=True)
    prim["null_delta_mean"], prim["null_delta_sd"] = float(np.mean(null)), float(np.std(null))
    prim["p_shuffled_null"] = float((np.sum(np.array(null) >= prim["delta"]) + 1) / (len(null) + 1))
    prim["null_reps"] = len(null)
    out["primary"] = prim

    # ---------------- kill tests
    kill = {}
    for nm, cols in (("FD_only", ("fd",)), ("GS_only", ("gs",)), ("POS_only", ("pos",))):
        r = {}
        for clf in ("LR", "GBM"):
            ba, _ = cv(A, y, "NUIS", clf, False, nuis=cols)
            r[clf] = float(ba.mean())
        kill[nm] = r
    for nm, cols in (("vs_HAND+FD", ("fd",)), ("vs_HAND+GS", ("gs",)), ("vs_HAND+POS", ("pos",)),
                     ("vs_HAND+ALL", ("fd", "gs", "pos"))):
        bh, _ = cv(A, y, "HAND", bclf, bz, nuis=cols)
        bc, _ = cv(A, y, "UBM+HAND", bclf, bz, nuis=cols)
        dd = bc - bh
        kill[nm] = {"hand_nuis_ba": float(bh.mean()), "combo_nuis_ba": float(bc.mean()), "delta": float(dd.mean()),
                    "p_signflip": signflip(dd)}
        print(f"[{ds}] kill {nm}: {dd.mean():+.4f} p={signflip(dd):.4f}", flush=True)
    sel = A.m["fd_mean"].to_numpy() <= 0.2
    bh, _ = cv(A, y, "HAND", bclf, bz, sel=sel)
    bc, _ = cv(A, y, "UBM+HAND", bclf, bz, sel=sel)
    common = bh.index.intersection(bc.index)
    dd = bc[common] - bh[common]
    kill["FD_gate_0.2"] = {"windows_kept": int(sel.sum()), "of": int(len(sel)), "hand_ba": float(bh.mean()),
                           "combo_ba": float(bc.mean()), "delta": float(dd.mean()), "p_signflip": signflip(dd)}
    top = d.sort_values(ascending=False).index[: max(1, round(0.1 * len(d)))]
    kill["drop_top10pct"] = {"dropped": len(top), "delta_rest": float(d.drop(top).mean())}
    out["kill"] = kill

    # ---------------- secondary
    sec = {}
    ubms = {k: v for k, v in out["arms"].items() if k.split("|")[0] in ("UBM", "UBMz")}
    bu = max(ubms, key=ubms.get)
    du = per_sub[bu] - per_sub[best]
    sec["S1_UBM_alone_vs_HAND"] = {"best_ubm": bu, "ubm_ba": ubms[bu], "best_hand_ba": out["arms"][best],
                                   "delta": float(du.mean()), "p_two_sided": signflip(du, two_sided=True)}
    bt, _ = cv(A, y, "UBMt+HAND", "LR", True, params=[0.1] * 6)
    bp, _ = cv(A, y, "PERMt+HAND", "LR", True, params=[0.1] * 6)
    bh, _ = cv(A, y, "HAND", "LR", True, params=[0.1] * 6)
    sec["UBM_time_readout_LR_C0.1"] = {"HANDz": float(bh.mean()), "UBMt+HANDz": float(bt.mean()),
                                       "PERMt+HANDz": float(bp.mean()), "delta": float((bt - bh).mean()),
                                       "p_signflip": signflip(bt - bh)}
    sec["S2_few_labels"] = few_labels(A, y)
    blk = np.where(meta["kind"] == "block")[0]
    sec["S4_within_run_blocks"] = blocks_test(D, blk)
    out["secondary"] = sec
    out["per_subject"] = {k: v.round(4).to_dict() for k, v in per_sub.items()}
    out["params"] = {k: [str(p) for p in v] for k, v in params.items()}
    out["runtime_s"] = time.time() - t0
    json.dump(out, open(RES / f"analysis_{ds}{'_quick' if QUICK else ''}.json", "w"), indent=1, default=str)
    return out


def cv_y(A, ys, arm, clf, z, params):
    folds = outer_folds(A.g)
    res = Parallel(NJOBS)(delayed(_fit_pred)(A, ys, arm, clf, z, tr, te, params[i]) for i, (tr, te) in enumerate(folds))
    ba = {}
    for r in res:
        ba.update(r)
    return pd.Series(ba).sort_index(), None


def _fit_pred(A, y, arm, clf, z, tr, te, p):
    X = A.build(arm, tr, z)
    yhat = make(clf, p).fit(X[tr], y[tr]).predict(X[te])
    return per_sub_ba(y[te], yhat, A.g[te])


def few_labels(A, y):
    folds = outer_folds(A.g)
    res = {}
    for N in (2, 4, 8):
        rng = np.random.default_rng(0)
        jobs = []
        for tr, te in folds:
            subs = np.unique(A.g[tr])
            for _ in range(5 if QUICK else 20):
                pick = rng.choice(subs, min(N, len(subs)), replace=False)
                jobs.append((tr[np.isin(A.g[tr], pick)], te))
        r = {}
        for arm in ("HAND", "UBM", "UBM+HAND", "PERM+HAND"):
            scores = Parallel(NJOBS)(delayed(_few)(A, y, arm, a, b) for a, b in jobs)
            r[arm + "z"] = float(np.mean(scores))
        res[f"N={N}"] = r
        print(f"few-labels N={N}: {r}", flush=True)
    return res


def _few(A, y, arm, tr, te):
    X = A.build(arm, tr, True)
    yhat = make("LR", 0.1).fit(X[tr], y[tr]).predict(X[te])
    return float(np.mean(list(per_sub_ba(y[te], yhat, A.g[te]).values())))


def blocks_test(D, rows):
    A = Arms(D, rows)
    y = A.m["label"].to_numpy()
    r, ps = {}, {}
    for clf in ("LR", "GBM"):
        for z in (False, True):
            zz = "z" if z else ""
            for arm in ("HAND", "UBM", "PERM", "UBM+HAND", "PERM+HAND"):
                nm = f"{arm.replace('UBM', 'UBM' + zz).replace('PERM', 'PERM' + zz).replace('HAND', 'HAND' + zz)}|{clf}"
                ba, _ = cv(A, y, arm, clf, z)
                r[nm], ps[nm] = float(ba.mean()), ba
    hands = {k: v for k, v in r.items() if k.split("|")[0] in ("HAND", "HANDz")}
    best = max(hands, key=hands.get)
    zz = "z" if best.startswith("HANDz") else ""
    clf = best.split("|")[1]
    combo, permc = f"UBM{zz}+HAND{zz}|{clf}", f"PERM{zz}+HAND{zz}|{clf}"
    d = ps[combo] - ps[best]
    return {"n_windows": int(len(y)), "arms": r, "best_hand": best, "delta": float(d.mean()),
            "p_signflip": signflip(d), "delta_vs_perm": float((ps[combo] - ps[permc]).mean()),
            "p_vs_perm": signflip(ps[combo] - ps[permc])}


# ------------------------------------------------------------------ cross-dataset
def cross():
    Ds = {ds: load(ds) for ds in DS}
    shared = ("workingmemory", "emomatching")
    sets = {}
    for ds, D in Ds.items():
        rows = np.where((D["meta"]["kind"] == "task") & D["meta"]["label"].isin(shared))[0]
        A = Arms(D, rows)
        sets[ds] = A
    res = {}
    for src, dst in (("ds002790", "ds002785"), ("ds002785", "ds002790")):
        As, Ad = sets[src], sets[dst]
        r = {}
        for arm in ("HAND", "UBM", "UBM+HAND", "PERM+HAND"):
            Xs, Xd = feats_pair(As, Ad, arm)
            yhat = make("LR", 0.1).fit(Xs, As.m["label"]).predict(Xd)
            r[arm + "z"] = float(np.mean(list(per_sub_ba(Ad.m["label"].to_numpy(), yhat, Ad.g).values())))
        res[f"train {DS[src]} -> test {DS[dst]}"] = r
    # dataset fingerprint on the shared windows
    fp = {}
    for arm in ("HAND", "UBM", "PERM"):
        X = np.vstack(feats_pair(sets["ds002790"], sets["ds002785"], arm, z=False))
        lab = np.r_[np.zeros(len(sets["ds002790"].g)), np.ones(len(sets["ds002785"].g))]
        grp = np.r_[sets["ds002790"].g, 1000 + sets["ds002785"].g]
        s = []
        for a, b in GroupKFold(6).split(X, lab, grp):
            s.append(balanced_accuracy_score(lab[b], make("LR", 0.1).fit(X[a], lab[a]).predict(X[b])))
        fp[arm] = float(np.mean(s))
    out = {"S3_transfer_WM_vs_emo": res, "dataset_fingerprint_BA": fp}
    json.dump(out, open(RES / f"cross_dataset{'_quick' if QUICK else ''}.json", "w"), indent=1)
    print(out, flush=True)
    return out


def feats_pair(As, Ad, arm, z=True):
    """Features for source and target sets; tangent space is fit on the source only."""
    def one(A, ref_ts):
        blocks = []
        if "HAND" in arm:
            cm = ConnectivityMeasure(kind="tangent", cov_estimator=LedoitWolf(store_precision=False), vectorize=True)
            cm.fit([np.asarray(t) for t in ref_ts])
            blocks += [A.static, A.corr, cm.transform([np.asarray(t) for t in A.ts]).astype(np.float32)]
        if arm.startswith("UBM"):
            blocks.append(A.emb["ubm_pooled"])
        elif arm.startswith("PERM"):
            blocks.append(A.emb["perm_pooled"])
        X = np.hstack(blocks)
        return zsub(X, A.g) if z else X
    return one(As, As.ts), one(Ad, As.ts)


if __name__ == "__main__":
    which = [a for a in sys.argv[1:] if not a.startswith("--")]
    results = {}
    for ds in (which or list(DS)):
        if ds == "cross":
            cross(); continue
        results[ds] = analyse(ds)
    if not which or len(results) == 2:
        ps = [results[ds]["primary"]["p_signflip"] for ds in DS]
        json.dump(dict(zip(DS, holm(ps))), open(RES / f"holm{'_quick' if QUICK else ''}.json", "w"))
