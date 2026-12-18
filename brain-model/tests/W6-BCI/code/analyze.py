"""W6 BCI few-trial calibration: k-shot within-subject evaluation.

python analyze.py <mode> <dataset> [--subs a,b] [--arms x,y] [--workers 4]
modes:
  main    all HAND + UBM + PERM (+combo) arms, early->late split, k-shot draws (30)
  null    shuffled-label null for the frozen primary arms (200 reps, 1 draw/rep)
  random  random (interleaved) split, k=10, frozen primary arms   (drift check)
  kill    frozen primary arms on the kill montage (frontal + temporal removed)
  twin    ds007221 EOG/EMG-only classifier (boring twin)
  warm    warm start: other subjects' trials pooled + the subject's k trials (z features, LR)
Per-subject results are cached in results/raw/<mode>/<dataset>/<sub>.csv (atomic), so reruns resume.
"""
import argparse
import glob
import json
import os
import sys
import warnings
import zlib

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
W6 = "DATA_DIR/w6"
KS = {"ds004362": [2, 5, 10], "ds007221": [2, 5, 10, 20], "ds006593": [2, 5, 10, 20],
      "synth_mi": [2, 5, 10], "synth_erp": [2, 5, 10]}
NDRAW = 30
HAND_MI = ["csp", "fbcsp", "ts", "mdm"]
HAND_ERP = ["xdts", "wm"]
UBM_ARMS = [f"{s}_{r}{z}" for s in ("small", "base") for r in ("tm", "ch", "tt") for z in ("", "z")]


def kind(ds):
    return "erp" if ds in ("ds006593", "synth_erp") else "mi"


def seed(*a):
    return zlib.crc32(("|".join(map(str, a))).encode())


# ------------------------------------------------------------------ data
def load(ds, sub):
    from pyriemann.utils.base import invsqrtm
    from pyriemann.utils.mean import mean_riemann
    z = np.load(f"{W6}/cache/{ds}/{sub}.npz", allow_pickle=True)
    S = {k: z[k] for k in z.files}
    S["y"] = S["y"].astype(int)
    if kind(ds) == "mi":
        cov = S["cov"].astype(np.float64)
        rc = np.empty_like(cov)
        for b in range(cov.shape[1]):
            iM = invsqrtm(mean_riemann(cov[:, b]))  # label-free, all trials of the subject
            rc[:, b] = iM @ cov[:, b] @ iM
        S["cov"], S["rcov"] = cov, rc
    return S


def zs(F):
    """Per-subject z-score from ALL trials (labels ignored)."""
    F = F.astype(np.float32)
    return (F - F.mean(0)) / (F.std(0) + 1e-6)


def ts_identity(C):
    """Tangent vector at identity: upper triangle of logm(C), off-diagonals * sqrt(2)."""
    w, V = np.linalg.eigh(C)
    L = (V * np.log(np.maximum(w, 1e-12))[..., None, :]) @ np.swapaxes(V, -1, -2)
    n = C.shape[-1]
    iu = np.triu_indices(n)
    coef = np.where(iu[0] == iu[1], 1.0, np.sqrt(2))
    return L[..., iu[0], iu[1]] * coef


def ubm_feat(S, arm, montage="full", wt="real"):
    size, rest = arm.split("_")
    ro = rest.rstrip("z")
    F = S[f"ubm_{montage}_{size}_{wt}_{ro}"].astype(np.float32)
    return zs(F) if rest.endswith("z") else F


def wm_feat(ep):
    return ep.reshape(len(ep), ep.shape[1], 10, 8).mean(-1).reshape(len(ep), -1)


def hand_block(S, ds, chans=None):
    """Label-free HAND feature block used in combo / warm arms (z-scored per subject)."""
    if kind(ds) == "mi":
        C = S["rcov"][:, 9]
        if chans is not None:
            C = C[:, chans][:, :, chans]
        return zs(ts_identity(C))
    ep = S["ep"] if chans is None else S["ep"][:, chans]
    return zs(wm_feat(ep))


# ------------------------------------------------------------------ classifiers
def lr():
    from sklearn.linear_model import LogisticRegression
    return LogisticRegression(solver="liblinear", dual=True, class_weight="balanced", max_iter=2000)


def slda():
    from sklearn.discriminant_analysis import LinearDiscriminantAnalysis
    return LinearDiscriminantAnalysis(solver="lsqr", shrinkage="auto", priors=[0.5, 0.5])


def bacc(y, p):
    return 0.5 * ((p[y == 1] == 1).mean() + (p[y == 0] == 0).mean())


def fit_predict(arm, S, ds, tr, te, ytr, montage="full", chans=None):
    """Returns predicted labels for te. ytr may be shuffled (null)."""
    from pyriemann.classification import MDM
    from pyriemann.spatialfilters import CSP
    from pyriemann.tangentspace import TangentSpace
    a = arm
    if a.startswith("perm:"):
        a, wt = a[5:], "perm"
    else:
        wt = "real"
    if a.startswith(("small_", "base_")):
        F = ubm_feat(S, a, montage, wt)
        m = lr().fit(F[tr], ytr)
        return m.predict(F[te])
    if a.startswith("combo:"):
        F = np.concatenate([zs(ubm_feat(S, a[6:], montage, wt)), hand_block(S, ds, chans)], 1)
        m = lr().fit(F[tr], ytr)
        return m.predict(F[te])
    z = a.endswith("z")
    b = a.rstrip("z") if a not in ("xdts",) else a
    b = a[:-1] if z else a
    if kind(ds) == "mi":
        C = S["rcov"] if z else S["cov"]
        if chans is not None:
            C = C[:, :, chans][:, :, :, chans]
        if b == "csp":
            f = CSP(nfilter=6, log=True, metric="euclid").fit(C[tr, 9], ytr)
            m = slda().fit(f.transform(C[tr, 9]), ytr)
            return m.predict(f.transform(C[te, 9]))
        if b == "fbcsp":
            Ftr, Fte = [], []
            for band in range(9):
                f = CSP(nfilter=4, log=True, metric="euclid").fit(C[tr, band], ytr)
                Ftr.append(f.transform(C[tr, band])); Fte.append(f.transform(C[te, band]))
            m = slda().fit(np.concatenate(Ftr, 1), ytr)
            return m.predict(np.concatenate(Fte, 1))
        if b == "ts":
            t = TangentSpace(metric="riemann").fit(C[tr, 9])
            m = lr().fit(t.transform(C[tr, 9]), ytr)
            return m.predict(t.transform(C[te, 9]))
        if b == "mdm":
            return MDM(metric="riemann").fit(C[tr, 9], ytr).predict(C[te, 9])
    else:
        ep = S["ep"] if chans is None else S["ep"][:, chans]
        if b == "wm":
            F = wm_feat(ep)
            F = zs(F) if z else F
            return slda().fit(F[tr], ytr).predict(F[te])
        if b == "xdts":
            from pyriemann.estimation import XdawnCovariances
            xd = XdawnCovariances(nfilter=4, estimator="lwf", xdawn_estimator="lwf").fit(ep[tr], ytr)
            t = TangentSpace(metric="riemann").fit(xd.transform(ep[tr]))
            allf = t.transform(xd.transform(ep))
            allf = zs(allf) if z else allf
            return lr().fit(allf[tr], ytr).predict(allf[te])
    raise ValueError(arm)


# ------------------------------------------------------------------ splits
def split_pools(S, ds, mode):
    """Returns (pool_idx, test_idx). Early->late by run (MI) or inquiry half (ERP); 'random' interleaved."""
    n = len(S["y"])
    if mode == "random":
        rng = np.random.default_rng(seed(ds, "randomsplit", n))
        idx = np.arange(n)
        if kind(ds) == "erp":
            q = np.unique(S["inq"]); rng.shuffle(q)
            pool_q = set(q[: len(q) // 2])
            pm = np.array([i in pool_q for i in S["inq"]])
        else:
            pm = np.zeros(n, bool)
            for c in (0, 1):
                ic = idx[S["y"] == c]; rng.shuffle(ic); pm[ic[: len(ic) // 2]] = True
        return idx[pm], idx[~pm]
    if kind(ds) == "erp":
        q = np.unique(S["inq"])
        half = q[len(q) // 2]
        pm = S["inq"] < half
    else:
        runs = np.unique(S["run"])
        pm = S["run"] < runs[len(runs) // 2] if len(runs) > 3 else S["run"] < runs[-1]
    idx = np.arange(n)
    return idx[pm], idx[~pm]


def draw(S, ds, pool, k, rng):
    if kind(ds) == "erp":
        inq = S["inq"][pool]
        tq = np.unique(inq[S["y"][pool] == 1])
        if len(tq) < k:
            return None
        ch = rng.choice(tq, k, replace=False)
        # D5: some recordings have inquiries split into fragments by the 0.45 s gap rule, so a
        # drawn "inquiry" can be a lone target flash. Re-attach adjacent target-free fragments.
        yp = S["y"][pool]
        ext = list(ch)
        for q in ch:
            if not np.any((inq == q) & (yp == 0)):
                for nb in (q - 1, q + 1):
                    m = inq == nb
                    if m.any() and not np.any(m & (yp == 1)):
                        ext.append(nb)
        sel = pool[np.isin(inq, ext)]
        if len(np.unique(S["y"][sel])) < 2:
            return None
        return sel
    out = []
    for c in (0, 1):
        ic = pool[S["y"][pool] == c]
        if len(ic) < k:
            return None
        out.append(rng.choice(ic, k, replace=False))
    return np.concatenate(out)


# ------------------------------------------------------------------ per-subject jobs
def job(args):
    mode, ds, sub, arms, cfg = args
    outp = f"{W6}/results/raw/{mode}{cfg.get('tag', '')}/{ds}/{sub}.csv"
    if os.path.exists(outp):
        return outp
    S = load(ds, sub)
    rows = []
    pool, test = split_pools(S, ds, "random" if mode == "random" else "early")
    yte = S["y"][test]
    montage = "kill" if mode == "kill" else "full"
    chans = None
    if mode == "kill":
        sys.path.insert(0, f"{W6}/code")
        from build import MI_MONT, MI_KILL, ERP_MONT, ERP_KILL
        mont, kl = (MI_MONT, MI_KILL) if kind(ds) == "mi" else (ERP_MONT, ERP_KILL)
        chans = [mont.index(c) for c in kl]
    ks = cfg.get("ks", KS[ds])
    if mode == "null":
        for rep in range(cfg["reps"]):
            for k in ks:
                rng = np.random.default_rng(seed(ds, sub, "null", rep, k))
                tr = draw(S, ds, pool, k, rng)
                if tr is None:
                    continue
                ytr = rng.permutation(S["y"][tr])
                if len(np.unique(ytr)) < 2:
                    continue
                for arm in arms:
                    p = fit_predict(arm, S, ds, tr, test, ytr)
                    rows.append((ds, sub, arm, k, rep, bacc(yte, p)))
    elif mode == "twin":
        T = S["twin"].astype(np.float32)
        for k in ks:
            for d in range(NDRAW):
                rng = np.random.default_rng(seed(ds, sub, k, d))
                tr = draw(S, ds, pool, k, rng)
                if tr is None:
                    continue
                Tz = zs(T)
                p = lr().fit(Tz[tr], S["y"][tr]).predict(Tz[test])
                rows.append((ds, sub, "eog_emg_twin", k, d, bacc(yte, p)))
    else:
        nd = cfg.get("ndraw", NDRAW)
        for k in ks:
            for d in range(nd):
                rng = np.random.default_rng(seed(ds, sub, k, d))  # same draws for every arm
                tr = draw(S, ds, pool, k, rng)
                if tr is None:
                    continue
                for arm in arms:
                    p = fit_predict(arm, S, ds, tr, test, S["y"][tr], montage, chans)
                    rows.append((ds, sub, arm, k, d, bacc(yte, p)))
    df = pd.DataFrame(rows, columns=["ds", "sub", "arm", "k", "draw", "bacc"])
    os.makedirs(os.path.dirname(outp), exist_ok=True)
    df.to_csv(outp + ".tmp", index=False)
    os.replace(outp + ".tmp", outp)
    return outp


def warm(ds, arms, ks, ndraw, workers, tag=""):
    """Warm start: LR on z features; train = all trials of the other subjects + k-shot of the held-out subject."""
    subs = sorted(os.path.basename(f)[:-4] for f in glob.glob(f"{W6}/cache/{ds}/*.npz") if ".tmp" not in f)
    feats, Y, SP = {}, {}, {}
    for s in subs:
        S = load(ds, s)
        Y[s] = S["y"]
        SP[s] = split_pools(S, ds, "early")
        SP[s] = SP[s] + ((S["inq"],) if kind(ds) == "erp" else (None,))
        for a in arms:
            if a == "hand":
                F = hand_block(S, ds)
            elif a.startswith("combo:"):
                F = np.concatenate([zs(ubm_feat(S, a[6:])), hand_block(S, ds)], 1)
            elif a.startswith("perm:"):
                F = zs(ubm_feat(S, a[5:], wt="perm"))
            else:
                F = zs(ubm_feat(S, a))
            feats[(s, a)] = F.astype(np.float32)
    # D3: label-free PCA (fit on all pooled trials of the dataset) to <=256 dims per arm, for tractability
    from sklearn.decomposition import PCA
    for a in arms:
        allf = np.concatenate([feats[(s, a)] for s in subs])
        if allf.shape[1] > 256:
            pca = PCA(256, random_state=0).fit(allf)
            for s in subs:
                feats[(s, a)] = pca.transform(feats[(s, a)]).astype(np.float32)
    from joblib import Parallel, delayed

    def one(s):
        rows = []
        others = [o for o in subs if o != s]
        pool, test, inq = SP[s]
        yte = Y[s][test]
        for a in arms:
            Xo = np.concatenate([feats[(o, a)] for o in others])
            yo = np.concatenate([Y[o] for o in others])
            for k in ks:
                for d in range(ndraw if k > 0 else 1):
                    rng = np.random.default_rng(seed(ds, s, k, d))
                    if k == 0:
                        tr = np.array([], int)
                    else:
                        S_ = {"y": Y[s], "inq": inq}
                        tr = draw(S_, ds, pool, k, rng)
                        if tr is None:
                            continue
                    X = np.concatenate([Xo, feats[(s, a)][tr]])
                    yy = np.concatenate([yo, Y[s][tr]])
                    from sklearn.linear_model import LogisticRegression
                    m = LogisticRegression(class_weight="balanced", max_iter=300).fit(X, yy)
                    rows.append((ds, s, a, k, d, bacc(yte, m.predict(feats[(s, a)][test]))))
        return rows

    res = Parallel(n_jobs=workers)(delayed(one)(s) for s in subs)
    df = pd.DataFrame([r for rr in res for r in rr], columns=["ds", "sub", "arm", "k", "draw", "bacc"])
    os.makedirs(f"{W6}/results/raw/warm{tag}", exist_ok=True)
    df.to_csv(f"{W6}/results/raw/warm{tag}/{ds}.csv", index=False)
    return df


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("mode")
    ap.add_argument("ds")
    ap.add_argument("--subs", default="")
    ap.add_argument("--arms", default="")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--reps", type=int, default=200)
    ap.add_argument("--ks", default="")
    ap.add_argument("--ndraw", type=int, default=NDRAW)
    ap.add_argument("--tag", default="")
    a = ap.parse_args()
    subs = a.subs.split(",") if a.subs else sorted(
        os.path.basename(f)[:-4] for f in glob.glob(f"{W6}/cache/{a.ds}/*.npz") if ".tmp" not in f)
    if a.arms:
        arms = a.arms.split(",")
    else:
        hand = HAND_MI if kind(a.ds) == "mi" else HAND_ERP
        arms = hand + [h + "z" for h in hand] + UBM_ARMS + ["perm:" + u for u in UBM_ARMS]
    cfg = {"reps": a.reps, "ndraw": a.ndraw, "tag": a.tag}
    if a.ks:
        cfg["ks"] = [int(x) for x in a.ks.split(",")]
    if a.mode == "warm":
        warm(a.ds, arms, cfg.get("ks", [0] + KS[a.ds]), a.ndraw, a.workers, a.tag)
        sys.exit()
    from multiprocessing import Pool
    os.environ["OMP_NUM_THREADS"] = "1"
    with Pool(a.workers) as p:
        for i, o in enumerate(p.imap_unordered(job, [(a.mode, a.ds, s, arms, cfg) for s in subs])):
            print(i + 1, "/", len(subs), o, flush=True)
