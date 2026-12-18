"""All classification analyses. usage: analyze.py <ds> [--null N] [--synthetic]
Writes results/<ds>_*.json/csv. Resumable per stage (stage outputs cached in results/cache_<ds>/)."""
import os, sys, json, time, itertools, argparse, numpy as np, pandas as pd, pickle
sys.path.insert(0, os.path.dirname(__file__))
from common import *
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.model_selection import GroupKFold
from sklearn.metrics import roc_auc_score
from pyriemann.estimation import Covariances
from pyriemann.utils.mean import mean_riemann
from pyriemann.utils.base import invsqrtm
from pyriemann.utils.tangentspace import tangent_space

ap = argparse.ArgumentParser(); ap.add_argument("ds"); ap.add_argument("--null", type=int, default=200)
ap.add_argument("--synthetic", action="store_true"); ap.add_argument("--gbm_tune", default="once")
ap.add_argument("--stages", default="main,null,kills,secondary")
A = ap.parse_args()
OUT = os.path.join(ROOT, "results"); CACHE = os.path.join(OUT, f"cache_{A.ds}"); os.makedirs(CACHE, exist_ok=True)
def cached(name, fn):
    p = os.path.join(CACHE, name + ".pkl")
    if os.path.exists(p): return pickle.load(open(p, "rb"))
    v = fn(); pickle.dump(v, open(p + ".tmp", "wb")); os.replace(p + ".tmp", p); return v
def log(*a): print(time.strftime("%H:%M:%S"), *a, flush=True)

# ---------------- data ----------------
def load():
    if A.synthetic:
        rng = np.random.default_rng(1); rows = []
        for s in range(int(os.environ.get("SYN_S", 12))):
            for r in range(3):
                n = int(os.environ.get("SYN_N", 60)); y = rng.integers(0, 2, n)
                rows.append(dict(sub=np.full(n, s), run=np.full(n, r), y=y, onset=np.sort(rng.uniform(5, 400, n)), head=np.tile(rng.normal(size=6), (n, 1)),
                    H1=rng.normal(size=(n, 1530)) + 0.3 * y[:, None] * (np.arange(1530) < 20), H2=rng.normal(size=(n, 128)),
                    R=rng.normal(size=(n, 24, 160)), B50=rng.normal(size=(n, 306, 30)) + 0.2 * y[:, None, None],
                    ART=rng.normal(size=(n, 26)), ubm=rng.normal(size=(n, 3, 768)) + 0.1 * y[:, None, None], perm=rng.normal(size=(n, 3, 768))))
    else:
        rows = []
        for s in DS[A.ds]["subs"]:
            for r in DS[A.ds]["runs"]:
                f = os.path.join(ROOT, "feat", A.ds, f"{s}_{r}.npz")
                if not os.path.exists(f): log("MISSING", f); continue
                d = dict(np.load(f)); n = len(d["y"])
                d["sub"] = np.full(n, int(s)); d["run"] = np.full(n, int(r)); d["head"] = np.tile(d["head"], (n, 1)); d.pop("nch", None)
                rows.append(d)
    D = {k: np.concatenate([r[k] for r in rows]) for k in rows[0]}
    return D
D = load()
D["B50"] = np.nan_to_num(D["B50"].astype(np.float32), nan=0.0, posinf=6.5e4, neginf=-6.5e4)  # float16 overflow on artefact spikes
y = D["y"].astype(int); g = D["sub"]; run = D["run"]; subs = np.unique(g)
log(A.ds, "trials", len(y), "subjects", len(subs), "balance", y.mean().round(3))

def zsub(X):
    X = X.astype(np.float64).copy()
    for s in subs:
        m = g == s; mu = X[m].mean(0); sd = X[m].std(0); sd[sd == 0] = 1; X[m] = (X[m] - mu) / sd
    return X

def riemann_feats():
    F = np.zeros((len(y), 48 * 49 // 2))
    for s in subs:
        m = g == s; R = D["R"][m].astype(np.float64); P = R.mean(0)
        S = np.concatenate([np.broadcast_to(P, R.shape), R], 1)
        C = Covariances("oas").transform(S)
        ref = mean_riemann(C); W = invsqrtm(ref)
        F[m] = tangent_space(W @ C @ W, np.eye(48))
    return F
H3 = cached("H3", riemann_feats)
HAND = np.concatenate([D["H1"], D["H2"], H3], 1).astype(np.float64)
F = {"HAND": HAND, "HANDz": zsub(HAND), "RIEM": zsub(H3),
     "UBM": zsub(D["ubm"].mean(1)), "PERM": zsub(D["perm"].mean(1)),
     "UBMtime": zsub(D["ubm"].reshape(len(y), -1)), "PERMtime": zsub(D["perm"].reshape(len(y), -1))}

# ---------------- classifiers ----------------
LR_C = [1e-4, 1e-3, 1e-2, 1e-1]
GBM_GRID = [dict(learning_rate=lr, max_leaf_nodes=ml) for lr in (0.05, 0.1) for ml in (15, 31)]
def make(clf, hp):
    if clf == "LR": return make_pipeline(StandardScaler(), LogisticRegression(C=hp, max_iter=3000))
    return HistGradientBoostingClassifier(max_iter=300, early_stopping=True, validation_fraction=0.15, n_iter_no_change=20,
                                          l2_regularization=1.0, max_features=0.3, random_state=0, **hp)
def subj_auc(yt, p, gt):
    return np.mean([roc_auc_score(yt[gt == s], p[gt == s]) for s in np.unique(gt)])
def tune(clf, X, yy, gg):
    grid = LR_C if clf == "LR" else GBM_GRID
    k = 3 if clf == "LR" else 2
    sc = []
    for hp in grid:
        ps = np.zeros(len(yy))
        for tr, te in GroupKFold(k).split(X, yy, gg):
            ps[te] = make(clf, hp).fit(X[tr], yy[tr]).predict_proba(X[te])[:, 1]
        sc.append(subj_auc(yy, ps, gg))
    return grid[int(np.argmax(sc))]
OUTER = list(GroupKFold(8).split(np.zeros(len(y)), y, g))
def cv(X, clf, hps=None, yy=None):
    """returns oof probs, chosen hps per fold"""
    yy = y if yy is None else yy
    p = np.zeros(len(yy)); chosen = []
    for i, (tr, te) in enumerate(OUTER):
        if hps is not None: hp = hps[i]
        elif clf == "GBM" and A.gbm_tune == "once" and chosen: hp = chosen[0]
        else: hp = tune(clf, X[tr], yy[tr], g[tr])
        chosen.append(hp)
        p[te] = make(clf, hp).fit(X[tr], yy[tr]).predict_proba(X[te])[:, 1]
    return p, chosen
def per_sub(p, yy=None):
    yy = y if yy is None else yy
    return np.array([roc_auc_score(yy[g == s], p[g == s]) for s in subs])

def signflip(d, exact_max=20, n=10000, seed=0):
    d = np.asarray(d); obs = d.mean()
    if len(d) <= exact_max:
        signs = np.array(list(itertools.product([1, -1], repeat=len(d))))
    else:
        signs = np.random.default_rng(seed).choice([1, -1], size=(n, len(d)))
    null = (signs * d).mean(1)
    return float((np.sum(null >= obs - 1e-12)) / len(null))
def boot_ci(d, n=5000, seed=0):
    r = np.random.default_rng(seed); m = [np.mean(r.choice(d, len(d))) for _ in range(n)]
    return [float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))]

R = {"ds": A.ds, "n_trials": int(len(y)), "n_subjects": int(len(subs))}
# ---------------- main ----------------
def main():
    res = {}
    for arm in ["HAND", "HANDz", "UBM", "PERM", "RIEM"]:
        for clf in ["LR", "GBM"]:
            log("main", arm, clf)
            p, hp = cv(F[arm], clf); res[(arm, clf)] = dict(p=p, hp=hp, aucs=per_sub(p))
    best = max([(a, c) for a in ("HAND", "HANDz") for c in ("LR", "GBM")], key=lambda k: res[k]["aucs"].mean())
    hv, clf = best
    for extra in ["UBM", "PERM", "UBMtime"]:
        X = np.concatenate([F[hv], F[extra]], 1)
        log("main", f"{extra}+{hv}", clf)
        p, hp = cv(X, clf); res[(f"{extra}+HAND*", clf)] = dict(p=p, hp=hp, aucs=per_sub(p))
    for arm in ["UBMtime", "PERMtime"]:
        log("main", arm, "LR"); p, hp = cv(F[arm], "LR"); res[(arm, "LR")] = dict(p=p, hp=hp, aucs=per_sub(p))
    return dict(res=res, best=best)
M = cached("main", main) if "main" in A.stages or True else None
res, (hv, clf) = M["res"], M["best"]
R["HAND_star"] = {"variant": hv, "classifier": clf}
tab = []
for (arm, c), v in res.items():
    tab.append(dict(arm=arm, clf=c, mean_subj_auc=float(v["aucs"].mean()), sd=float(v["aucs"].std()),
                    pooled_auc=float(roc_auc_score(y, v["p"])), hps=str(v["hp"][:2])))
pd.DataFrame(tab).sort_values(["clf", "mean_subj_auc"]).to_csv(os.path.join(OUT, f"{A.ds}_arms.csv"), index=False)
base = res[(hv, clf)]["aucs"]
def delta_stats(key):
    d = res[key]["aucs"] - base
    return dict(delta=float(d.mean()), ci95=boot_ci(d), p_signflip=signflip(d), n_pos=int((d > 0).sum()), per_subject=d.round(4).tolist())
R["primary"] = delta_stats(("UBM+HAND*", clf))
R["perm_plus_hand"] = delta_stats(("PERM+HAND*", clf))
R["ubmtime_plus_hand"] = delta_stats(("UBMtime+HAND*", clf))
du = res[("UBM", clf)]["aucs"] - res[("PERM", clf)]["aucs"]
R["ubm_vs_perm"] = dict(clf=clf, delta=float(du.mean()), p_signflip=signflip(du),
                        lr_delta=float((res[("UBM", "LR")]["aucs"] - res[("PERM", "LR")]["aucs"]).mean()),
                        lr_p=signflip(res[("UBM", "LR")]["aucs"] - res[("PERM", "LR")]["aucs"]))
R["arms"] = {f"{a}|{c}": round(float(v["aucs"].mean()), 4) for (a, c), v in res.items()}
log("PRIMARY", R["HAND_star"], R["primary"]["delta"], R["primary"]["p_signflip"])
json.dump(R, open(os.path.join(OUT, f"{A.ds}_summary.json"), "w"), indent=1, default=str)

hp_b = res[(hv, clf)]["hp"]; hp_c = res[("UBM+HAND*", clf)]["hp"]
XB = F[hv]; XC = np.concatenate([F[hv], F["UBM"]], 1)
def delta_fixed(XB_, XC_, yy=None, folds=None):
    pb, _ = cv(XB_, clf, hp_b, yy); pc, _ = cv(XC_, clf, hp_c, yy)
    return per_sub(pc, yy) - per_sub(pb, yy)

# ---------------- shuffled-label null ----------------
if "null" in A.stages:
    def null_rep(i):
        rng = np.random.default_rng(1000 + i); ys = y.copy()
        for s in subs:
            m = np.where(g == s)[0]; ys[m] = y[rng.permutation(m)]
        return float(delta_fixed(XB, XC, ys).mean())
    nulls = []
    for i in range(A.null):
        nulls.append(cached(f"null_{i}", lambda: null_rep(i)))
        if i % 10 == 0: log("null", i, np.round(nulls[-1], 4))
    nulls = np.array(nulls)
    R["null"] = dict(reps=len(nulls), mean=float(nulls.mean()), q95=float(np.quantile(nulls, 0.95)),
                     p_null=float((1 + np.sum(nulls >= R["primary"]["delta"])) / (1 + len(nulls))))
    json.dump(R, open(os.path.join(OUT, f"{A.ds}_summary.json"), "w"), indent=1, default=str)

# ---------------- kill tests ----------------
if "kills" in A.stages:
    K = {}
    # K2 head position + time in run
    Hd = zsub(D["head"] + 1e-9 * np.random.default_rng(0).normal(size=D["head"].shape))
    d = cached("K2", lambda: delta_fixed(np.concatenate([XB, Hd], 1), np.concatenate([XC, Hd], 1)))
    K["K2_head_cov_delta"] = float(d.mean())
    K["K2_time_in_run_auc"] = float(np.mean([roc_auc_score(y[g == s], D["onset"][g == s]) for s in subs]))
    K["K2_class_balance_per_run"] = pd.DataFrame(dict(r=run, y=y)).groupby("r").y.mean().round(3).to_dict()
    # K3 EOG/ECG
    ART = zsub(D["ART"])
    pa, _ = cached("K3_art", lambda: cv(ART, "LR")); K["K3_artefact_only_auc"] = float(per_sub(pa).mean())
    def resid(X):
        X = X.copy()
        for s in subs:
            m = g == s; Z = np.c_[np.ones(m.sum()), ART[m]]
            beta, *_ = np.linalg.lstsq(Z, X[m], rcond=None); X[m] = X[m] - Z @ beta
        return zsub(X)
    d = cached("K3", lambda: delta_fixed(resid(XB), np.concatenate([resid(XB), resid(F["UBM"])], 1)))
    K["K3_resid_delta"] = float(d.mean()); K["K3_resid_p"] = signflip(d)
    # K4 few subjects
    ds_ = np.array(R["primary"]["per_subject"])
    K["K4_n_pos"] = int((ds_ > 0).sum()); K["K4_n"] = len(ds_)
    K["K4_loso_range"] = [float(min(np.delete(ds_, i).mean() for i in range(len(ds_)))), float(max(np.delete(ds_, i).mean() for i in range(len(ds_))))]
    K["K4_drop_top3"] = float(np.sort(ds_)[:-3].mean())
    # K5 hold out runs
    def k5():
        runs = np.unique(run); pb = np.zeros(len(y)); pc = np.zeros(len(y)); cnt = np.zeros(len(y))
        for i, (tr, te) in enumerate(OUTER):
            for r_ in runs:
                trr = tr[run[tr] != r_]; ter = te[run[te] == r_]
                pb[ter] = make(clf, hp_b[i]).fit(XB[trr], y[trr]).predict_proba(XB[ter])[:, 1]
                pc[ter] = make(clf, hp_c[i]).fit(XC[trr], y[trr]).predict_proba(XC[ter])[:, 1]
        # AUC within subject x run, averaged per subject
        db = []
        for s in subs:
            a = [roc_auc_score(y[(g == s) & (run == r_)], pc[(g == s) & (run == r_)]) - roc_auc_score(y[(g == s) & (run == r_)], pb[(g == s) & (run == r_)]) for r_ in runs]
            db.append(np.mean(a))
        return np.array(db)
    d = cached("K5", k5); K["K5_run_heldout_delta"] = float(d.mean()); K["K5_p"] = signflip(d)
    R["kills"] = K; json.dump(R, open(os.path.join(OUT, f"{A.ds}_summary.json"), "w"), indent=1, default=str)
    log("KILLS", K)

# ---------------- secondary ----------------
if "secondary" in A.stages:
    S = {}
    S["S1"] = {k: R["arms"].get(k) for k in [f"{hv}|{clf}", f"UBM|{clf}", f"RIEM|{clf}", f"PERM|{clf}", "UBM|LR", "UBM|GBM", "RIEM|LR", "RIEM|GBM"]}
    S["S1_ubm_minus_hand_p"] = signflip(res[("UBM", clf)]["aucs"] - base)
    S["S1_ubm_minus_riem"] = float((res[("UBM", clf)]["aucs"] - res[("RIEM", clf)]["aucs"]).mean())
    # S2 time curve (LR, fixed C=1e-2 for speed is NOT used: tuned per fold)
    def tcurve():
        out = {}
        for k in range(3):
            for nm, src in (("UBM", "ubm"), ("PERM", "perm")):
                p, _ = cv(zsub(D[src][:, k]), "LR"); out[f"{nm}_tok{k}"] = float(per_sub(p).mean())
            Xb = zsub(D["B50"][:, :, 10 * k:10 * k + 10].astype(np.float64).mean(-1))
            p, _ = cv(Xb, "LR"); out[f"HANDbin_tok{k}"] = float(per_sub(p).mean())
        for b in range(30):
            p, _ = cv(zsub(D["B50"][:, :, b].astype(np.float64)), "LR", [1e-2] * 8)
            out[f"HAND50ms_{-500 + 50 * b}"] = float(per_sub(p).mean())
        return out
    S["S2_time"] = cached("S2", tcurve)
    # S3 few labelled subjects (LR, fixed hp from main LR runs of the HAND* variant)
    def few():
        hb = res[(hv, "LR")]["hp"]; rng = np.random.default_rng(3); out = {}
        XC_lr = np.concatenate([F[hv], F["UBM"]], 1)
        for n in (2, 4, 8):
            ds_n = []
            for i, (tr, te) in enumerate(OUTER):
                trs = np.unique(g[tr])
                for rep in range(5):
                    pick = rng.choice(trs, size=min(n, len(trs)), replace=False); m = tr[np.isin(g[tr], pick)]
                    pb = make("LR", hb[i]).fit(F[hv][m], y[m]).predict_proba(F[hv][te])[:, 1]
                    pc = make("LR", hb[i]).fit(XC_lr[m], y[m]).predict_proba(XC_lr[te])[:, 1]
                    ds_n.append(subj_auc(y[te], pc, g[te]) - subj_auc(y[te], pb, g[te]))
            out[n] = dict(delta=float(np.mean(ds_n)), sd=float(np.std(ds_n)))
        return out
    S["S3_few_subjects"] = cached("S3", few)
    R["secondary"] = S; json.dump(R, open(os.path.join(OUT, f"{A.ds}_summary.json"), "w"), indent=1, default=str)
log("DONE", A.ds)
