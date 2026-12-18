"""analyze.py <stage> [--dry]
stages: fit   all arms x z-source x N (resumable; one file per ds/arm/zsrc/N in RES/fits)
        null  shuffled-label null for the primary (200 reps per dataset, resumable per rep)
        xlab  bonus cross-lab transfer + lab identification
        boot  bootstrap, tests, Holm, kill tests, verdict inputs -> RES/*.json / *.csv
--dry: synthetic features with the same shapes (pipeline check without seeing any result)."""
import glob, json, os, sys, time, warnings
import numpy as np
warnings.filterwarnings("ignore")
os.environ["PYTHONWARNINGS"] = "ignore"
DRY = "--dry" in sys.argv
WORK = "DATA_DIR/data/work_w5"
RES = "DATA_DIR/w5/results" + ("_dry" if DRY else "")
for s in ("fits", "null", "xlab"):
    os.makedirs(f"{RES}/{s}", exist_ok=True)
DSETS = ["ds007181", "ds005207"]
NPROC = int(os.environ.get("W5_NPROC", "4"))
C0, K, NFOLD, NDRAW4 = 0.1, 5, 5, 20
STAGES = ["W", "N1", "N2", "N3", "REM"]
ARMS = {
    "HAND": ["hand"], "HANDz": ["hand~z"], "HAND+HANDz": ["hand", "hand~z"],
    "UBM-b": ["ubm_b"], "UBMz-b": ["ubm_b~z"], "PERM-b": ["perm_b"], "PERMz-b": ["perm_b~z"],
    "UBM-s": ["ubm_s"], "UBMz-s": ["ubm_s~z"],
    "UBM-b+HANDz": ["ubm_b", "hand~z"], "UBMz-b+HANDz": ["ubm_b~z", "hand~z"],
    "PERM-b+HANDz": ["perm_b", "hand~z"], "PERMz-b+HANDz": ["perm_b~z", "hand~z"],
    "UBM-s+HANDz": ["ubm_s", "hand~z"], "UBMz-s+HANDz": ["ubm_s~z", "hand~z"],
    "EXGz": ["exg~z"], "HANDz+EXGz": ["hand~z", "exg~z"], "UBMz-b+HANDz+EXGz": ["ubm_b~z", "hand~z", "exg~z"],
}
ZSRC = ["eval", "hour", "night"]   # eval = W4 replication (primary); hour = leak kill K3; night = label-free whole night
BLOCKS = ["hand", "exg", "ubm_s", "ubm_b", "perm_b"]


# ------------------------------------------------------------------ data
def units(ds):
    if DRY:
        return [f"n{i:02d}" for i in range(59 if ds == "ds007181" else 19)]
    return sorted(os.path.basename(p)[:-4] for p in glob.glob(f"{WORK}/{ds}/sub-*.npz"))


def synth_night(ds, i):
    rng = np.random.default_rng([len(ds), i])
    n = 400; y = rng.integers(-1, 5, n)
    is_eval = (y >= 0) & (rng.random(n) < 0.55); is_hour = np.arange(n) < 120; is_night = rng.random(n) < 0.25
    off = rng.normal(0, 1, 1)
    dims = dict(hand=158, exg=69, ubm_s=384, ubm_b=768, perm_b=768)
    sig = np.eye(5)[np.maximum(y, 0)] @ rng.normal(0, 1, (5, 8))
    d = {k: (np.concatenate([sig * 0.4, rng.normal(0, 1, (n, v - 8))], 1) + off).astype(np.float32) for k, v in dims.items()}
    d.update(y=y, is_eval=is_eval, is_hour=is_hour, is_night=is_night)
    return d


def zstats(X, m):
    mu, sd = X[m].mean(0), X[m].std(0)
    return mu, np.maximum(sd, 1e-6)


_DATA = {}


def load(ds):
    """-> dict: y (n,), g (n,) night index, raw blocks over scored (eval) windows, z blocks per source."""
    if ds in _DATA:
        return _DATA[ds]
    us = units(ds)
    B = {b: [] for b in BLOCKS}; Z = {(b, s): [] for b in BLOCKS for s in ZSRC}
    y, g = [], []
    for i, u in enumerate(us):
        d = synth_night(ds, i) if DRY else np.load(f"{WORK}/{ds}/{u}.npz")
        ev = d["is_eval"]
        src = dict(eval=ev, hour=d["is_hour"], night=d["is_night"])
        for b in BLOCKS:
            X = np.asarray(d[b], np.float64)
            B[b].append(X[ev].astype(np.float32))
            for s in ZSRC:
                mu, sd = zstats(X, src[s])
                Z[(b, s)].append(((X[ev] - mu) / sd).astype(np.float32))
        y.append(np.asarray(d["y"])[ev]); g.append(np.full(ev.sum(), i))
    out = dict(units=us, y=np.concatenate(y).astype(int), g=np.concatenate(g),
               raw={b: np.concatenate(v) for b, v in B.items()}, z={k: np.concatenate(v) for k, v in Z.items()})
    assert (out["y"] >= 0).all()
    _DATA[ds] = out
    return out


def design(ds, arm, zsrc):
    D = load(ds)
    cols = [D["z"][(b[:-2], zsrc)] if b.endswith("~z") else D["raw"][b] for b in ARMS[arm]]
    return np.concatenate(cols, 1)


def folds(n):
    perm = np.random.default_rng(2026).permutation(n)
    return [np.sort(perm[f::NFOLD]) for f in range(NFOLD)]


def draws4(train_nights, f):
    r = np.random.default_rng([2026, f])
    return [np.sort(r.choice(train_nights, 4, replace=False)) for _ in range(NDRAW4)]


# ------------------------------------------------------------------ probe (W4, unchanged)
def fit_predict(Xtr, ytr, Xte, C=C0):
    from sklearn.linear_model import LogisticRegression
    from sklearn.preprocessing import StandardScaler
    sc = StandardScaler().fit(Xtr)
    m = LogisticRegression(C=C, class_weight="balanced", max_iter=3000)
    m.fit(sc.transform(Xtr), ytr)
    P = m.predict_proba(sc.transform(Xte))
    full = np.zeros((len(Xte), K)); full[:, m.classes_] = P
    return full.argmax(1).astype(np.int8)


def run_cv(ds, arm, zsrc, N, labels_seed=None):
    """-> pred (n_draws, n_windows) int8; every window predicted by a model that never saw its night."""
    D = load(ds); X = design(ds, arm, zsrc); y, g = D["y"], D["g"]
    nn = len(D["units"]); F = folds(nn)
    nd = 1 if N == "all" else NDRAW4
    pred = np.full((nd, len(y)), -1, np.int8)
    for f, te_n in enumerate(F):
        tr_n = np.setdiff1d(np.arange(nn), te_n)
        assert not set(tr_n) & set(te_n)
        te = np.isin(g, te_n)
        dl = [tr_n] if N == "all" else draws4(tr_n, f)
        for di, d in enumerate(dl):
            tr = np.isin(g, d); ytr = y[tr].copy()
            if labels_seed is not None:  # permute labels within each training night (keeps its stage mix)
                r = np.random.default_rng([labels_seed, f, di, len(ds)]); gtr = g[tr]
                for u in np.unique(gtr):
                    m = np.where(gtr == u)[0]; ytr[m] = ytr[r.permutation(m)]
            pred[di, te] = fit_predict(X[tr], ytr, X[te])
    assert (pred >= 0).all()
    return pred


# ------------------------------------------------------------------ jobs
def fit_jobs():
    jobs = []
    for ds in DSETS:
        for arm, bl in ARMS.items():
            zs = ZSRC if any(b.endswith("~z") for b in bl) else ["eval"]
            for z in zs:
                for N in ("all", 4):
                    jobs.append((ds, arm, z, N))
    return jobs


def fpath(ds, arm, z, N):
    return f"{RES}/fits/{ds}__{arm}__{z}__N{N}.npz"


def _fit_job(j):
    import threadpoolctl
    with threadpoolctl.threadpool_limits(1):
        t = time.time(); p = run_cv(*j)
    path = fpath(*j); np.savez(path + ".tmp.npz", pred=p); os.replace(path + ".tmp.npz", path)
    return j, time.time() - t


def stage_fit():
    from multiprocessing import Pool
    todo = [j for j in fit_jobs() if not os.path.exists(fpath(*j))]
    # big (N=all) jobs first so the pool stays balanced
    todo.sort(key=lambda j: (j[3] != "all", j[0] != "ds007181"))
    print(len(todo), "fit jobs", flush=True)
    for ds in DSETS:
        load(ds)
        np.savez(f"{RES}/meta_{ds}.npz", y=_DATA[ds]["y"], g=_DATA[ds]["g"], units=np.array(_DATA[ds]["units"]))
    with Pool(NPROC) as pool:
        for j, dt in pool.imap_unordered(_fit_job, todo):
            print(time.strftime("%H:%M:%S"), "fit", j, "%.0fs" % dt, flush=True)


def _null_job(dr):
    ds, r = dr
    import threadpoolctl
    from boot import kappa_from_conf, conf_by_night
    with threadpoolctl.threadpool_limits(1):
        D = load(ds); out = {}
        for arm in ("HANDz", "UBMz-b+HANDz"):
            p = run_cv(ds, arm, "eval", "all", labels_seed=r + 1)[0]
            out[arm] = float(kappa_from_conf(conf_by_night(D["y"], p, D["g"]).sum(0)))
    res = dict(ds=ds, rep=r, kappa=out, delta=out["UBMz-b+HANDz"] - out["HANDz"])
    path = f"{RES}/null/{ds}_rep{r:03d}.json"; json.dump(res, open(path + ".tmp", "w")); os.replace(path + ".tmp", path)
    return res


def stage_null(reps):
    from multiprocessing import Pool
    for ds in DSETS:
        load(ds)
    todo = [(ds, r) for r in range(reps) for ds in DSETS if not os.path.exists(f"{RES}/null/{ds}_rep{r:03d}.json")]
    print(len(todo), "null jobs", flush=True)
    with Pool(NPROC) as pool:
        for res in pool.imap_unordered(_null_job, todo):
            print(time.strftime("%H:%M:%S"), "null", res["ds"], res["rep"], round(res["delta"], 4), flush=True)


# ------------------------------------------------------------------ bonus: cross-lab + lab identification
XLAB_ARMS = [("HANDz", "eval"), ("UBM-b+HANDz", "eval"), ("UBMz-b+HANDz", "eval"), ("PERMz-b+HANDz", "eval"),
             ("HANDz", "hour"), ("UBMz-b+HANDz", "hour"), ("UBM-b", "eval"), ("UBMz-b", "eval"), ("UBMz-b", "hour")]
LABID = [("HAND", "eval"), ("HANDz", "eval"), ("UBM-b", "eval"), ("UBMz-b", "eval"), ("UBMz-b", "hour"),
         ("PERM-b", "eval"), ("PERMz-b", "eval")]


def _xlab_job(j):
    import threadpoolctl
    kind = j[0]
    with threadpoolctl.threadpool_limits(1):
        if kind == "transfer":
            _, arm, z, src, dst = j
            p = fit_predict(design(src, arm, z), load(src)["y"], design(dst, arm, z))
            path = f"{RES}/xlab/transfer__{arm}__{z}__{src}__to__{dst}.npz"; np.savez(path + ".tmp.npz", pred=p); os.replace(path + ".tmp.npz", path)
            return j
        _, arm, z = j  # lab identification: grouped 5-fold over nights of both datasets
        from sklearn.linear_model import LogisticRegression
        from sklearn.preprocessing import StandardScaler
        from sklearn.metrics import roc_auc_score
        X = np.concatenate([design(ds, arm, z) for ds in DSETS])
        lab = np.concatenate([np.full(len(load(ds)["y"]), i) for i, ds in enumerate(DSETS)])
        night = np.concatenate([load(ds)["g"] + 1000 * i for i, ds in enumerate(DSETS)])
        un = np.unique(night); perm = np.random.default_rng(2026).permutation(len(un))
        score = np.zeros(len(lab))
        for f in range(NFOLD):
            te = np.isin(night, un[perm[f::NFOLD]])
            sc = StandardScaler().fit(X[~te])
            m = LogisticRegression(C=C0, class_weight="balanced", max_iter=3000).fit(sc.transform(X[~te]), lab[~te])
            score[te] = m.predict_proba(sc.transform(X[te]))[:, 1]
        res = dict(arm=arm, zsrc=z, auc=float(roc_auc_score(lab, score)))
        path = f"{RES}/xlab/labid__{arm}__{z}.json"; json.dump(res, open(path + ".tmp", "w")); os.replace(path + ".tmp", path)
        return j


def stage_xlab():
    from multiprocessing import Pool
    for ds in DSETS:
        load(ds)
    jobs = [("transfer", a, z, s, d) for a, z in XLAB_ARMS for s, d in (DSETS, DSETS[::-1])] + [("labid", a, z) for a, z in LABID]
    todo = [j for j in jobs if not os.path.exists(
        f"{RES}/xlab/transfer__{j[1]}__{j[2]}__{j[3]}__to__{j[4]}.npz" if j[0] == "transfer" else f"{RES}/xlab/labid__{j[1]}__{j[2]}.json")]
    with Pool(NPROC) as pool:
        for j in pool.imap_unordered(_xlab_job, todo):
            print(time.strftime("%H:%M:%S"), "xlab", j, flush=True)


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    st = sys.argv[1]
    if st == "fit":
        stage_fit()
    elif st == "null":
        stage_null(int(os.environ.get("NULL_REPS", "200")))
    elif st == "xlab":
        stage_xlab()
    elif st == "boot":
        import boot
        boot.main(RES, DRY)
