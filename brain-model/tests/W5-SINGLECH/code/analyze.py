"""analyze.py <stage> [--dry]
stages: fit   every arm x condition x dataset (resumable; one file per job in RES/fits)
        null  shuffled-label null for the primary (NULL_REPS reps per dataset, resumable per rep)
        boot  bootstrap, tests, Holm, kills, verdict -> RES/*.json / *.csv
--dry: synthetic features with the same shapes (pipeline check without seeing any result).
Adapted from W4 UBMz sleep confirmation analyze.py: same probe, folds, bootstrap; new: conditions, +-2-epoch context,
label-free whole-night z statistics (100 evenly spaced epochs), TIME and EXG kill arms."""
import glob, json, os, sys, time, warnings
import numpy as np
warnings.filterwarnings("ignore")
os.environ["PYTHONWARNINGS"] = "ignore"
DRY = "--dry" in sys.argv
WORK = os.environ.get("W5_WORK", "DATA_DIR/data/work_w5sc")
RES = os.environ.get("W5_RES", "DATA_DIR/w5/results") + ("_dry" if DRY else "")
for s in ("fits", "null"):
    os.makedirs(f"{RES}/{s}", exist_ok=True)
DSETS = os.environ.get("W5_DSETS", "ds007181,ds005207").split(",")
NPROC = int(os.environ.get("W5_NPROC", "4"))
C0, K, NFOLD, CTX = 0.1, 5, 5, 2
STAGES = ["W", "N1", "N2", "N3", "REM"]
# condition -> block-name suffix in the npz; HAND of condition C also includes EXG (full montage with EOG/EMG)
COND = {"AF": "A_F", "AC": "A_C", "AP": "A_P", "B": "B", "C": "C", "H1": "H_1", "H2": "H_2"}
COND_DS = {"ds007181": ["AF", "AC", "AP", "B", "C"], "ds005207": ["AF", "AC", "B", "C"], "ds005555": ["H1"]}  # D2
BASE_ARMS = {
    "HAND": ["hand"], "HANDz": ["hand~z"],
    "UBM-b": ["ubm_b"], "UBMz-b": ["ubm_b~z"], "PERM-b": ["perm_b"], "PERMz-b": ["perm_b~z"],
    "UBM-s": ["ubm_s"], "UBMz-s": ["ubm_s~z"],
    "UBM-b+HANDz": ["ubm_b", "hand~z"], "UBMz-b+HANDz": ["ubm_b~z", "hand~z"],
    "PERM-b+HANDz": ["perm_b", "hand~z"], "PERMz-b+HANDz": ["perm_b~z", "hand~z"],
    "UBM-s+HANDz": ["ubm_s", "hand~z"], "UBMz-s+HANDz": ["ubm_s~z", "hand~z"],
}
KILL_ARMS = {"TIME": ["time"], "HANDz+TIME": ["hand~z", "time"], "UBMz-b+HANDz+TIME": ["ubm_b~z", "hand~z", "time"],
             "HANDz+EXGz": ["hand~z", "exg~z"], "UBMz-b+HANDz+EXGz": ["ubm_b~z", "hand~z", "exg~z"]}
KILL_COND = {"TIME": ["AF", "AC", "H1"], "HANDz+TIME": ["AF", "AC", "H1"], "UBMz-b+HANDz+TIME": ["AF", "AC", "H1"],
             "HANDz+EXGz": ["AF"], "UBMz-b+HANDz+EXGz": ["AF"]}


def arms_for(ds, cond):
    D = load(ds, cond)
    out = {a: b for a, b in BASE_ARMS.items() if all(x.split("~")[0] in D["blocks"] for x in b)}
    out.update({a: b for a, b in KILL_ARMS.items() if cond in KILL_COND[a] and all(x.split("~")[0] in D["blocks"] for x in b)})
    return out


# ------------------------------------------------------------------ data
def units(ds):
    if DRY:
        return [f"n{i:02d}" for i in range(int(os.environ.get("DRY_N", 0)) or {"ds007181": 59, "ds005207": 19, "ds005555": 40}[ds])]
    return sorted(os.path.basename(p)[:-4] for p in glob.glob(f"{WORK}/{ds}/sub-*.npz"))


def synth_night(ds, i):
    """synthetic night with the real layout. Signal: stage-dependent shift in a few dims of every block, plus an
    epoch-autocorrelated nuisance and a night offset (so z-scoring and context both matter)."""
    rng = np.random.default_rng([len(ds), i])
    n_ep = 900; y = np.repeat(rng.integers(-1, 5, n_ep // 10), 10)
    ev = np.zeros(n_ep, bool)
    for s in range(5):
        w = np.where(y == s)[0]; ev[rng.choice(w, min(40, len(w)), replace=False)] = True
    nt = np.zeros(n_ep, bool); nt[np.round(np.linspace(0, n_ep - 1, 100)).astype(int)] = True
    need = nt.copy()
    for k in range(-2, 3):
        need[np.clip(np.where(ev)[0] + k, 0, n_ep - 1)] = True
    idx = np.where(need)[0]
    d = dict(y_all=y, onset_all=np.arange(n_ep) * 30.0, is_eval_all=ev, is_night_all=nt, idx=idx)
    sets = {"ds007181": ["A_F", "A_C", "A_P", "B", "C"], "ds005207": ["A_F", "A_C", "B", "C"], "ds005555": ["H_1", "H_2"]}[ds]
    hd = {"A_F": 41, "A_C": 41, "A_P": 41, "B": 88, "C": 282, "H_1": 41, "H_2": 88}
    sig = np.eye(5)[np.maximum(y[idx], 0)] @ rng.normal(0, 1, (5, 6))
    for key in sets:
        dims = dict(hand=hd[key], ubm_b=768, perm_b=768, ubm_s=384)
        for b, v in dims.items():
            if b == "ubm_s" and key in ("B", "C", "A_P", "H_2"):
                continue
            if b == "perm_b" and key == "A_P":
                continue
            off = rng.normal(0, 1, v)
            d[f"{b}_{key}"] = (np.concatenate([sig * 0.3, rng.normal(0, 1, (len(idx), v - 6))], 1) + off).astype(np.float32)
    if ds != "ds005555":
        d["exg"] = (rng.normal(0, 1, (len(idx), 69)) + sig[:, :1] * 0.2).astype(np.float32)
    return d


def zstats(X, m):
    mu, sd = X[m].mean(0), X[m].std(0)
    return mu, np.maximum(sd, 1e-6)


def ctx_rows(idx, ev_full):
    """for each eval epoch, row positions (in idx order) of epochs e-2..e+2 (clipped at the record edges)."""
    n_ep = len(ev_full); pos = -np.ones(n_ep, int); pos[idx] = np.arange(len(idx))
    e = np.where(ev_full)[0]
    R = np.stack([pos[np.clip(e + k, 0, n_ep - 1)] for k in range(-CTX, CTX + 1)], 1)
    assert (R >= 0).all()
    return e, R


_DATA = {}


def load(ds, cond):
    """-> dict: y (n_eval,), g (n_eval,) night index, blocks: name -> (raw ctx, z ctx) arrays (n_eval, 5*dim)."""
    key = (ds, cond)
    if key in _DATA:
        return _DATA[key]
    us = units(ds); sfx = COND[cond]
    B, y, g, t = {}, [], [], []
    for i, u in enumerate(us):
        d = synth_night(ds, i) if DRY else np.load(f"{WORK}/{ds}/{u}.npz")
        idx = d["idx"]; evf = d["is_eval_all"]; ntf = d["is_night_all"]
        e, R = ctx_rows(idx, evf)
        zmask = ntf[idx]
        names = {"hand": f"hand_{sfx}", "ubm_b": f"ubm_b_{sfx}", "perm_b": f"perm_b_{sfx}", "ubm_s": f"ubm_s_{sfx}"}
        if cond == "C":
            names["hand"] = None  # built below: hand_C + exg
        files = set(d) if DRY else set(d.files)
        if cond == "AF" and "exg" in files:
            names["exg"] = "exg"
        for b, nm in names.items():
            if b == "hand" and cond == "C":
                X = np.concatenate([np.asarray(d["hand_C"], np.float64), np.asarray(d["exg"], np.float64)], 1)
            elif nm is None or nm not in files:
                continue
            else:
                X = np.asarray(d[nm], np.float64)
            mu, sd = zstats(X, zmask); Z = (X - mu) / sd
            B.setdefault(b, ([], []))
            B[b][0].append(X[R].reshape(len(e), -1).astype(np.float32))
            B[b][1].append(Z[R].reshape(len(e), -1).astype(np.float32))
        on = d["onset_all"]; tt = on[e] - on[0]; tot = max(on[-1] - on[0], 1.0)
        t.append(np.stack([tt / 3600.0, tt / tot, (tt / tot) ** 2], 1).astype(np.float32))
        y.append(d["y_all"][e]); g.append(np.full(len(e), i))
    out = dict(units=us, y=np.concatenate(y).astype(int), g=np.concatenate(g),
               blocks={b: (np.concatenate(v[0]), np.concatenate(v[1])) for b, v in B.items()})
    out["blocks"]["time"] = (np.concatenate(t), np.concatenate(t))
    assert (out["y"] >= 0).all()
    _DATA[key] = out
    return out


def design(ds, cond, arm):
    D = load(ds, cond)
    cols = [D["blocks"][b.split("~")[0]][1 if b.endswith("~z") else 0] for b in arms_for(ds, cond)[arm]]
    return np.concatenate(cols, 1)


def folds(n):
    perm = np.random.default_rng(2026).permutation(n)
    return [np.sort(perm[f::NFOLD]) for f in range(NFOLD)]


def fit_predict(Xtr, ytr, Xte, C=C0):  # W4 probe, unchanged
    from sklearn.linear_model import LogisticRegression
    from sklearn.preprocessing import StandardScaler
    sc = StandardScaler().fit(Xtr)
    m = LogisticRegression(C=C, class_weight="balanced", max_iter=3000)
    m.fit(sc.transform(Xtr), ytr)
    P = m.predict_proba(sc.transform(Xte))
    full = np.zeros((len(Xte), K)); full[:, m.classes_] = P
    return full.argmax(1).astype(np.int8)


def run_cv(ds, cond, arm, labels_seed=None):
    D = load(ds, cond); X = design(ds, cond, arm); y, g = D["y"], D["g"]
    nn = len(D["units"]); pred = np.full(len(y), -1, np.int8)
    for f, te_n in enumerate(folds(nn)):
        tr_n = np.setdiff1d(np.arange(nn), te_n); assert not set(tr_n) & set(te_n)
        te, tr = np.isin(g, te_n), np.isin(g, tr_n); ytr = y[tr].copy()
        if labels_seed is not None:  # permute labels within each training night (keeps its stage mix)
            r = np.random.default_rng([labels_seed, f, len(ds)]); gtr = g[tr]
            for u in np.unique(gtr):
                m = np.where(gtr == u)[0]; ytr[m] = ytr[r.permutation(m)]
        pred[te] = fit_predict(X[tr], ytr, X[te])
    assert (pred >= 0).all()
    return pred[None]


# ------------------------------------------------------------------ jobs
def fit_jobs():
    return [(ds, c, a) for ds in DSETS for c in COND_DS[ds] for a in arms_for(ds, c)]


def fpath(ds, c, a):
    return f"{RES}/fits/{ds}__{c}__{a}.npz"


def _fit_job(j):
    import threadpoolctl
    with threadpoolctl.threadpool_limits(1):
        t = time.time(); p = run_cv(*j)
        path = fpath(*j); np.savez(path + ".tmp.npz", pred=p); os.replace(path + ".tmp.npz", path)
    return j, time.time() - t


def stage_fit():
    from multiprocessing import Pool
    for ds in DSETS:
        for c in COND_DS[ds]:
            load(ds, c)
        D = load(ds, COND_DS[ds][0])
        np.savez(f"{RES}/meta_{ds}.npz", y=D["y"], g=D["g"], units=np.array(D["units"]))
    todo = [j for j in fit_jobs() if not os.path.exists(fpath(*j))]
    only = os.environ.get("W5_ONLY")  # operational ordering only (D3): run this subset of "cond:arm" first
    if only:
        keep = set(only.split(",")); todo = [j for j in todo if f"{j[1]}:{j[2]}" in keep]
    prio = {"AF": 0, "AC": 1, "C": 2, "B": 3, "AP": 4, "H1": 0, "H2": 1}
    todo.sort(key=lambda j: (prio[j[1]], "UBM" not in j[2] and "PERM" not in j[2]))
    print(len(todo), "fit jobs", flush=True)
    with Pool(NPROC) as pool:
        for j, dt in pool.imap_unordered(_fit_job, todo):
            print(time.strftime("%H:%M:%S"), "fit", j, "%.0fs" % dt, flush=True)


PRIM_COND = {"ds007181": "AF", "ds005207": "AF", "ds005555": "H1"}


def _null_job(dr):
    ds, r = dr
    import threadpoolctl
    from boot import kappa_from_conf, conf_by_night
    with threadpoolctl.threadpool_limits(1):
        c = PRIM_COND[ds]; D = load(ds, c); out = {}
        for arm in ("HANDz", "UBMz-b+HANDz"):
            p = run_cv(ds, c, arm, labels_seed=r + 1)[0]
            out[arm] = float(kappa_from_conf(conf_by_night(D["y"], p, D["g"]).sum(0)))
    res = dict(ds=ds, rep=r, kappa=out, delta=out["UBMz-b+HANDz"] - out["HANDz"])
    path = f"{RES}/null/{ds}_rep{r:03d}.json"; json.dump(res, open(path + ".tmp", "w")); os.replace(path + ".tmp", path)
    return res


def stage_null(reps):
    from multiprocessing import Pool
    for ds in DSETS:
        load(ds, PRIM_COND[ds])
    todo = [(ds, r) for r in range(reps) for ds in DSETS if not os.path.exists(f"{RES}/null/{ds}_rep{r:03d}.json")]
    print(len(todo), "null jobs", flush=True)
    with Pool(NPROC) as pool:
        for res in pool.imap_unordered(_null_job, todo):
            print(time.strftime("%H:%M:%S"), "null", res["ds"], res["rep"], round(res["delta"], 4), flush=True)


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    st = sys.argv[1]
    if st == "fit":
        stage_fit()
    elif st == "null":
        stage_null(int(os.environ.get("NULL_REPS", "200")))
    elif st == "boot":
        import boot
        boot.main(RES, DRY, DSETS)
