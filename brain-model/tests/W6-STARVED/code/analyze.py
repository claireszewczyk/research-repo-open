"""analyze.py <lab> <stage>   stage: curves | null
curves: learning curves for every arm x probe x N x draw; stores per-test-person confusion matrices.
null:   night-shuffle null for the primary contrast with the frozen primary probe.
Prereg: docs/preregistration.md (sections 3-7)."""
import glob, json, os, sys, time
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
WORK = os.environ.get("W6_WORK", "DATA_DIR/data/work_w6")
OUT = os.environ.get("W6_OUT", "DATA_DIR/w6/out")
N_DRAWS = int(os.environ.get("N_DRAWS", "50"))
N_NULL = int(os.environ.get("N_NULL", "200"))
NULL_DRAWS = int(os.environ.get("NULL_DRAWS", "10"))
NS = [1, 3, 5, 10]
LGBM_ARMS = ["HANDz", "UBMz-b+HANDz", "PERMz-b+HANDz", "RPz+HANDz", "HANDz+EXGz", "UBMz-b+HANDz+EXGz"]  # D1
LGBM_DRAWS = 10  # D1
os.makedirs(OUT, exist_ok=True)

ARMS = {
    "HAND": ["hand"], "HANDz": ["handz"],
    "UBM-s": ["ubm_s"], "UBM-b": ["ubm_b"], "UBMz-s": ["ubm_sz"], "UBMz-b": ["ubm_bz"],
    "PERMz-s": ["perm_sz"], "PERMz-b": ["perm_bz"],
    "UBMz-b+HANDz": ["ubm_bz", "handz"], "UBMz-s+HANDz": ["ubm_sz", "handz"],
    "PERMz-b+HANDz": ["perm_bz", "handz"], "PERMz-s+HANDz": ["perm_sz", "handz"],
    "RPz+HANDz": ["rpz", "handz"], "TIMEz+HANDz": ["timez", "handz"],
    "HANDz+EXGz": ["handz", "exgz"], "UBMz-b+HANDz+EXGz": ["ubm_bz", "handz", "exgz"],
}


def zrec(X, rec):
    """z per recording over ALL built epochs of that recording, labels ignored (prereg 3)."""
    Z = np.empty_like(X, dtype=np.float32)
    for r in np.unique(rec):
        m = rec == r
        mu, sd = X[m].mean(0), X[m].std(0)
        Z[m] = (X[m] - mu) / np.where(sd > 1e-8, sd, 1.0)
    return Z


def load(lab):
    fs = sorted(glob.glob(f"{WORK}/{lab}/*.npz"))
    B = {k: [] for k in ["hand", "exg", "ubm_s", "ubm_b", "perm_s", "perm_b", "y", "rec", "person", "time"]}
    for i, f in enumerate(fs):
        d = np.load(f)
        n = len(d["y"])
        for k in ["hand", "exg", "ubm_s", "ubm_b", "perm_s", "perm_b"]:
            B[k].append(d[k])
        B["y"].append(d["y"]); B["rec"].append(np.full(n, i)); B["person"].append(np.full(n, str(d["person"]), dtype=object))
        on = d["onset"] - d["onset"].min(); frac = on / max(on.max(), 1.0)
        B["time"].append(np.stack([frac, on / 60.0, frac ** 2], 1))
    B = {k: np.concatenate(v) for k, v in B.items()}
    rec = B["rec"]
    F = {"hand": B["hand"], "handz": zrec(B["hand"], rec), "exgz": zrec(B["exg"], rec),
         "ubm_s": B["ubm_s"], "ubm_b": B["ubm_b"], "ubm_sz": zrec(B["ubm_s"], rec), "ubm_bz": zrec(B["ubm_b"], rec),
         "perm_sz": zrec(B["perm_s"], rec), "perm_bz": zrec(B["perm_b"], rec), "timez": zrec(B["time"], rec)}
    R = np.random.default_rng(11).standard_normal((B["hand"].shape[1], B["ubm_b"].shape[1])) / np.sqrt(B["hand"].shape[1])
    F["rpz"] = zrec((B["hand"] @ R).astype(np.float32), rec)
    return F, B["y"].astype(int), B["person"], rec, len(fs)


def split(persons):
    P = sorted(set(persons))
    nt = int(np.ceil(0.3 * len(P)))
    test = sorted(np.random.default_rng(0).choice(P, nt, replace=False).tolist())
    pool = [p for p in P if p not in test]
    return test, pool


def draws(pool, y, persons, classes, n_draws):
    out = {}
    skips = 0
    for N in NS:
        Ne = min(N, len(pool)); lst = []
        for dr in range(n_draws):
            rng = np.random.default_rng(1000 * N + dr)
            for _ in range(20):
                ch = sorted(rng.choice(pool, Ne, replace=False).tolist())
                m = np.isin(persons, ch) & (y >= 0)
                if set(np.unique(y[m])) == set(classes):
                    break
                skips += 1
            lst.append(ch)
        out[N] = lst
    return out, skips


def make_probe(kind):
    if kind == "LR":
        return lambda: LogisticRegression(C=0.1, max_iter=2000)
    import lightgbm as lgb
    return lambda: lgb.LGBMClassifier(num_leaves=15, n_estimators=200, learning_rate=0.05, min_child_samples=20,
                                      subsample=0.8, subsample_freq=1, colsample_bytree=0.5, random_state=0,
                                      verbose=-1, n_jobs=int(os.environ.get("NTHREADS", "4")))


def fit_predict(kind, Xtr, ytr, Xte):
    if kind == "LR":
        sc = StandardScaler().fit(Xtr); Xtr, Xte = sc.transform(Xtr), sc.transform(Xte)
    m = make_probe(kind)(); m.fit(Xtr, ytr)
    return m.predict(Xte)


def conf_by_person(yte, pred, pte, tests, K):
    C = np.zeros((len(tests), K, K), np.int32)
    for i, p in enumerate(tests):
        m = pte == p
        np.add.at(C[i], (yte[m], pred[m]), 1)
    return C


def kappa(C):
    """C (..., K, K) -> Cohen's kappa."""
    n = C.sum((-1, -2)).astype(float)
    po = np.trace(C, axis1=-2, axis2=-1) / n
    pe = (C.sum(-1) * C.sum(-2)).sum(-1) / n ** 2
    return (po - pe) / (1 - pe)


def curves(lab):
    F, y, persons, rec, nrec = load(lab)
    classes = sorted(np.unique(y[y >= 0])); K = len(classes)
    ymap = {c: i for i, c in enumerate(classes)}; yy = np.array([ymap.get(v, -1) for v in y])
    tests, pool = split(persons)
    dd, skips = draws(pool, yy, persons, list(range(K)), N_DRAWS)
    te = np.isin(persons, tests) & (yy >= 0)
    pte, yte = persons[te], yy[te]
    meta = dict(lab=lab, n_rec=nrec, n_persons=len(set(persons)), tests=tests, pool=pool, classes=[int(c) for c in classes],
                class_counts={int(c): int((y == c).sum()) for c in classes}, n_test_epochs=int(te.sum()),
                n_unscored=int((y < 0).sum()), redraw_skips=skips,
                dims={k: int(v.shape[1]) for k, v in F.items()}, draws={str(k): v for k, v in dd.items()})
    json.dump(meta, open(f"{OUT}/{lab}_meta.json", "w"), indent=1)
    probes = os.environ.get("PROBES", "LR,LGBM").split(",")
    for kind in probes:
        path = f"{OUT}/{lab}_curves_{kind}.npz"
        if os.path.exists(path):
            continue
        arms_k = ARMS if kind == "LR" else {k: ARMS[k] for k in LGBM_ARMS}
        nd = N_DRAWS if kind == "LR" else min(LGBM_DRAWS, N_DRAWS)
        C = np.zeros((len(arms_k), len(NS), nd, len(tests), K, K), np.int32)
        t0 = time.time()
        for a, (arm, blocks) in enumerate(arms_k.items()):
            X = np.concatenate([F[b] for b in blocks], 1)
            Xte = X[te]
            for j, N in enumerate(NS):
                for dr, ch in enumerate(dd[N][:nd]):
                    if dr > 0 and len(pool) <= N:
                        C[a, j, dr] = C[a, j, 0]; continue          # only one distinct draw when pool <= N
                    tr = np.isin(persons, ch) & (yy >= 0)
                    pred = fit_predict(kind, X[tr], yy[tr], Xte)
                    C[a, j, dr] = conf_by_person(yte, pred, pte, tests, K)
            k1 = kappa(C[a].sum(2)).mean(1)
            print(lab, kind, arm, "kappa by N", np.round(k1, 3), f"{time.time() - t0:.0f}s", flush=True)
        np.savez(path, C=C, arms=np.array(list(arms_k)), NS=np.array(NS), tests=np.array(tests))


def null(lab, kind):
    F, y, persons, rec, nrec = load(lab)
    classes = sorted(np.unique(y[y >= 0])); K = len(classes)
    ymap = {c: i for i, c in enumerate(classes)}; yy = np.array([ymap.get(v, -1) for v in y])
    tests, pool = split(persons)
    dd, _ = draws(pool, yy, persons, list(range(K)), NULL_DRAWS)
    te = np.isin(persons, tests) & (yy >= 0)
    pte, yte = persons[te], yy[te]
    XA = np.concatenate([F["ubm_bz"], F["handz"]], 1); XB = F["handz"]
    sh = os.environ.get("NULL_SHARD")                 # "i/n": this process does reps i, i+n, ... (same seeds)
    si, sn = (int(v) for v in sh.split("/")) if sh else (0, 1)
    path = f"{OUT}/{lab}_null_{kind}" + (f"_s{si}of{sn}" if sh else "") + ".npy"
    res = list(np.load(path)) if os.path.exists(path) else []
    mine = list(range(si, N_NULL, sn))
    t0 = time.time()
    for rep in mine[len(res):]:
        rng = np.random.default_rng(50000 + rep)
        ys = yy.copy()
        for r in np.unique(rec):                     # permute labels within each recording (training side only used)
            m = np.where((rec == r) & (yy >= 0))[0]
            ys[m] = yy[rng.permutation(m)]
        diffs = []
        for N in [1, 3, 5]:
            for ch in dd[N]:
                tr = np.isin(persons, ch) & (ys >= 0)
                if len(np.unique(ys[tr])) < K:
                    continue
                ka = kappa(conf_by_person(yte, fit_predict(kind, XA[tr], ys[tr], XA[te]), pte, tests, K).sum(0))
                kb = kappa(conf_by_person(yte, fit_predict(kind, XB[tr], ys[tr], XB[te]), pte, tests, K).sum(0))
                diffs.append(ka - kb)
        res.append(np.mean(diffs))
        np.save(path, np.array(res)); print(lab, "null rep", rep + 1, f"{time.time() - t0:.0f}s", flush=True)
    np.save(path, np.array(res))


def decide(lab="hmc"):
    """prereg 6: HANDz at N = 3, LR vs LGBM, 50 draws each -> primary probe."""
    F, y, persons, rec, nrec = load(lab)
    classes = sorted(np.unique(y[y >= 0])); K = len(classes)
    ymap = {c: i for i, c in enumerate(classes)}; yy = np.array([ymap.get(v, -1) for v in y])
    tests, pool = split(persons)
    dd, _ = draws(pool, yy, persons, list(range(K)), N_DRAWS)
    te = np.isin(persons, tests) & (yy >= 0)
    out = {}
    for kind in ["LR", "LGBM"]:
        ks = []
        for ch in dd[3]:
            tr = np.isin(persons, ch) & (yy >= 0)
            ks.append(kappa(conf_by_person(yy[te], fit_predict(kind, F["handz"][tr], yy[tr], F["handz"][te]), persons[te], tests, K).sum(0)))
        out[kind] = dict(mean=float(np.mean(ks)), sd=float(np.std(ks)), kappas=[float(k) for k in ks])
        print(kind, out[kind]["mean"], flush=True)
    out["primary_probe"] = max(["LR", "LGBM"], key=lambda k: out[k]["mean"])
    json.dump(out, open(f"{OUT}/probe_decision.json", "w"), indent=1)
    print("PRIMARY PROBE:", out["primary_probe"])


if __name__ == "__main__":
    lab, stage = sys.argv[1], sys.argv[2]
    if stage == "decide":
        decide(lab)
    elif stage == "curves":
        curves(lab)
    else:
        null(lab, sys.argv[3])
