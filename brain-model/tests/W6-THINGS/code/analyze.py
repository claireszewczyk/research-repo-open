"""Per-subject zero-shot retrieval for all arms. usage: analyze.py SUB [--null] [--arms a,b,...]
Writes results/per_subject/sub-SUB.json (atomic)."""
import os, sys, json, time, argparse
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tcommon as T

RES = os.environ.get("THINGS_RES", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results"))
ALPHAS_REL = np.logspace(-3, 3, 13)
REG_W = np.array([len(v) for v in T.REGIONS.values()], float)


def ubm_view(a, view):
    a = a.astype(np.float32)  # (N, 4, 2, D)
    w = (REG_W / REG_W.sum())[None, :, None, None]
    if view == "tm":
        return (a * w).sum(1).mean(1)
    if view == "pt":
        return (a * w).sum(1).reshape(len(a), -1)
    if view == "reg":
        return a.reshape(len(a), -1)
    raise ValueError(view)


def load_arm(sub, arm):
    """arm names: HAND32, HAND63, HAND32eog, UBM-{size}-{real|perm}[-eog]:{tm|pt|reg}, CAT[UBMarm]+HAND32"""
    if arm.startswith("CAT["):
        u = arm[4:arm.index("]")]
        return np.concatenate([load_arm(sub, u), load_arm(sub, "HAND32")], 1)
    if arm.startswith("HAND"):
        return np.load(f"{T.CACHE}/sub-{sub}_{arm}.npy").astype(np.float32)
    name, view = arm.split(":")
    return ubm_view(np.load(f"{T.CACHE}/sub-{sub}_{name}.npy", mmap_mode="r"), view)


class EigRidge:
    """Ridge for many alphas/targets via eigendecomposition of X'X (X standardized on the fit set)."""

    def __init__(self, X):
        self.mu, self.sd = X.mean(0), X.std(0) + 1e-6
        Z = (X - self.mu) / self.sd
        self.Z = Z
        import torch
        G = torch.from_numpy(np.ascontiguousarray(Z.T @ Z, dtype=np.float32))
        lam, V = torch.linalg.eigh(G)
        self.lam, self.V = lam.double().numpy(), V.double().numpy()
        self.n = len(X)

    def coef(self, Y, alpha):
        ZtY = self.Z.T @ Y
        return self.V @ ((self.V.T @ ZtY) / (self.lam[:, None] + alpha))

    def transform(self, X):
        return (X - self.mu) / self.sd


def rowcorr(A, B):
    A = A - A.mean(1, keepdims=True); B = B - B.mean(1, keepdims=True)
    return (A * B).sum(1) / (np.linalg.norm(A, axis=1) * np.linalg.norm(B, axis=1) + 1e-12)


def simmat(P, C):
    P = P - P.mean(1, keepdims=True); C = C - C.mean(1, keepdims=True)
    P = P / (np.linalg.norm(P, axis=1, keepdims=True) + 1e-12); C = C / (np.linalg.norm(C, axis=1, keepdims=True) + 1e-12)
    return P @ C.T


def topk(S, true_idx, k):
    """S: (n_query, n_cand); true_idx: (n_query,) -> fraction with true among top k."""
    t = S[np.arange(len(S)), true_idx]
    rank = (S > t[:, None]).sum(1)
    return float((rank < k).mean())


def topk_subsample(S, true_idx, k, N, reps=50, seed=0):
    rng = np.random.default_rng(seed)
    n_c = S.shape[1]
    acc = []
    for _ in range(reps):
        hits = []
        for q in range(len(S)):
            others = np.setdiff1d(np.arange(n_c), [true_idx[q]])
            cand = np.r_[true_idx[q], rng.choice(others, N - 1, replace=False)]
            s = S[q, cand]
            hits.append((s > s[0]).sum() < k)
        acc.append(np.mean(hits))
    return float(np.mean(acc))


def evaluate(Ptest, ev_te, Ycand, cand_names):
    """Ptest: predictions for test trials (2400, d). Candidates = the 200 test concepts."""
    name2i = {c: i for i, c in enumerate(cand_names)}
    true = np.array([name2i[c] for c in ev_te["concept"]])
    out = {}
    # image-averaged (12 reps), averaging only within the test set
    imgs = np.unique(ev_te["image"])
    Pav = np.stack([Ptest[ev_te["image"] == im].mean(0) for im in imgs])
    tav = np.array([name2i[ev_te["concept"][ev_te["image"] == im][0]] for im in imgs])
    S = simmat(Pav, Ycand)
    out["avg_top1_N200"] = topk(S, tav, 1)
    out["avg_top5_N200"] = topk(S, tav, 5)
    out["avg_top5_N50"] = topk_subsample(S, tav, 5, 50)
    out["avg_top1_N50"] = topk_subsample(S, tav, 1, 50)
    # hubness (descriptive): how often each candidate lands in the top 5 of the image-averaged queries
    top5 = np.argsort(-S, 1)[:, :5]
    cnt = np.bincount(top5.ravel(), minlength=S.shape[1]) / len(S)
    out["hub_max_top5_frac"] = float(cnt.max())
    out["hub_n_never_top5"] = int((cnt == 0).sum())
    St = simmat(Ptest, Ycand)
    out["st_top1_N200"] = topk(St, true, 1)
    out["st_top5_N200"] = topk(St, true, 5)
    out["st_top5_N50"] = topk_subsample(St, true, 5, 50, reps=5)
    # temporal-adjacency control: label each trial with its stream neighbour (pos +-1, same sequence)
    key = {(s, p): i for i, (s, p) in enumerate(zip(ev_te["seq"], ev_te["pos"]))}
    for sh in (-1, +1):
        nb = np.array([key.get((s, p + sh), -1) for s, p in zip(ev_te["seq"], ev_te["pos"])])
        ok = nb >= 0
        out[f"shift{sh:+d}_st_top5_N200"] = topk(St[ok], true[nb[ok]], 5)
        nimg = ev_te["image"][nb[ok]]
        Pn = np.stack([Ptest[ok][nimg == im].mean(0) for im in imgs])
        out[f"shift{sh:+d}_avg_top5_N200"] = topk(simmat(Pn, Ycand), tav, 5)
    return out, S


def run_arm(sub, arm, ev, Yall, tnames, null_reps=0, seed=0, target="clip"):
    t0 = time.time()
    X = load_arm(sub, arm)
    name2row = {c: i for i, c in enumerate(tnames)}
    te = ev["is_test"]
    test_concepts = np.unique(ev["concept"][te])
    tr = (~te) & ~np.isin(ev["concept"], test_concepts)  # zero-shot: test concepts never seen in training
    Ytr_raw = Yall[[name2row[c] for c in ev["concept"][tr]]]
    ymu, ysd = Ytr_raw.mean(0), Ytr_raw.std(0) + 1e-6
    Ystd = lambda Y: (Y - ymu) / ysd
    Xtr, Ytr = X[tr], Ystd(Ytr_raw)
    # inner validation: 20% of training concepts (seed 0) -> alpha choice + arm-selection metric
    rng = np.random.default_rng(seed)
    trc = np.unique(ev["concept"][tr])
    valc = rng.choice(trc, int(round(0.2 * len(trc))), replace=False)
    isv = np.isin(ev["concept"][tr], valc)
    m = EigRidge(Xtr[~isv])
    Zv = m.transform(Xtr[isv])
    alphas = ALPHAS_REL * m.n
    scores = []
    for a in alphas:
        P = Zv @ m.coef(Ytr[~isv], a)
        scores.append(float(rowcorr(P, Ytr[isv]).mean()))
    a_best = float(alphas[int(np.argmax(scores))])
    P = Zv @ m.coef(Ytr[~isv], a_best)
    vsub = np.sort(rng.choice(valc, 200, replace=False))
    cv = ev["concept"][tr][isv]
    Pc = np.stack([P[cv == c].mean(0) for c in vsub])
    Yc = Ystd(Yall[[name2row[c] for c in vsub]])
    val_top5 = topk(simmat(Pc, Yc), np.arange(len(vsub)), 5)
    del m
    # final fit on all training concepts
    m = EigRidge(Xtr)
    B = m.coef(Ytr, a_best)
    Zte = m.transform(X[te])
    ev_te = {k: v[te] for k, v in ev.items()}
    Ycand = Ystd(Yall[[name2row[c] for c in test_concepts]])
    res, _ = evaluate(Zte @ B, ev_te, Ycand, test_concepts)
    res.update(arm=arm, target=target, alpha_rel=a_best / m.n, val_rowcorr=max(scores), val_top5_N200=val_top5,
               n_train=int(tr.sum()), n_test=int(te.sum()), n_feat=int(X.shape[1]))
    if null_reps:
        # training-label shuffle null: permute the concept -> target mapping among training concepts, refit (same alpha)
        ctr = ev["concept"][tr]
        uc, inv = np.unique(ctr, return_inverse=True)
        Yc_tr = Ystd(Yall[[name2row[c] for c in uc]])
        nrng = np.random.default_rng(1000 + seed)
        null = []
        # D5: exact algebraic shortcut. Z'Y_perm = (Z'M) Yc[perm] with M the trial->concept indicator, so the test
        # predictions are H @ Yc[perm] with H = Zte V diag(1/(lam+a)) V' (Z'M), computed once.
        ZtM = np.zeros((m.Z.shape[1], len(uc))); np.add.at(ZtM.T, inv, m.Z)
        H = (Zte @ m.V) @ ((m.V.T @ ZtM) / (m.lam[:, None] + a_best))
        for r in range(null_reps):
            perm = nrng.permutation(len(uc))
            o, _ = evaluate_light(H @ Yc_tr[perm], ev_te, Ycand, test_concepts)
            null.append(o)
        res["null_avg_top5_N200"] = [x[0] for x in null]
        res["null_st_top5_N200"] = [x[1] for x in null]
    res["secs"] = round(time.time() - t0, 1)
    return res


def evaluate_light(Ptest, ev_te, Ycand, cand_names):
    name2i = {c: i for i, c in enumerate(cand_names)}
    true = np.array([name2i[c] for c in ev_te["concept"]])
    imgs, inv = np.unique(ev_te["image"], return_inverse=True)
    Pav = np.zeros((len(imgs), Ptest.shape[1])); np.add.at(Pav, inv, Ptest)
    tav = np.zeros(len(imgs), int); tav[inv] = true
    return (topk(simmat(Pav, Ycand), tav, 5), topk(simmat(Ptest, Ycand), true, 5)), None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("sub"); ap.add_argument("--arms", required=True); ap.add_argument("--null", nargs="*", default=[])
    ap.add_argument("--reps", type=int, default=200); ap.add_argument("--target", default="clip"); ap.add_argument("--tag", default="main")
    a = ap.parse_args()
    import torch; torch.set_num_threads(4)
    ev = dict(np.load(f"{T.CACHE}/sub-{a.sub}_meta.npz"))
    tg = np.load(f"{T.CACHE}/targets.npz")
    Yall, tnames = tg[a.target].astype(np.float64), tg["concepts"]
    os.makedirs(f"{RES}/per_subject", exist_ok=True)
    path = f"{RES}/per_subject/sub-{a.sub}_{a.tag}.json"
    out = json.load(open(path)) if os.path.exists(path) else {}
    for arm in a.arms.split(","):
        if arm in out and (arm not in a.null or "null_avg_top5_N200" in out[arm]):
            continue
        r = run_arm(a.sub, arm, ev, Yall, tnames, null_reps=a.reps if arm in a.null else 0, target=a.target)
        out[arm] = r
        json.dump(out, open(path + ".tmp", "w"), indent=1); os.replace(path + ".tmp", path)
        print(a.sub, arm, {k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items() if not k.startswith("null")}, flush=True)


if __name__ == "__main__":
    main()
