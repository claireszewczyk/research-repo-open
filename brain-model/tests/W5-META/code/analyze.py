"""analyze.py [--dry] [--part fits|null|gbm|all] [--labs ...]
Fits every pre-registered arm per lab (5-fold GroupKFold by person, same folds for every arm), saves out-of-fold
predictions per arm (results/oof/<lab>_<arm>.npz), then stats.py does bootstrap / meta / kills.
--dry: synthetic labs with a planted signal block ("UBM") and a no-signal block ("PERM") to check the machinery."""
import argparse, glob, json, os, sys, time, zlib
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import cohen_kappa_score
from sklearn.decomposition import PCA

WORK = "DATA_DIR/w5m/work/emb"
LABS = ["BOAS", "ZAN", "SURREY", "HMC", "EESM19"]
OFFS = [0, -1, 1, -2, 2]
C, NFOLD, SEED = 0.1, 5, 20261217
LR_ARMS = {  # arm: blocks (all with context) ; "time" handled separately
    "A0": ["hand", "handz"], "A1": ["hand", "handz", "base"], "A2": ["hand", "handz", "basez"],
    "A3": ["hand", "handz", "base_perm"], "A4": ["hand", "handz", "base_permz"],
    "A5": ["hand", "handz", "small"], "A6": ["hand", "handz", "smallz"],
    "A7": ["hand", "handz", "small_perm"], "A8": ["hand", "handz", "small_permz"],
    "E0": ["hand", "handz", "exg", "exgz"], "E1": ["hand", "handz", "exg", "exgz", "base"],
    "T0": ["hand", "handz", "TIME"], "T1": ["hand", "handz", "TIME", "base"],
}
OUT = "DATA_DIR/w5m/results"


def load_lab(lab, root=WORK):
    """-> dict of per-anchor arrays: blocks (with context), y, person, frac etc."""
    files = sorted(glob.glob(f"{root}/{lab}/*.npz"))
    B = {k: [] for k in ["hand", "handz", "exg", "exgz", "base", "basez", "base_perm", "base_permz", "small", "smallz", "small_perm", "small_permz", "TIME"]}
    y, person, onset = [], [], []
    for pi, f in enumerate(files):
        d = np.load(f)
        blocks = dict(hand=d["hand"], handz=(d["hand"] - d["hand_mu"]) / (d["hand_sd"] + 1e-6),
                      exg=d["exg"], exgz=(d["exg"] - d["exg_mu"]) / (d["exg_sd"] + 1e-6))
        for k in ["base", "base_perm", "small", "small_perm"]:
            e = d[k].astype(np.float64)
            blocks[k] = e
            blocks[k + "z"] = (e - e.mean(0)) / (e.std(0) + 1e-6)  # label-free: all 96 embedded epochs of the night
        rid, anc = d["run_id"], d["anchor"]
        idx = np.where(anc & (d["y"] >= 0))[0]
        # context: within the same run, offsets -2..+2 must exist (anchors guarantee it)
        for i in idx:
            assert all(0 <= i + o < len(rid) and rid[i + o] == rid[i] for o in OFFS)
        for k, v in blocks.items():
            B[k].append(np.concatenate([v[idx + o] for o in OFFS], 1).astype(np.float32))
        t = d["t_rec"][idx]
        B["TIME"].append(np.stack([t, t ** 2, d["frac"][idx]], 1).astype(np.float32))
        y.append(d["y"][idx]); person += [pi] * len(idx); onset.append(d["onset"][idx])
    out = {k: np.concatenate(v) for k, v in B.items()}
    out.update(y=np.concatenate(y), person=np.array(person), units=[os.path.basename(f)[:-4] for f in files], onset=np.concatenate(onset))
    return out


def folds(person, lab):
    ps = np.unique(person)
    rng = np.random.default_rng([SEED, zlib.crc32(lab.encode())])
    perm = rng.permutation(ps)
    fold_of = {p: i % NFOLD for i, p in enumerate(perm)}
    return np.array([fold_of[p] for p in person])


def lr_fit_predict(Xtr, ytr, Xte):
    sc = StandardScaler().fit(Xtr)
    m = LogisticRegression(C=C, class_weight="balanced", max_iter=2000)
    m.fit(sc.transform(Xtr), ytr)
    P = np.zeros((len(Xte), 5)); P[:, m.classes_] = m.predict_proba(sc.transform(Xte))
    return P


def design(D, blocks):
    return np.concatenate([D[b] for b in blocks], 1)


def run_lr(D, lab, arms, y=None, fold=None):
    y = D["y"] if y is None else y
    fold = folds(D["person"], lab) if fold is None else fold
    res = {}
    for a in arms:
        X = design(D, LR_ARMS[a]); P = np.zeros((len(y), 5))
        for k in range(NFOLD):
            tr, te = fold != k, fold == k
            assert not set(D["person"][tr]) & set(D["person"][te])
            P[te] = lr_fit_predict(X[tr], y[tr], X[te])
        res[a] = P
    return res


def gbm_arm(D, lab, with_ubm):
    import lightgbm as lgb
    y = D["y"]; fold = folds(D["person"], lab); P = np.zeros((len(y), 5)); chosen = []
    nb = D["base"].shape[1] // len(OFFS)
    for k in range(NFOLD):
        tr, te = np.where(fold != k)[0], np.where(fold == k)[0]
        Xtr, Xte = design(D, ["hand", "handz"])[tr], design(D, ["hand", "handz"])[te]
        if with_ubm:  # UBM-base -> 32 PCs per epoch (PCA fit on the training fold's centre epochs), then context
            pca = PCA(32, random_state=0).fit(D["base"][tr][:, :nb])
            ctx = lambda M: np.concatenate([pca.transform(M[:, j * nb:(j + 1) * nb]) for j in range(len(OFFS))], 1)
            Xtr, Xte = np.concatenate([Xtr, ctx(D["base"][tr])], 1), np.concatenate([Xte, ctx(D["base"][te])], 1)
        # inner person-held-out 20% split for early stopping + num_leaves choice
        ptr = np.unique(D["person"][tr]); rng = np.random.default_rng([SEED, k])
        val_p = set(rng.choice(ptr, max(1, int(round(0.2 * len(ptr)))), replace=False))
        iv = np.array([p in val_p for p in D["person"][tr]])
        best = None
        for nl in (15, 63):
            prm = dict(objective="multiclass", num_class=5, learning_rate=0.05, num_leaves=nl, feature_fraction=0.5,
                       bagging_fraction=0.8, bagging_freq=1, min_child_samples=20, class_weight="balanced", verbose=-1,
                       n_estimators=2000, n_jobs=int(os.environ.get("NTHREADS", "4")), random_state=0)
            m = lgb.LGBMClassifier(**prm).fit(Xtr[~iv], y[tr][~iv], eval_set=[(Xtr[iv], y[tr][iv])], eval_metric="multi_logloss",
                                               callbacks=[lgb.early_stopping(100, verbose=False)])
            sc = m.best_score_["valid_0"]["multi_logloss"]
            if best is None or sc < best[0]:
                best = (sc, nl, max(50, m.best_iteration_))
        prm.update(num_leaves=best[1], n_estimators=best[2])
        m = lgb.LGBMClassifier(**prm).fit(Xtr, y[tr])
        pp = np.zeros((len(te), 5)); pp[:, m.classes_] = m.predict_proba(Xte); P[te] = pp
        chosen.append(dict(fold=k, num_leaves=best[1], n_rounds=best[2]))
    return P, chosen


def null_reps(D, lab, reps, start=0):
    fold = folds(D["person"], lab); out = []
    for r in range(start, start + reps):
        rng = np.random.default_rng([SEED, zlib.crc32(lab.encode()), r])
        y = D["y"].copy()
        for p in np.unique(D["person"]):
            ix = np.where(D["person"] == p)[0]; y[ix] = y[rng.permutation(ix)]
        R = run_lr(D, lab, ["A0", "A1"], y=y, fold=fold)
        k0 = cohen_kappa_score(y, R["A0"].argmax(1)); k1 = cohen_kappa_score(y, R["A1"].argmax(1))
        out.append((r, k0, k1, k1 - k0))
    return out


def synth(lab, n_person, rng):
    """Synthetic lab with the same npz layout: 'base' carries extra stage signal, perm carries none."""
    root = f"DATA_DIR/w5m/work/dry/{lab}"; os.makedirs(root, exist_ok=True)
    for p in range(n_person):
        n = 96; rid = np.repeat(np.arange(6), 16); anc = np.zeros(n, bool)
        for r in range(6): anc[r * 16 + 2:r * 16 + 14] = True
        y = np.repeat(rng.integers(0, 5, n // 4 + 1), 4)[:n]  # stage bouts of 4 epochs, all 5 stages
        amp = rng.normal(1, 0.3)
        hand = rng.normal(0, 1, (n, 40)); hand[:, :3] += 0.3 * y[:, None] * amp
        base = rng.normal(0, 1, (n, 64)); base[np.arange(n), y] += 1.5  # planted: one-hot stage info HAND lacks
        np.savez(f"{root}/p{p:03d}.npz", y=y, onset=np.arange(n) * 30.0, run_id=rid, anchor=anc, t_rec=np.arange(n) / 120, frac=np.arange(n) / n,
                 hand=hand, exg=rng.normal(0, 1, (n, 10)), hand_mu=np.zeros(40), hand_sd=np.ones(40) * amp, exg_mu=np.zeros(10), exg_sd=np.ones(10),
                 base=base, base_perm=rng.normal(0, 1, (n, 64)), small=base[:, :32] + rng.normal(0, 1, (n, 32)), small_perm=rng.normal(0, 1, (n, 32)))
    return root


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true"); ap.add_argument("--part", default="fits")
    ap.add_argument("--labs", nargs="*", default=LABS); ap.add_argument("--reps", type=int, default=200); ap.add_argument("--start", type=int, default=0)
    a = ap.parse_args()
    out = OUT if not a.dry else "DATA_DIR/w5m/work/dry_results"
    os.makedirs(f"{out}/oof", exist_ok=True); os.makedirs(f"{out}/null", exist_ok=True)
    root = WORK
    if a.dry:
        rng = np.random.default_rng(0)
        for lab, n in zip(LABS, [30, 30, 15, 30, 15]):
            root = os.path.dirname(synth(lab, n, rng))
    for lab in a.labs:
        D = load_lab(lab, root)
        if len(np.unique(D["person"])) < 15:
            print("SKIP lab <15 people", lab, flush=True); continue
        t0 = time.time()
        if a.part in ("fits", "all"):
            R = run_lr(D, lab, list(LR_ARMS))
            for arm, P in R.items():
                np.savez(f"{out}/oof/{lab}_{arm}.npz", P=P, y=D["y"], person=D["person"])
            np.savez(f"{out}/oof/{lab}_meta.npz", units=np.array(D["units"]), onset=D["onset"], y=D["y"], person=D["person"])
            print(lab, "LR done", f"{time.time()-t0:.0f}s", {k: round(cohen_kappa_score(D['y'], v.argmax(1)), 3) for k, v in R.items()} if a.dry else "", flush=True)
        if a.part in ("gbm", "all"):
            meta = {}
            for g, w in (("G0", False), ("G1", True)):
                P, ch = gbm_arm(D, lab, w); meta[g] = ch
                np.savez(f"{out}/oof/{lab}_{g}.npz", P=P, y=D["y"], person=D["person"])
            json.dump(meta, open(f"{out}/oof/{lab}_gbm_choices.json", "w"))
            print(lab, "GBM done", f"{time.time()-t0:.0f}s", flush=True)
        if a.part in ("null", "all"):
            fn = f"{out}/null/{lab}_{a.start:03d}.json"
            if not os.path.exists(fn):
                rows = null_reps(D, lab, a.reps, a.start)
                json.dump(rows, open(fn + ".tmp", "w")); os.replace(fn + ".tmp", fn)
            print(lab, "null done", f"{time.time()-t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
