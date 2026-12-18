"""analyze.py [--dry] [--group OLD-Z ...] [--part main|null|young_sub]
Subject-held-out evaluation for W4 sleep at the edges of life. Results are cached per (group, task, arm)
in results/cells/ so the run is resumable. --dry runs on synthetic data (no labels touched)."""
import argparse, glob, json, os, sys, time, zlib, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import cohen_kappa_score, roc_auc_score
from sklearn.model_selection import GroupKFold

ROOT = "DATA_DIR/w4edges"
EMB = f"{ROOT}/work/emb"
CELLS = f"{ROOT}/results/cells"
GRID_C = [1e-3, 1e-2, 1e-1, 1.0]
N_NULL = 200
N_BOOT = 2000
NJOBS = int(os.environ.get("NJOBS", "4"))

GROUPS = {  # name: (dataset, age group, outer folds)
    "OLD-Z": ("ds007181", "old", 5),
    "OLD-B": ("ds005555", "old", 6),
    "YOUNG-B": ("ds005555", "young", 5),
    "MID-Z": ("ds007181", "mid", 5),
}
BLOCKS = {
    "HAND": ["hand"], "HANDz": ["handz"],
    "S": ["small"], "B": ["base"], "S-PERM": ["small_perm"], "B-PERM": ["base_perm"],
    "S+HANDz": ["small", "handz"], "B+HANDz": ["base", "handz"],
    "S-PERM+HANDz": ["small_perm", "handz"], "B-PERM+HANDz": ["base_perm", "handz"],
    "B+HAND": ["base", "hand"],
    "EXGz": ["exgz"], "HANDz+EXGz": ["handz", "exgz"], "B+HANDz+EXGz": ["base", "handz", "exgz"],
    "HANDz+T": ["handz", "time"], "B+HANDz+T": ["base", "handz", "time"],
}
ARMS_ALL = list(BLOCKS)
ARMS_REF = ["HAND", "HANDz", "S", "B", "S+HANDz", "B+HANDz", "B-PERM+HANDz", "S-PERM+HANDz"]  # young/mid refs


def load_group(name, dry=False):
    ds, grp, _ = GROUPS[name]
    rec = pd.read_csv(f"{ROOT}/results/recordings.csv")
    rec = rec[(rec.ds == ds) & (rec.group == grp)]
    parts = []
    for _, r in rec.iterrows():
        f = f"{EMB}/{ds}_{r['sub']}.npz"
        if dry:
            rng = np.random.default_rng(zlib.crc32(f.encode()))
            n = 150
            d = {k: rng.standard_normal((n, dim)).astype(np.float32) for k, dim in
                 [("hand", 206), ("handz", 206), ("small", 384), ("base", 768), ("small_perm", 384),
                  ("base_perm", 768), ("exgz", 16)]}
            d.update(y=rng.integers(0, 5, n), waso=rng.integers(0, 2, n), post=np.ones(n, int),
                     t_rec=rng.random(n) * 8, t_so=rng.random(n) * 8)
        else:
            if not os.path.exists(f):
                print("MISSING", f); continue
            z = np.load(f)
            d = {k: z[k] for k in ("hand", "handz", "small", "base", "small_perm", "base_perm", "exgz", "y", "waso", "post", "t_rec", "t_so")}
        d["time"] = np.stack([d["t_rec"], d["t_so"]], 1).astype(np.float32)
        d["person"] = np.array([r["person"]] * len(d["y"]))
        d["rec"] = np.array([r["sub"]] * len(d["y"]))
        parts.append(d)
    out = {k: np.concatenate([p[k] for p in parts]) for k in parts[0]}
    return out


def task_view(D, task):
    """Returns (index mask, y) for a task."""
    if task == "stage5":
        return np.ones(len(D["y"]), bool), D["y"].astype(int)
    if task == "n1":
        return np.ones(len(D["y"]), bool), (D["y"] == 1).astype(int)
    if task == "waso":  # among epochs between sleep onset and last sleep epoch: wake vs sleep
        m = D["post"].astype(bool) | D["waso"].astype(bool)
        return m, (D["y"][m] == 0).astype(int)
    raise ValueError(task)


def folds(groups, k, seed=0):
    ug = np.unique(groups)
    k = min(k, len(ug))
    rng = np.random.default_rng(seed)
    perm = {u: i for i, u in enumerate(rng.permutation(ug))}
    gi = np.array([perm[u] for u in groups])
    return list(GroupKFold(k).split(np.zeros(len(groups)), groups=gi))


def model(c):
    return LogisticRegression(C=c, class_weight="balanced", max_iter=2000, tol=1e-3)


def fit_pred(Xtr, ytr, Xte, c):
    sc = StandardScaler().fit(Xtr)
    m = model(c).fit(sc.transform(Xtr), ytr)
    return m.predict_proba(sc.transform(Xte))


def metric(y, P, task):
    if task == "stage5":
        return float(cohen_kappa_score(y, np.argmax(P, 1)))
    return float(roc_auc_score(y, P[:, 1]))


def tune_c(X, y, g, task):
    fl = folds(g, 3, seed=1)
    best, bc = -np.inf, GRID_C[0]
    ncls = len(np.unique(y))
    for c in GRID_C:
        P = np.zeros((len(y), ncls))
        for tr, te in fl:
            if len(np.unique(y[tr])) < ncls:
                continue
            P[te] = fit_pred(X[tr], y[tr], X[te], c)
        s = metric(y, P, task)
        if s > best:
            best, bc = s, c
    return bc


def cv_oof(X, y, g, k, task, cs=None):
    """Outer subject-held-out CV. cs: fixed per-fold C (for nulls); else tuned in inner CV."""
    fl = folds(g, k, seed=0)
    ncls = len(np.unique(y))
    P = np.zeros((len(y), ncls))
    chosen = []
    for i, (tr, te) in enumerate(fl):
        c = cs[i] if cs is not None else tune_c(X[tr], y[tr], g[tr], task)
        chosen.append(c)
        P[te] = fit_pred(X[tr], y[tr], X[te], c)
    return P, chosen


def design(D, arm, m):
    return np.concatenate([np.asarray(D[b][m], np.float32).reshape(m.sum(), -1) for b in BLOCKS[arm]], 1)


def cell_path(group, task, arm, tag=""):
    return f"{CELLS}/{group}__{task}__{arm}{tag}.npz"


def run_cell(D, group, task, arm, tag="", dry=False):
    p = cell_path(group, task, arm, tag)
    if os.path.exists(p) and not dry:
        z = np.load(p)
        return z["P"], list(z["cs"])
    m, y = task_view(D, task)
    X = design(D, arm, m)
    t = time.time()
    P, cs = cv_oof(X, y, D["person"][m], GROUPS[group][2], task)
    if not dry:
        tmp = p + ".tmp.npz"
        np.savez(tmp, P=P, cs=np.array(cs), y=y, person=D["person"][m])
        os.replace(tmp, p)
    print(f"{group} {task} {arm}: {metric(y, P, task):.4f}  C={cs}  {time.time()-t:.0f}s", flush=True)
    return P, cs


# ---------------- statistics on fixed OOF predictions ----------------
def boot_delta(y, Pa, Pb, person, task, n=N_BOOT, seed=7):
    """Person-cluster bootstrap of metric(Pa) - metric(Pb)."""
    rng = np.random.default_rng(seed)
    up = np.unique(person)
    idx = {u: np.where(person == u)[0] for u in up}
    out = []
    for _ in range(n):
        s = rng.choice(up, len(up), replace=True)
        ii = np.concatenate([idx[u] for u in s])
        if task != "stage5" and len(np.unique(y[ii])) < 2:
            continue
        out.append(metric(y[ii], Pa[ii], task) - metric(y[ii], Pb[ii], task))
    out = np.array(out)
    return dict(ci_lo=float(np.percentile(out, 2.5)), ci_hi=float(np.percentile(out, 97.5)),
                p_boot_le0=float((out <= 0).mean()), se=float(out.std()))


def per_person_delta(y, Pa, Pb, person, task):
    res = {}
    for u in np.unique(person):
        i = person == u
        try:
            res[u] = metric(y[i], Pa[i], task) - metric(y[i], Pb[i], task)
        except ValueError:
            res[u] = np.nan
    return res


def leave_k_out(y, Pa, Pb, person, task, contrib):
    """Drop the persons with the largest per-person delta (1 and 2) and recompute pooled delta."""
    order = sorted([u for u in contrib if np.isfinite(contrib[u])], key=lambda u: -contrib[u])
    out = {}
    for k in (1, 2):
        keep = ~np.isin(person, order[:k])
        out[f"drop{k}"] = metric(y[keep], Pa[keep], task) - metric(y[keep], Pb[keep], task)
        out[f"drop{k}_who"] = order[:k]
    loo = {u: metric(y[person != u], Pa[person != u], task) - metric(y[person != u], Pb[person != u], task)
           for u in np.unique(person)}
    out["loo_min"] = float(min(loo.values())); out["loo_max"] = float(max(loo.values()))
    return out


def ubm_shuffle_null(D, group, task, arm_full, arm_base, cs_full, Pbase, n=N_NULL, seed=11):
    """Null for the primary delta: permute UBM rows within person (breaks the UBM-label link, keeps the
    HANDz part and the UBM marginal distribution), refit at the per-fold C chosen in the real run."""
    m, y = task_view(D, task)
    person = D["person"][m]
    ubm_block = BLOCKS[arm_full][0]
    rest = [b for b in BLOCKS[arm_full][1:]]
    U = np.asarray(D[ubm_block][m], np.float32)
    R = np.concatenate([np.asarray(D[b][m], np.float32).reshape(m.sum(), -1) for b in rest], 1)
    base_score = metric(y, Pbase, task)
    rng = np.random.default_rng(seed)
    pidx = [np.where(person == u)[0] for u in np.unique(person)]
    perms = []
    for r in range(n):
        perm = np.arange(len(y))
        for ii in pidx:
            perm[ii] = rng.permutation(ii)
        perms.append(perm)
    def one(perm):
        X = np.concatenate([U[perm], R], 1)
        P, _ = cv_oof(X, y, person, GROUPS[group][2], task, cs=cs_full)
        return metric(y, P, task) - base_score
    from joblib import Parallel, delayed
    out = Parallel(n_jobs=NJOBS, verbose=5)(delayed(one)(pm) for pm in perms)
    return np.array(out)


def label_shuffle_null(D, group, task, arm, cs, n=N_NULL, seed=13):
    """Labels permuted within person; refit at fixed per-fold C. Null for the metric of `arm`."""
    m, y = task_view(D, task)
    person = D["person"][m]
    X = design(D, arm, m)
    rng = np.random.default_rng(seed)
    pidx = [np.where(person == u)[0] for u in np.unique(person)]
    ys = []
    for r in range(n):
        yy = y.copy()
        for ii in pidx:
            yy[ii] = y[rng.permutation(ii)]
        ys.append(yy)
    def one(yy):
        P, _ = cv_oof(X, yy, person, GROUPS[group][2], task, cs=cs)
        return metric(yy, P, task)
    from joblib import Parallel, delayed
    out = Parallel(n_jobs=NJOBS, verbose=5)(delayed(one)(yy) for yy in ys)
    return np.array(out)


def holm(p):
    p = np.asarray(p, float); o = np.argsort(p); adj = np.empty_like(p); run = 0
    for rank, i in enumerate(o):
        run = max(run, (len(p) - rank) * p[i]); adj[i] = min(1.0, run)
    return adj


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--part", default="main")
    ap.add_argument("--groups", nargs="*", default=list(GROUPS))
    a = ap.parse_args()
    os.makedirs(CELLS, exist_ok=True)
    for group in a.groups:
        D = load_group(group, a.dry)
        print(group, "n_epochs", len(D["y"]), "persons", len(np.unique(D["person"])), "recs", len(np.unique(D["rec"])), flush=True)
        old = GROUPS[group][1] == "old"
        if a.part == "main":
            arms = ARMS_ALL if old else ARMS_REF
            tasks = ["stage5", "n1", "waso"] if old else ["stage5"]
            if a.dry:
                arms, tasks = ["HANDz", "B+HANDz"], ["stage5", "waso"]
            from joblib import Parallel, delayed
            todo = [(t, arm) for t in tasks for arm in arms if a.dry or not os.path.exists(cell_path(group, t, arm))]
            Parallel(n_jobs=NJOBS, verbose=0)(delayed(run_cell)(D, group, t, arm, "", a.dry) for t, arm in todo)
        elif a.part == "null" and old:
            out = f"{ROOT}/results/null_{group}.npz"
            if os.path.exists(out):
                continue
            Pf, csf = run_cell(D, group, "stage5", "B+HANDz", dry=a.dry)
            Pb, _ = run_cell(D, group, "stage5", "HANDz", dry=a.dry)
            nu = ubm_shuffle_null(D, group, "stage5", "B+HANDz", "HANDz", csf, Pb, n=5 if a.dry else N_NULL)
            nl = label_shuffle_null(D, group, "stage5", "B+HANDz", csf, n=5 if a.dry else N_NULL)
            if not a.dry:
                np.savez(out + ".tmp.npz", ubm_shuffle=nu, label_shuffle=nl); os.replace(out + ".tmp.npz", out)
            print(group, "nulls", nu.mean(), nu.std(), nl.mean(), nl.std())
        elif a.part == "young_sub" and group == "YOUNG-B":
            # S1 size-matched: 20 random 12-person subsamples of YOUNG-B, 6 folds like OLD-B, refit HANDz and B+HANDz
            out = f"{ROOT}/results/young_sub.json"
            rng = np.random.default_rng(21)
            up = np.unique(D["person"])
            picks = [rng.choice(up, 12, replace=False) for _ in range(20)]  # all draws up front (resume-safe)
            res = {d["rep"]: d for d in (json.load(open(out)) if os.path.exists(out) else [])}
            def one(r):
                m = np.isin(D["person"], picks[r])
                Ds = {k: v[m] for k, v in D.items()}
                y = Ds["y"].astype(int)
                sc = {}
                for arm in ("HANDz", "B+HANDz"):
                    X = design(Ds, arm, np.ones(len(y), bool))
                    P = np.zeros((len(y), 5))
                    for tr, te in folds(Ds["person"], 6, seed=0):
                        P[te] = fit_pred(X[tr], y[tr], X[te], tune_c(X[tr], y[tr], Ds["person"][tr], "stage5"))
                    sc[arm] = metric(y, P, "stage5")
                return dict(rep=r, persons=list(map(str, picks[r])), handz=sc["HANDz"], b_handz=sc["B+HANDz"], delta=sc["B+HANDz"] - sc["HANDz"])
            from joblib import Parallel, delayed
            new = Parallel(n_jobs=NJOBS, verbose=5)(delayed(one)(r) for r in range(20) if r not in res)
            for d in new:
                res[d["rep"]] = d
            res = [res[k] for k in sorted(res)]
            json.dump(res, open(out + ".tmp", "w")); os.replace(out + ".tmp", out)
            print("young_sub deltas", [round(d["delta"], 4) for d in res], flush=True)


if __name__ == "__main__":
    main()
