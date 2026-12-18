"""analyze.py <stage> [--dry]
stages:
  fit   : learning curves for every arm / task / C (resumable, one file per task-arm-C in RES/fits)
  null  : shuffled-label null on the primary (200 reps, resumable per rep)
  attn  : secondary S7 attention pooling (if time allows)
  boot  : hierarchical bootstrap, tests, Holm, verdict inputs -> results/*.json, *.csv
--dry   : synthetic features instead of real ones (pipeline check without seeing results)
"""
import glob, json, os, sys, time, warnings
import numpy as np
warnings.filterwarnings("ignore")
os.environ["PYTHONWARNINGS"] = "ignore"

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
DRY = "--dry" in sys.argv
WORK = "DATA_DIR/data/work_w4"
RES = "DATA_DIR/w4/results" + ("_dry" if DRY else "")
os.makedirs(f"{RES}/fits", exist_ok=True); os.makedirs(f"{RES}/null", exist_ok=True)

TASKS = ["sleep", "eoec", "mi"]
RUN_TASKS = os.environ.get("W4_TASKS", ",".join(TASKS)).split(",")
NPROC = int(os.environ.get("W4_NPROC", "4"))
N_TEST = dict(sleep=20, eoec=20, mi=35)
METRIC = dict(sleep="kappa", eoec="auc", mi="auc")
NS = [1, 2, 4, 8, 16, "all"]
NDRAW = {1: 40, 2: 40, 4: 40, 8: 20, 16: 20, "all": 1}
if DRY:
    NDRAW = {1: 4, 2: 4, 4: 4, 8: 2, 16: 2, "all": 1}
C0 = 0.1
ARMS = {
    "HAND": ["hand"], "HANDz": ["handz"],
    "UBM-s": ["ubm_s"], "UBM-b": ["ubm_b"], "PERM-s": ["perm_s"], "PERM-b": ["perm_b"],
    "UBM-s+HANDz": ["ubm_s", "handz"], "UBM-b+HANDz": ["ubm_b", "handz"],
    "PERM-s+HANDz": ["perm_s", "handz"], "PERM-b+HANDz": ["perm_b", "handz"],
    "RF-HANDz": ["handz", "rf"],
    "HAND+UBM-b": ["hand", "ubm_b"], "UBMz-b+HANDz": ["ubmz_b", "handz"],
    # post-hoc exploratory (deviation D4)
    "PERMz-b+HANDz": ["permz_b", "handz"], "UBMz-b": ["ubmz_b"], "PERMz-b": ["permz_b"],
}
SENS_ARMS = ["HANDz", "UBM-b+HANDz", "PERM-b+HANDz", "RF-HANDz"]
SENS_C = [0.01, 1.0]


# ---------------------------------------------------------------- data
def zscore_by(X, g):
    out = np.empty_like(X)
    for u in np.unique(g):
        m = g == u
        mu, sd = X[m].mean(0), X[m].std(0)
        out[m] = (X[m] - mu) / np.maximum(sd, 1e-6)
    return out


def load_task(task):
    if DRY:
        return synth_task(task)
    units = [l.strip() for l in open(f"DATA_DIR/w4/meta/units_{task}.txt") if l.strip()]
    blocks = {k: [] for k in ("hand", "ubm_s", "ubm_b", "perm_s", "perm_b")}
    y, g, ok = [], [], []
    for u in units:
        p = f"{WORK}/{task}/{u}.npz"
        if not os.path.exists(p):
            continue
        d = np.load(p)
        h = d["hand"] if task != "mi" else np.concatenate([d["hand"], d["erd"]], 1)
        blocks["hand"].append(h)
        for k in ("ubm_s", "ubm_b", "perm_s", "perm_b"):
            blocks[k].append(d[k])
        y.append(d["y"]); g.append(np.full(len(d["y"]), len(ok))); ok.append(u)
    B = {k: np.concatenate(v).astype(np.float32) for k, v in blocks.items()}
    return B, np.concatenate(y).astype(int), np.concatenate(g), ok


def synth_task(task):
    rng = np.random.default_rng(len(task))
    npers = dict(sleep=56, eoec=60, mi=105)[task]
    K = 5 if task == "sleep" else 2
    per = dict(sleep=180, eoec=40, mi=45)[task]
    y = rng.integers(0, K, npers * per); g = np.repeat(np.arange(npers), per)
    off = rng.normal(0, 1, (npers, 1))
    sig = np.eye(K)[y] @ rng.normal(0, 1, (K, 8))
    def mk(d, s):
        return (np.concatenate([sig * s, rng.normal(0, 1, (len(y), d - 8))], 1) + off[g]).astype(np.float32)
    B = dict(hand=mk(150, 0.6), ubm_s=mk(384, 0.5), ubm_b=mk(768, 0.55), perm_s=mk(384, 0.2), perm_b=mk(768, 0.2))
    return B, y, g, [f"p{i}" for i in range(npers)]


def add_derived(B, g):
    B["handz"] = zscore_by(B["hand"], g)
    B["ubmz_b"] = zscore_by(B["ubm_b"], g)
    B["permz_b"] = zscore_by(B["perm_b"], g)
    rng = np.random.default_rng(11)
    d = B["handz"].shape[1]
    W = rng.normal(0, 1 / np.sqrt(d), (d, 768)).astype(np.float32); b = rng.normal(0, 1, 768).astype(np.float32)
    B["rf"] = np.maximum(B["handz"] @ W + b, 0)
    return B


def split(task, npers):
    perm = np.random.default_rng(2026).permutation(npers)
    test = np.sort(perm[:N_TEST[task]]); pool = np.sort(perm[N_TEST[task]:])
    assert not set(test) & set(pool)
    draws = {}
    for N in NS:
        if N == "all":
            draws[N] = [pool]
        else:
            r = np.random.default_rng(1000 + N)
            draws[N] = [np.sort(r.choice(pool, N, replace=False)) for _ in range(NDRAW[N])]
    return test, pool, draws


# ---------------------------------------------------------------- probe
def fit_predict(Xtr, ytr, Xte, K, C):
    from sklearn.linear_model import LogisticRegression
    from sklearn.preprocessing import StandardScaler
    sc = StandardScaler().fit(Xtr)
    m = LogisticRegression(C=C, class_weight="balanced", max_iter=3000)
    m.fit(sc.transform(Xtr), ytr)
    P = m.predict_proba(sc.transform(Xte))
    if K == 2:
        return P[:, list(m.classes_).index(1)] if len(m.classes_) == 2 else np.full(len(Xte), 0.5)
    full = np.zeros((len(Xte), K)); full[:, m.classes_] = P
    return full


def conf_per_person(y, P, gte, test, K=5):
    pred = P.argmax(1)
    out = np.zeros((len(test), K, K), np.int32)
    for i, u in enumerate(test):
        m = gte == u
        np.add.at(out[i], (y[m], pred[m]), 1)
    return out


def kappa_from_conf(Cm):
    """Cm (..., K, K) -> Cohen's kappa."""
    n = Cm.sum((-1, -2))
    po = np.trace(Cm, axis1=-2, axis2=-1) / n
    pe = (Cm.sum(-1) * Cm.sum(-2)).sum(-1) / n ** 2
    return (po - pe) / (1 - pe)


def balacc_from_conf(Cm):
    rows = Cm.sum(-1)
    rec = np.where(rows > 0, np.diagonal(Cm, axis1=-2, axis2=-1) / np.maximum(rows, 1), np.nan)
    return np.nanmean(rec, -1)


def auc(y, s):
    from sklearn.metrics import roc_auc_score
    return float(roc_auc_score(y, s))


def _job(args):
    task, arm, C, labels_seed, draw_subset = args
    import threadpoolctl
    with threadpoolctl.threadpool_limits(1):
        return run_curve(task, arm, C, labels_seed, draw_subset)


_CACHE = {}


def task_data(task):
    if task not in _CACHE:
        B, y, g, units = load_task(task)
        B = add_derived(B, g)
        test, pool, draws = split(task, len(units))
        _CACHE[task] = (B, y, g, units, test, pool, draws)
    return _CACHE[task]


def run_curve(task, arm, C, labels_seed=None, draw_subset=None):
    """Returns dict N -> list over draws of test predictions (binary scores or per-person confusion)."""
    B, y, g, units, test, pool, draws = task_data(task)
    K = 5 if task == "sleep" else 2
    X = np.concatenate([B[k] for k in ARMS[arm]], 1)
    te = np.isin(g, test)
    out = {}
    Ns = NS if draw_subset is None else [1, 2, 4]
    for N in Ns:
        dl = draws[N] if draw_subset is None else draws[N][:draw_subset]
        res = []
        for di, d in enumerate(dl):
            tr = np.isin(g, d)
            ytr = y[tr].copy()
            if labels_seed is not None:   # shuffled-label null: permute labels within each training person
                r = np.random.default_rng([labels_seed, di, N if N != "all" else 99, len(task)])
                gtr = g[tr]
                for u in np.unique(gtr):
                    m = np.where(gtr == u)[0]; ytr[m] = ytr[r.permutation(m)]
            P = fit_predict(X[tr], ytr, X[te], K, C)
            if K == 2:
                res.append(P.astype(np.float32))
            else:
                res.append(conf_per_person(y[te], P, g[te], test))
        out[str(N)] = np.stack(res)
    return out


def point_score(task, preds):
    B, y, g, units, test, pool, draws = task_data(task)
    te = np.isin(g, test)
    if task == "sleep":
        return kappa_from_conf(preds.sum(1))  # (draws,)
    return np.array([auc(y[te], p) for p in preds])


# ---------------------------------------------------------------- stages
def stage_fit():
    from multiprocessing import Pool
    jobs = []
    for task in RUN_TASKS:
        for arm in ARMS:
            jobs.append((task, arm, C0))
        for arm in SENS_ARMS:
            for C in SENS_C:
                jobs.append((task, arm, C))
    todo = [j for j in jobs if not os.path.exists(f"{RES}/fits/{j[0]}__{j[1]}__C{j[2]}.npz")]
    print(len(todo), "curves to fit", flush=True)
    for task in RUN_TASKS:   # warm cache in parent (fork shares memory)
        task_data(task)
    with Pool(NPROC) as pool:
        for j, out in zip(todo, pool.imap(_job, [(t, a, c, None, None) for t, a, c in todo])):
            p = f"{RES}/fits/{j[0]}__{j[1]}__C{j[2]}.npz"
            np.savez(p + ".tmp.npz", **out); os.replace(p + ".tmp.npz", p)
            print(time.strftime("%H:%M:%S"), "fit", j, flush=True)


def aulc(s1, s2, s4):
    return (s1 + 2 * s2 + s4) / 4


def stage_null(reps=200):
    from multiprocessing import Pool
    for task in RUN_TASKS:
        task_data(task)
    todo = [(t, r) for t in RUN_TASKS for r in range(reps) if not os.path.exists(f"{RES}/null/{t}_rep{r:03d}.json")]
    print(len(todo), "null task-reps to run", flush=True)
    with Pool(NPROC) as pool:
        for (t, r), res in zip(todo, pool.imap(_null_rep, todo)):
            p = f"{RES}/null/{t}_rep{r:03d}.json"
            json.dump(res, open(p + ".tmp", "w")); os.replace(p + ".tmp", p)
            print(time.strftime("%H:%M:%S"), "null", t, r, res["delta"], flush=True)


def _null_rep(tr):
    task, r = tr
    import threadpoolctl
    with threadpoolctl.threadpool_limits(1):
        a = {}
        for arm in ("HANDz", "UBM-b+HANDz"):
            cur = run_curve(task, arm, C0, labels_seed=r + 1, draw_subset=20)
            s = {N: float(point_score(task, cur[str(N)]).mean()) for N in (1, 2, 4)}
            a[arm] = aulc(s[1], s[2], s[4])
    return dict(task=task, rep=r, delta=a["UBM-b+HANDz"] - a["HANDz"], aulc=a)


if __name__ == "__main__":
    st = sys.argv[1]
    if st == "fit":
        stage_fit()
    elif st == "null":
        stage_null(int(os.environ.get("NULL_REPS", "200")))
    elif st == "boot":
        import boot
        boot.main(RES, DRY)
