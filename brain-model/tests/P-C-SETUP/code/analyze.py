"""All pre-registered analyses. Reads data/work/feat_*.npz, writes results/results.json + results/*.csv.
Usage: python -I analyze.py [--quick]   (--quick: 20 null reps, 200 bootstraps; for smoke tests only)"""
import glob, json, os, sys, warnings
from collections import Counter
sys.path.insert(0, "DATA_DIR/pc/code")
import numpy as np
import pandas as pd
import pclib as L
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.model_selection import StratifiedKFold, LeaveOneGroupOut
from sklearn.metrics import balanced_accuracy_score, roc_auc_score

warnings.filterwarnings("ignore")
QUICK = "--quick" in sys.argv
NBOOT = 200 if QUICK else 2000
NNULL = 20 if QUICK else 200
RES = os.environ.get("PC_RES", f"{L.ROOT}/results")
RNG = np.random.default_rng(0)
LR_C = [0.001, 0.01, 0.1, 1, 10]
GBM_GRID = [dict(num_leaves=nl, n_estimators=ne) for nl in (4, 8) for ne in (100, 300)]
if QUICK:  # smoke-test only: shrink the grid so code paths run fast (never used for reported numbers)
    GBM_GRID = [dict(num_leaves=4, n_estimators=20)]
    LR_C = [0.1, 1]
NJOBS = int(os.environ.get("NJOBS", "4"))


# ------------------------------------------------------------------ data
def load_all():
    plan = json.load(open(f"{RES}/plan.json"))
    rows, feats = [], {}
    for r in plan:
        rid = f"{r['ds']}_{r['sub']}"
        ok = all(os.path.exists(f"{L.WORK}/feat_{rid}_{c}.npz") for c in L.CONFIGS)
        if not ok:
            continue
        m = L.DATASETS[r["ds"]]
        rows.append(dict(rid=rid, ds=r["ds"], man=m["man"], line=m["line"], refclass=m["refclass"], kind=m["kind"]))
        for c in L.CONFIGS:
            z = np.load(f"{L.WORK}/feat_{rid}_{c}.npz")
            for k in z.files:
                feats.setdefault((c, k), []).append(z[k])
    meta = pd.DataFrame(rows)
    F = {}
    for (c, k), v in feats.items():
        if k.endswith("_names") or k.endswith("_nwin") or k.endswith("_lf"):
            continue
        F[(c, k)] = np.nan_to_num(np.stack(v).astype(np.float64))
    lf = np.load(glob.glob(f"{L.WORK}/feat_*_FULL.npz")[0])["hand_lf"].astype(bool)
    for c in L.CONFIGS:
        F[(c, "handz")] = F[(c, "hand")][:, lf]
        F[(c, "ubm+hand")] = np.hstack([F[(c, "ubm_base")], F[(c, "hand")]])
    return meta, F


# ------------------------------------------------------------------ models
def lr_model(C):
    return make_pipeline(StandardScaler(), LogisticRegression(C=C, class_weight="balanced", max_iter=3000))


def gbm_model(p):
    import lightgbm as lgb
    return lgb.LGBMClassifier(learning_rate=0.05, min_child_samples=5, colsample_bytree=0.5, class_weight="balanced",
                              verbose=-1, n_jobs=1, random_state=0, **p)


def inner_splits(y, g, scheme):
    if scheme == "dataset":
        return list(LeaveOneGroupOut().split(np.zeros(len(y)), y, g))
    k = min(4, min(Counter(y).values()))
    return list(StratifiedKFold(k, shuffle=True, random_state=1).split(np.zeros(len(y)), y))


def fit_tuned(X, y, g, scheme, clf, fixed=None):
    """Tune by inner CV (balanced accuracy), refit on all of (X, y). Returns fitted model and chosen params."""
    cands = [("lr", C) for C in LR_C] if clf == "lr" else [("gbm", i) for i in range(len(GBM_GRID))]
    if fixed is not None:
        cands = [fixed]
    def make(c):
        return lr_model(c[1]) if c[0] == "lr" else gbm_model(GBM_GRID[c[1]])
    if len(cands) > 1:
        sp = inner_splits(y, g, scheme)
        best, bs = None, -1
        for c in cands:
            pr, tr_all = [], []
            for tr, te in sp:
                if len(set(y[tr])) < len(set(y)):
                    continue  # a class missing from inner training: skip this inner fold
                m = make(c).fit(X[tr], y[tr])
                pr += list(m.predict(X[te])); tr_all += list(y[te])
            s = balanced_accuracy_score(tr_all, pr) if pr else 0
            if s > bs:
                best, bs = c, s
    else:
        best = cands[0]
    return make(best).fit(X, y), best


def oof(X, y, groups, scheme, clf, fixed=None, outer_groups=None):
    """Out-of-fold class probabilities. scheme: 'dataset' (leave-one-dataset-out) or 'subject' (stratified 5-fold)."""
    classes = np.array(sorted(set(y)))
    P = np.zeros((len(y), len(classes)))
    chosen = []
    if scheme == "dataset":
        splits = list(LeaveOneGroupOut().split(X, y, groups))
    else:
        splits = list(StratifiedKFold(5, shuffle=True, random_state=0).split(X, y))
    from joblib import Parallel, delayed
    def one(tr, te):
        m, best = fit_tuned(X[tr], y[tr], groups[tr], scheme, clf, fixed)
        return te, m.classes_, m.predict_proba(X[te]), best
    for te, mc, pr, best in Parallel(n_jobs=NJOBS)(delayed(one)(tr, te) for tr, te in splits):
        for j, c in enumerate(mc):
            P[te, np.searchsorted(classes, c)] = pr[:, j]
        chosen.append(best)
    return P, classes, chosen


def ba(y, P, classes):
    return balanced_accuracy_score(y, classes[P.argmax(1)])


def boot_delta(y, PA, PB, classes, groups, n=NBOOT, seed=0):
    """Cluster bootstrap over datasets of BA(A) - BA(B). Returns (delta, lo, hi, one-sided p for delta<=0)."""
    rng = np.random.default_rng(seed)
    u = np.unique(groups)
    idx = {d: np.where(groups == d)[0] for d in u}
    pa, pb = classes[PA.argmax(1)], classes[PB.argmax(1)]
    d0 = balanced_accuracy_score(y, pa) - balanced_accuracy_score(y, pb)
    ds = []
    for _ in range(n):
        s = np.concatenate([idx[d] for d in rng.choice(u, len(u), replace=True)])
        if len(set(y[s])) < 2:
            continue
        ds.append(balanced_accuracy_score(y[s], pa[s]) - balanced_accuracy_score(y[s], pb[s]))
    ds = np.array(ds)
    return float(d0), float(np.percentile(ds, 2.5)), float(np.percentile(ds, 97.5)), float((ds <= 0).mean())


def holm(ps):
    order = np.argsort(ps)
    out = np.zeros(len(ps))
    m = len(ps)
    run = 0
    for i, k in enumerate(order):
        run = max(run, min(1.0, (m - i) * ps[k]))
        out[k] = run
    return out


# ------------------------------------------------------------------ main
def main():
    meta, F = load_all()
    print("recordings:", len(meta), meta.groupby("ds").size().to_dict(), flush=True)
    R = {"n": len(meta), "per_dataset": meta.groupby("ds").size().to_dict()}
    g = meta.ds.values
    arms = ["hand", "handz", "ubm_small", "ubm_base", "perm_small", "perm_base", "ubm+hand"]
    targets = {"T1": ("ds", "subject", None), "T2": ("man", "dataset", None), "T3": ("line", "dataset", None),
               "T4": ("refclass", "dataset", meta.ds.values != "ds005815")}
    preds = {}
    rows = []
    for t, (col, scheme, mask) in targets.items():
        sel = np.ones(len(meta), bool) if mask is None else mask
        y = meta[col].astype(str).values[sel]
        for a in arms:
            for clf in ("lr", "gbm"):
                P, cl, ch = oof(F[("FULL", a)][sel], y, g[sel], scheme, clf)
                preds[(t, a, clf)] = (P, cl, sel, ch)
                rows.append(dict(target=t, config="FULL", arm=a, clf=clf, ba=ba(y, P, cl),
                                 chance=1 / len(cl), params=str(Counter(map(str, ch)).most_common(2))))
                print(rows[-1], flush=True)
    tab = pd.DataFrame(rows)
    tab.to_csv(f"{RES}/main_table.csv", index=False)

    # ---------------- primary (T2)
    y2 = meta.man.values
    def P_(a, c):
        return preds[("T2", a, c)][0]
    cl2 = preds[("T2", "ubm_base", "lr")][1]
    hand_opts = {(a, c): ba(y2, P_(a, c), cl2) for a in ("hand", "handz") for c in ("lr", "gbm")}
    best_hand = max(hand_opts, key=hand_opts.get)
    clf_star = max(("lr", "gbm"), key=lambda c: hand_opts[("hand", c)])
    d1 = boot_delta(y2, P_("ubm_base", "lr"), P_(*best_hand), cl2, g, seed=1)
    d2 = boot_delta(y2, P_("ubm+hand", clf_star), P_("hand", clf_star), cl2, g, seed=2)
    hp = holm(np.array([d1[3], d2[3]]))
    dperm = boot_delta(y2, P_("ubm_base", "lr"), P_("perm_base", "lr"), cl2, g, seed=3)
    dperm_s = boot_delta(y2, P_("ubm_small", "lr"), P_("perm_small", "lr"), cl2, g, seed=4)
    R["primary"] = dict(best_hand=list(best_hand), best_hand_ba=hand_opts[best_hand], hand_opts={f"{a}|{c}": v for (a, c), v in hand_opts.items()},
                        clf_star=clf_star, ubm_base_lr=ba(y2, P_("ubm_base", "lr"), cl2),
                        ubm_hand_clfstar=ba(y2, P_("ubm+hand", clf_star), cl2), hand_clfstar=hand_opts[("hand", clf_star)],
                        perm_base_lr=ba(y2, P_("perm_base", "lr"), cl2),
                        delta1=d1, delta2=d2, holm=[float(hp[0]), float(hp[1])], ubm_minus_perm_base=dperm,
                        ubm_minus_perm_small=dperm_s)
    print("PRIMARY", json.dumps(R["primary"]), flush=True)

    # ---------------- shuffled-label null at dataset level (fixed hyper-params = most chosen in observed run)
    def most_common_param(a, c):
        return Counter(preds[("T2", a, c)][3]).most_common(1)[0][0]
    ds_u = np.array(sorted(set(g)))
    ds_man = {d: meta.man[meta.ds == d].iloc[0] for d in ds_u}
    null_arms = {"ubm_base|lr": ("ubm_base", "lr"), f"ubm+hand|{clf_star}": ("ubm+hand", clf_star),
                 f"{best_hand[0]}|{best_hand[1]}": best_hand}
    fixed = {k: most_common_param(*v) for k, v in null_arms.items()}
    obs = {k: ba(y2, P_(*v), cl2) for k, v in null_arms.items()}
    nulls = {k: [] for k in null_arms}
    rng = np.random.default_rng(11)
    for i in range(NNULL):
        perm = dict(zip(ds_u, rng.permutation([ds_man[d] for d in ds_u])))
        yp = np.array([perm[d] for d in g])
        for k, (a, c) in null_arms.items():
            P, cl, _ = oof(F[("FULL", a)], yp, g, "dataset", c, fixed=fixed[k])
            nulls[k].append(ba(yp, P, cl))
        if i % 20 == 0:
            print("null", i, flush=True)
    R["null"] = {k: dict(observed=obs[k], null_mean=float(np.mean(v)), null_p95=float(np.percentile(v, 95)),
                         p=float((1 + np.sum(np.array(v) >= obs[k])) / (1 + len(v))), fixed=str(fixed[k]))
                 for k, v in nulls.items()}
    print("NULL", json.dumps(R["null"]), flush=True)

    # ---------------- K2 rest-only scoring + per-dataset confusion
    rest = meta.kind.values == "rest"
    def ba_sub(P, mask):
        return balanced_accuracy_score(y2[mask], cl2[P[mask].argmax(1)])
    R["K2_rest_only"] = {f"{a}|{c}": ba_sub(P_(a, c), rest) for a in arms for c in ("lr", "gbm")}
    R["K2_delta1_rest"] = ba_sub(P_("ubm_base", "lr"), rest) - ba_sub(P_(*best_hand), rest)
    acc_ds = {}
    for a, c in [("ubm_base", "lr"), best_hand, ("perm_base", "lr"), ("ubm+hand", clf_star)]:
        pr = cl2[P_(a, c).argmax(1)]
        acc_ds[f"{a}|{c}"] = {d: dict(true=ds_man[d], acc=float((pr[g == d] == y2[g == d]).mean()),
                                      predicted=dict(Counter(pr[g == d]))) for d in ds_u}
    R["T2_per_dataset"] = acc_ds
    # task-vs-rest leak, dataset held out
    yk = meta.kind.values
    R["task_vs_rest"] = {}
    for a in arms:
        P, cl, _ = oof(F[("FULL", a)], yk, g, "dataset", "lr")
        R["task_vs_rest"][a] = ba(yk, P, cl)

    # ---------------- K4: T2 with datasets seen (subject hold-out)
    R["K4_T2_subject_holdout"] = {}
    for a in arms:
        for c in ("lr", "gbm"):
            P, cl, _ = oof(F[("FULL", a)], y2, g, "subject", c)
            R["K4_T2_subject_holdout"][f"{a}|{c}"] = ba(y2, P, cl)
    print("K4", R["K4_T2_subject_holdout"], flush=True)

    # ---------------- K3: harmonisation ladder (T1, T2) for ubm_base, perm_base, hand
    lad = []
    for cfg in L.CONFIGS:
        for t in ("T1", "T2"):
            col, scheme, _ = targets[t]
            y = meta[col].astype(str).values
            for a in ("ubm_base", "perm_base", "hand", "handz"):
                for c in ("lr", "gbm"):
                    if cfg == "FULL":
                        P, cl, _, _ = preds[(t, a, c)]
                    else:
                        P, cl, _ = oof(F[(cfg, a)], y, g, scheme, c)
                    lad.append(dict(config=cfg, target=t, arm=a, clf=c, ba=ba(y, P, cl)))
            print("ladder", cfg, t, flush=True)
    pd.DataFrame(lad).to_csv(f"{RES}/ladder.csv", index=False)
    R["ladder"] = lad

    # ---------------- secondary deltas T1, T3, T4 (bootstrap, no Holm: descriptive)
    R["secondary"] = {}
    for t in ("T1", "T3", "T4"):
        col, scheme, mask = targets[t]
        sel = np.ones(len(meta), bool) if mask is None else mask
        y = meta[col].astype(str).values[sel]
        cl = preds[(t, "ubm_base", "lr")][1]
        ho = {(a, c): ba(y, preds[(t, a, c)][0], cl) for a in ("hand", "handz") for c in ("lr", "gbm")}
        bh = max(ho, key=ho.get)
        R["secondary"][t] = dict(best_hand=list(bh), best_hand_ba=ho[bh],
                                 ubm_base_lr=ba(y, preds[(t, "ubm_base", "lr")][0], cl),
                                 delta_ubm_vs_besthand=boot_delta(y, preds[(t, "ubm_base", "lr")][0], preds[(t, *bh)][0], cl, g[sel], seed=5),
                                 delta_ubm_vs_perm=boot_delta(y, preds[(t, "ubm_base", "lr")][0], preds[(t, "perm_base", "lr")][0], cl, g[sel], seed=6))

    # ---------------- mismatch demo (exploratory)
    def flag_demo(t, a, c, frac=None, per_ds=None, seeds=20):
        P, cl, sel, _ = preds[(t, a, c)]
        col = targets[t][0]
        y = meta[col].astype(str).values[sel]
        gg = g[sel]
        out = []
        for s in range(seeds):
            r = np.random.default_rng(100 + s)
            planted = np.zeros(len(y), bool)
            if per_ds:
                for d in np.unique(gg):
                    ii = np.where(gg == d)[0]
                    planted[r.choice(ii, per_ds, replace=False)] = True
            else:
                planted[r.choice(len(y), int(round(frac * len(y))), replace=False)] = True
            lab = y.copy()
            for i in np.where(planted)[0]:
                lab[i] = r.choice([c_ for c_ in cl if c_ != y[i]])
            p_assigned = P[np.arange(len(y)), np.searchsorted(cl, lab)]
            score = 1 - p_assigned
            k = planted.sum()
            top = np.argsort(-score)[:k]
            prec = planted[top].mean()
            out.append(dict(auroc=roc_auc_score(planted, score), precision_at_k=prec, recall_at_k=prec))
        return {m: float(np.mean([o[m] for o in out])) for m in out[0]}
    R["mismatch"] = {}
    for a, c in [("ubm_base", "lr"), ("perm_base", "lr"), ("hand", "lr"), ("hand", "gbm"), ("ubm+hand", clf_star)]:
        R["mismatch"][f"T1|{a}|{c}"] = flag_demo("T1", a, c, frac=0.10)
        R["mismatch"][f"T2|{a}|{c}"] = flag_demo("T2", a, c, per_ds=2)

    # ---------------- mechanical verdict
    p = R["primary"]
    k1 = (p["ubm_base_lr"] - p["perm_base_lr"] < 0.02) or (dperm[1] <= 0)
    k2 = R["K2_delta1_rest"] <= 0
    lad_full = {(r["config"], r["arm"], r["clf"]): r["ba"] for r in lad if r["target"] == "T2"}
    k3 = d1[0] <= 0 and (lad_full[("L0_none", "ubm_base", "lr")] - max(lad_full[("L0_none", "hand", "gbm")], lad_full[("L0_none", "hand", "lr")])) > 0
    null_ok_ubm = R["null"]["ubm_base|lr"]["p"] < 0.05
    null_ok_uh = R["null"][f"ubm+hand|{clf_star}"]["p"] < 0.05
    strong = d1[0] >= 0.05 and hp[0] < 0.05 and null_ok_ubm and dperm[0] >= 0.05 and dperm[1] > 0
    weak = (not strong) and ((d2[0] >= 0.02 and hp[1] < 0.05 and null_ok_uh) or (d1[0] > 0 and hp[0] < 0.05 and null_ok_ubm)) and dperm[1] > 0
    if strong or weak:
        verdict = "KILLED" if (k1 or k2) else ("STRONG" if strong else "WEAK")
    else:
        verdict = "NULL"
    R["verdict"] = dict(verdict=verdict, K1=bool(k1), K2=bool(k2), K3_ubm_only_without_harmonisation=bool(k3),
                        strong_criteria=bool(strong), weak_criteria=bool(weak))
    print("VERDICT", R["verdict"], flush=True)
    json.dump(R, open(f"{RES}/results{'_quick' if QUICK else ''}.json", "w"), indent=1, default=str)


if __name__ == "__main__":
    main()
