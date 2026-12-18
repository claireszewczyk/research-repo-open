"""analyze.py <stage> [--dry] [--shard i/n]: W5 trained head cross-lab sleep (pre-registered; docs/preregistration.md).
Stages (each job checkpointed to results/fits/<key>.npz, so any stage can be re-run and resumes):
  prep    consolidate per-night caches into float16 memmaps + meta.npz
  gbm     GBM-HAND / LR-HAND tuning (inner leave-lab-out) and fits (full + 80% training part), per outer fold
  lam     adversary weight selection (inner leave-one-lab-out over the 3 training labs) per fold and head type
  heads   outer head fits: {UBM, PERM, MLP} x {adv, nonadv} x seeds 0-2 x 4 folds (+ lab-ID of seed-0 heads)
  null    100-rep shuffled-label null on the reduced head (+ the real-label counterpart)
  within  within-lab 3-fold CV: S-UBM vs GBM-HAND
  stats   all tests -> results/summary.json
--dry: synthetic data in results_dry/ (tiny dims) to test the pipeline end to end."""
import json, os, sys, time, zlib
import numpy as np

DRY = "--dry" in sys.argv
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RES = os.path.join(ROOT, "results_dry" if DRY else "results")
FITS = os.path.join(RES, "fits")
WORK = "DATA_DIR/data/work_w5th"
MM = "DATA_DIR/data/w5th_dry" if DRY else "DATA_DIR/data/w5th_mm"
LABS = ["BOAS", "HMC", "ZAN", "SURREY"]
K = 5
LAMS = [0.1, 0.3, 1.0]
SEEDS = [0, 1, 2]
NREP = 5 if DRY else 100
NTH = int(os.environ.get("NTHREADS", "2"))
os.makedirs(FITS, exist_ok=True)
LOGF = open(os.path.join(RES, "analyze_log.txt"), "a")


def log(*a):
    s = time.strftime("%H:%M:%S ") + " ".join(str(x) for x in a)
    print(s, flush=True); print(s, file=LOGF, flush=True)


def save(key, **kw):
    p = os.path.join(FITS, key + ".npz"); tmp = p + ".tmp.npz"
    np.savez(tmp, **kw); os.replace(tmp, p)


def load(key):
    p = os.path.join(FITS, key + ".npz")
    return dict(np.load(p, allow_pickle=True)) if os.path.exists(p) else None


# ================================ data =====================================
def prep():
    os.makedirs(MM, exist_ok=True)
    if os.path.exists(f"{MM}/meta.npz"):
        log("prep: exists"); return
    if DRY:
        return prep_dry()
    import glob
    files = []
    for lab in LABS:
        files += sorted(glob.glob(f"{WORK}/{lab}/*.npz"))
    metas = [dict(np.load(f)) for f in files]
    N = sum(len(m["y"]) for m in metas)
    log("prep", len(files), "nights", N, "epochs")
    for tag in ("base", "perm"):
        mm = np.lib.format.open_memmap(f"{MM}/tok_{tag}.tmp.npy", mode="w+", dtype=np.float16, shape=(N, 64, 768))
        i = 0
        for f, m in zip(files, metas):
            t = np.load(f.replace(".npz", f"_{tag}.npy")); mm[i:i + len(t)] = t; i += len(t)
        mm.flush(); del mm
        os.replace(f"{MM}/tok_{tag}.tmp.npy", f"{MM}/tok_{tag}.npy")
    lab = np.concatenate([[LABS.index(str(m["lab"]))] * len(m["y"]) for m in metas])
    night = np.concatenate([[k] * len(m["y"]) for k, m in enumerate(metas)])
    units = np.array([f"{m['lab']}/{m['unit']}" for m in metas])
    hmc_lp = np.array([str(m["hmc_lp"]) for m in metas])
    np.savez(f"{MM}/meta.npz", y=np.concatenate([m["y"] for m in metas]), lab=lab, night=night, units=units,
             hand=np.concatenate([m["hand"] for m in metas]), onset=np.concatenate([m["onset"] for m in metas]),
             hmc_lp=hmc_lp, proc_rms=np.concatenate([m["proc_rms"] for m in metas]))


def prep_dry():
    rng = np.random.default_rng(0)
    nights_per = [8, 10, 6, 5]; per = 40; D = 32
    ys, labs, nights, hands, toks = [], [], [], [], []
    proto = rng.normal(size=(K, D)); lab_off = rng.normal(size=(4, D)) * 1.5
    k = 0
    for li, nn in enumerate(nights_per):
        for _ in range(nn):
            y = rng.integers(0, K, per)
            t = proto[y][:, None, :] * 0.5 + lab_off[li] + rng.normal(size=(per, 64, D))
            h = np.concatenate([np.eye(K)[y] * 0.8 + rng.normal(size=(per, K)), rng.normal(size=(per, 20)) + li], 1)
            ys.append(y); labs.append(np.full(per, li)); nights.append(np.full(per, k)); hands.append(h); toks.append(t); k += 1
    T = np.concatenate(toks).astype(np.float16)
    np.save(f"{MM}/tok_base.npy", T); np.save(f"{MM}/tok_perm.npy", rng.permutation(T.reshape(-1)).reshape(T.shape))
    units = np.array([f"{LABS[l]}/n{i}" for i, l in enumerate(np.concatenate([[li] * n for li, n in enumerate(nights_per)]))])
    hmc_lp = np.array(["128" if (u.startswith("HMC") and int(u.split("n")[1]) % 2) else ("35" if u.startswith("HMC") else "na") for u in units])
    np.savez(f"{MM}/meta.npz", y=np.concatenate(ys), lab=np.concatenate(labs), night=np.concatenate(nights), units=units,
             hand=np.concatenate(hands).astype(np.float32), onset=np.tile(np.arange(per) * 30.0, k), hmc_lp=hmc_lp,
             proc_rms=np.ones((len(T), 4)))


class Data:
    def __init__(self):
        m = np.load(f"{MM}/meta.npz")
        for k_ in m.files:
            setattr(self, k_, m[k_])
        self.tok = {t: np.load(f"{MM}/tok_{t}.npy", mmap_mode="r") for t in ("base", "perm")}
        self.N = len(self.y)
        self.night_lab = np.array([LABS.index(u.split("/")[0]) for u in self.units])

    def sub(self, idx, n_per, salt):
        """<= n_per rows per night from idx, deterministic (crc32 of night/salt)."""
        out = []
        for nt in np.unique(self.night[idx]):
            r = idx[self.night[idx] == nt]
            if len(r) > n_per:
                g = np.random.default_rng(zlib.crc32(f"{self.units[nt]}/{salt}".encode()))
                r = np.sort(g.choice(r, n_per, replace=False))
            out.append(r)
        return np.sort(np.concatenate(out))

    def split_val(self, idx, seed=0, frac=0.2):
        """20% of each lab's nights in idx -> validation (seeded)."""
        g = np.random.default_rng(seed)
        va_n = []
        for l in np.unique(self.lab[idx]):
            nts = np.unique(self.night[idx][self.lab[idx] == l])
            va_n += list(g.choice(nts, max(1, int(round(frac * len(nts)))), replace=False))
        isva = np.isin(self.night[idx], va_n)
        return idx[~isva], idx[isva]


def fold_sets(d, f):
    te = np.where(d.lab == f)[0]
    tr_all = np.where(d.lab != f)[0]
    tr, va = d.split_val(tr_all, seed=0)
    return tr_all, tr, va, te


# ================================ metrics ==================================
def kappa_cm(cm):
    cm = np.asarray(cm, float); n = cm.sum(axis=(-1, -2))
    po = np.trace(cm, axis1=-2, axis2=-1) / n
    pe = (cm.sum(-1) * cm.sum(-2)).sum(-1) / n ** 2
    return (po - pe) / (1 - pe)


def night_cms(d, idx, pred):
    nts = d.night[idx]; un = np.unique(nts)
    C = np.zeros((len(un), K, K))
    pos = np.searchsorted(un, nts)
    np.add.at(C, (pos, d.y[idx], pred), 1)
    return un, C


def kappa(y, p):
    cm = np.zeros((K, K)); np.add.at(cm, (y, p), 1); return kappa_cm(cm)


# ================================ models: HAND ==============================
def gbm(leaves):
    from sklearn.ensemble import HistGradientBoostingClassifier
    return HistGradientBoostingClassifier(max_iter=30 if DRY else 300, early_stopping=True, validation_fraction=0.1,
                                          learning_rate=0.1, l2_regularization=1.0, max_leaf_nodes=leaves,
                                          class_weight="balanced", random_state=0)


def lr(C):
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    return make_pipeline(StandardScaler(), LogisticRegression(C=C, class_weight="balanced", max_iter=1000))


def proba(m, X):
    P = np.full((len(X), K), 1e-6); P[:, m.classes_] = m.predict_proba(X); return P / P.sum(1, keepdims=True)


def tune(d, tr_all, family):
    grid = [15, 31] if family == "gbm" else [0.01, 0.1, 1.0]
    mk = gbm if family == "gbm" else lr
    s = d.sub(tr_all, 60, "tune")
    labs = np.unique(d.lab[s]); best = None
    for g in grid:
        yt, pt = [], []
        for l in labs:
            a, b = s[d.lab[s] != l], s[d.lab[s] == l]
            m = mk(g).fit(d.hand[a], d.y[a]); yt.append(d.y[b]); pt.append(m.predict(d.hand[b]))
        k_ = kappa(np.concatenate(yt), np.concatenate(pt))
        log(f"  tune {family} {g}: inner kappa {k_:.4f}")
        if best is None or k_ > best[1] + 1e-12:
            best = (g, k_)
    return best[0]


def stage_hand(d):
    for f in range(4):
        for fam in ("gbm", "lr"):
            key = f"hand_{fam}_f{f}"
            if load(key):
                continue
            tr_all, tr, va, te = fold_sets(d, f)
            t0 = time.time(); g = tune(d, tr_all, fam)
            mk = gbm if fam == "gbm" else lr
            full = mk(g).fit(d.hand[tr_all], d.y[tr_all])
            part = mk(g).fit(d.hand[tr], d.y[tr])
            save(key, hp=g, p_full_te=proba(full, d.hand[te]), p_part_va=proba(part, d.hand[va]), p_part_te=proba(part, d.hand[te]))
            log(f"{key}: hp {g} kappa_full_te {kappa(d.y[te], proba(full, d.hand[te]).argmax(1)):.4f} {time.time() - t0:.0f}s")


# ================================ heads ====================================
def make_net(kind, din, n_labs, lam):
    import torch, torch.nn as nn

    class GRL(torch.autograd.Function):
        @staticmethod
        def forward(ctx, x, c):
            ctx.c = c; return x.view_as(x)

        @staticmethod
        def backward(ctx, g):
            return -ctx.c * g, None

    class Att(nn.Module):
        def __init__(s, D, heads=4):
            super().__init__(); s.D = D; s.ln = nn.LayerNorm(D); s.q = nn.Parameter(torch.randn(heads, D) * D ** -0.5)
            s.rdim = heads * D

        def forward(s, t):
            t = s.ln(t); a = torch.softmax(torch.einsum("ntd,hd->nht", t, s.q) * s.D ** -0.5, -1)
            return torch.einsum("nht,ntd->nhd", a, t).reshape(len(t), -1)

    class Mlp(nn.Module):
        def __init__(s, D, H=48):
            super().__init__(); s.l = nn.Linear(D, H); s.rdim = H

        def forward(s, x):
            return torch.relu(s.l(x))

    class Net(nn.Module):
        def __init__(s):
            super().__init__()
            s.enc = Att(din) if kind == "att" else Mlp(din)
            s.drop = nn.Dropout(0.1); s.out = nn.Linear(s.enc.rdim, K)
            s.adv = nn.Sequential(nn.Linear(s.enc.rdim, 64), nn.ReLU(), nn.Linear(64, n_labs)) if lam > 0 else None
            s.c = 0.0

        def forward(s, x, with_rep=False):
            r = s.enc(x)
            out = s.out(s.drop(r))
            la = s.adv(GRL.apply(r, s.c)) if s.adv is not None else None
            return (out, la, r) if with_rep else (out, la)
    return Net()


class Feeder:
    """Rows -> float32 tensors. att: tokens from a memmap (cached in RAM as fp16); mlp: standardised HAND."""
    def __init__(self, d, src, fit_idx):
        self.d, self.src = d, src
        if src == "hand":
            self.mu = d.hand[fit_idx].mean(0); self.sd = d.hand[fit_idx].std(0) + 1e-6

    def load(self, idx):
        import torch
        if self.src == "hand":
            return torch.from_numpy(((self.d.hand[idx] - self.mu) / self.sd).astype(np.float32))
        return torch.from_numpy(np.asarray(self.d.tok[self.src][np.sort(idx)]))  # fp16, idx must be sorted

    def din(self):
        return self.d.hand.shape[1] if self.src == "hand" else self.d.tok[self.src].shape[2]


def predict(net, X, bs=1024, rep=False):
    import torch
    net.eval(); P, R = [], []
    with torch.no_grad():
        for i in range(0, len(X), bs):
            out, _, r = net(X[i:i + bs].float(), with_rep=True)
            P.append(torch.softmax(out, -1).numpy())
            if rep:
                R.append(r.numpy().astype(np.float32))
    return (np.concatenate(P), np.concatenate(R) if rep else None)


def train_head(d, src, tr, va, lam, seed, max_ep=40, patience=5, y_override=None, fixed_ep=None):
    """Returns the trained net and feeder. tr, va sorted row indices. y_override: labels for tr (null)."""
    import torch, torch.nn as nn
    from sklearn.metrics import cohen_kappa_score
    torch.set_num_threads(NTH); torch.manual_seed(seed)
    kind = "mlp" if src == "hand" else "att"
    fd = Feeder(d, src, tr)
    Xtr, Xva = fd.load(tr), fd.load(va)
    ytr = torch.from_numpy((d.y[tr] if y_override is None else y_override).astype(np.int64))
    labs_tr = np.unique(d.lab[tr]); ltr = torch.from_numpy(np.searchsorted(labs_tr, d.lab[tr]).astype(np.int64))
    net = make_net(kind, fd.din(), len(labs_tr), lam)
    opt = torch.optim.AdamW(net.parameters(), lr=1e-3, weight_decay=1e-2)
    cnt = np.bincount(ytr.numpy(), minlength=K).astype(float)
    wc = torch.tensor(np.where(cnt > 0, cnt.sum() / (K * np.maximum(cnt, 1)), 0), dtype=torch.float32)
    lc = np.bincount(ltr.numpy()).astype(float)
    wl = torch.tensor(lc.sum() / (len(lc) * lc), dtype=torch.float32)
    lossc, lossl = nn.CrossEntropyLoss(weight=wc), nn.CrossEntropyLoss(weight=wl)
    rng = np.random.default_rng(seed)
    n_ep = fixed_ep or max_ep; bs = 256
    steps = n_ep * int(np.ceil(len(tr) / bs)); step = 0
    best, best_state, bad = -9, None, 0
    for ep in range(n_ep):
        net.train()
        for b in np.array_split(rng.permutation(len(tr)), int(np.ceil(len(tr) / bs))):
            p = step / steps; net.c = lam * (2 / (1 + np.exp(-10 * p)) - 1); step += 1
            xb = Xtr[b].float()
            out, la = net(xb)
            loss = lossc(out, ytr[b])
            if la is not None:
                loss = loss + lossl(la, ltr[b])
            opt.zero_grad(); loss.backward(); nn.utils.clip_grad_norm_(net.parameters(), 5.0); opt.step()
        if fixed_ep:
            continue
        pv, _ = predict(net, Xva)
        kv = cohen_kappa_score(d.y[va], pv.argmax(1))
        if kv > best + 1e-6:
            best, bad = kv, 0; best_state = {k_: v.clone() for k_, v in net.state_dict().items()}
        else:
            bad += 1
            if bad >= patience:
                break
    if best_state is not None:
        net.load_state_dict(best_state)
    del Xtr
    return net, fd, dict(best_val_kappa=best, epochs=ep + 1)


SRC = {"UBM": "base", "PERM": "perm", "MLP": "hand"}


def stage_lam(d, shard):
    jobs = [(f, h) for f in range(4) for h in ("UBM", "PERM", "MLP")]
    for j, (f, h) in enumerate(jobs):
        if j % shard[1] != shard[0]:
            continue
        key = f"lam_{h}_f{f}"
        if load(key):
            continue
        tr_all = np.where(d.lab != f)[0]; s = d.sub(tr_all, 40, "lam")
        t0 = time.time(); res = np.zeros((len(LAMS), 3))
        for li, lam in enumerate(LAMS):
            for ii, l in enumerate(np.unique(d.lab[s])):
                a, b = s[d.lab[s] != l], s[d.lab[s] == l]
                atr, ava = d.split_val(a, seed=0)
                net, fd, info = train_head(d, SRC[h], atr, ava, lam, 0, max_ep=15, patience=3)
                p, _ = predict(net, fd.load(b))
                res[li, ii] = kappa(d.y[b], p.argmax(1))
        mean = res.mean(1)  # ties -> smaller lambda
        best = LAMS[[i for i, v in enumerate(mean) if v >= mean.max() - 1e-12][0]]
        save(key, lam=best, grid=np.array(LAMS), inner_kappa=res)
        log(f"{key}: chosen {best} mean inner kappa {np.round(mean, 4)} {time.time() - t0:.0f}s")


def chosen_lam(h, f):
    return float(load(f"lam_{h}_f{f}")["lam"])


def stage_heads(d, shard):
    jobs = [(f, h, adv, s) for s in SEEDS for f in range(4) for h in ("UBM", "PERM", "MLP") for adv in (1, 0)]
    for j, (f, h, adv, s) in enumerate(jobs):
        if j % shard[1] != shard[0]:
            continue
        key = f"head_{h}{'adv' if adv else ''}_f{f}_s{s}"
        if load(key):
            continue
        lam = chosen_lam(h, f) if adv else 0.0
        tr_all, tr, va, te = fold_sets(d, f)
        t0 = time.time()
        net, fd, info = train_head(d, SRC[h], tr, va, lam, s)
        p_va, _ = predict(net, fd.load(va))
        p_te, _ = predict(net, fd.load(te))
        extra = {}
        if s == 0:  # lab identification from the pooled representation r, all four labs, <=60 epochs/night
            li = d.sub(np.arange(d.N), 60, "labid")
            _, r = predict(net, fd.load(li), rep=True)
            extra["labid_ba"] = labid_ba(d, li, r.astype(np.float32))
        save(key, p_va=p_va, p_te=p_te, lam=lam, **info, **extra)
        log(f"{key}: lam {lam} ep {info['epochs']} val {info['best_val_kappa']:.4f} te kappa "
            f"{kappa(d.y[te], p_te.argmax(1)):.4f} {extra.get('labid_ba', '')} {time.time() - t0:.0f}s")


def labid_ba(d, idx, X):
    from sklearn.decomposition import PCA
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import balanced_accuracy_score
    from sklearn.model_selection import GroupKFold
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    y, g = d.lab[idx], d.night[idx]; pred = np.zeros(len(y), int)
    for a, b in GroupKFold(5).split(X, y, g):
        steps = [StandardScaler()] + ([PCA(256, random_state=0)] if X.shape[1] > 256 else []) + \
                [LogisticRegression(C=1.0, class_weight="balanced", max_iter=500)]
        m = make_pipeline(*steps).fit(X[a], y[a]); pred[b] = m.predict(X[b])
    return float(balanced_accuracy_score(y, pred))


def stage_labid_ref(d):
    """Reference lab-ID: raw token means (base, perm) and HAND, same subset and probe."""
    if load("labid_ref"):
        return
    li = d.sub(np.arange(d.N), 60, "labid"); out = {}
    for t in ("base", "perm"):
        T = np.asarray(d.tok[t][li], np.float32).mean(1); out[f"tokmean_{t}"] = labid_ba(d, li, T)
    out["hand"] = labid_ba(d, li, d.hand[li])
    save("labid_ref", **out); log("labid_ref", out)


# ================================ stacking =================================
def stack_pred(y_va, P_va, P_te):
    """P_* lists of prob arrays -> learned multinomial LR stacker on log-probs (fit on validation)."""
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    Xv = np.log(np.concatenate(P_va, 1) + 1e-6); Xt = np.log(np.concatenate(P_te, 1) + 1e-6)
    m = make_pipeline(StandardScaler(), LogisticRegression(C=1.0, class_weight="balanced", max_iter=2000)).fit(Xv, y_va)
    P = np.full((len(Xt), K), 1e-6); P[:, m.classes_] = m.predict_proba(Xt)
    return P.argmax(1)


def head_probs(h, f, seeds=SEEDS):
    fs = [load(f"head_{h}_f{f}_s{s}") for s in seeds]
    return np.mean([x["p_va"] for x in fs], 0), np.mean([x["p_te"] for x in fs], 0)


# ================================ null =====================================
def circ_shift(d, idx, rng):
    y = d.y[idx].copy()
    for nt in np.unique(d.night[idx]):
        m = np.where(d.night[idx] == nt)[0]; n = len(m)
        if n >= 3:
            lo = int(np.ceil(0.1 * n)); off = rng.integers(lo, n - lo + 1) if n - lo >= lo else lo
            y[m] = np.roll(y[m], off)
    return y


def reduced_rep(d, rep):
    """rep = -1: real labels. Returns per-fold test predictions of the reduced stack."""
    out = {}
    for f in range(4):
        tr_all, tr, va, te = fold_sets(d, f)
        trs = d.sub(tr, 30, "null")
        yo = None if rep < 0 else circ_shift(d, trs, np.random.default_rng(1000 + rep * 10 + f))
        net, fd, _ = train_head(d, "base", trs, va, chosen_lam("UBM", f), 0, y_override=yo, fixed_ep=8)
        p_va, _ = predict(net, fd.load(va)); p_te, _ = predict(net, fd.load(te))
        g = load(f"hand_gbm_f{f}")
        out[f"pred_f{f}"] = stack_pred(d.y[va], [p_va, g["p_part_va"]], [p_te, g["p_part_te"]])
    return out


def stage_null(d, shard, nrep=100):
    reps = [-1] + list(range(nrep))
    for j, r in enumerate(reps):
        if j % shard[1] != shard[0]:
            continue
        key = f"null_r{r}"
        if load(key):
            continue
        t0 = time.time(); out = reduced_rep(d, r); save(key, **out)
        log(f"{key}: {time.time() - t0:.0f}s")


# ================================ within-lab ================================
def stage_within(d, shard):
    jobs = [(l, k_) for l in range(4) for k_ in range(3)]
    for j, (l, k_) in enumerate(jobs):
        if j % shard[1] != shard[0]:
            continue
        key = f"within_l{l}_k{k_}"
        if load(key):
            continue
        t0 = time.time()
        rows = np.where(d.lab == l)[0]; nts = np.unique(d.night[rows])
        g = np.random.default_rng(0); perm = g.permutation(nts); parts = np.array_split(perm, 3)
        te = rows[np.isin(d.night[rows], parts[k_])]; tr_all = rows[~np.isin(d.night[rows], parts[k_])]
        tr, va = d.split_val(tr_all, seed=0)
        leaves = int(load(f"hand_gbm_f{l}")["hp"])
        full = gbm(leaves).fit(d.hand[tr_all], d.y[tr_all]); part = gbm(leaves).fit(d.hand[tr], d.y[tr])
        net, fd, _ = train_head(d, "base", tr, va, 0.0, 0)
        p_va, _ = predict(net, fd.load(va)); p_te, _ = predict(net, fd.load(te))
        sp = stack_pred(d.y[va], [p_va, proba(part, d.hand[va])], [p_te, proba(part, d.hand[te])])
        save(key, te=te, pred_stack=sp, pred_hand=full.predict(d.hand[te]))
        log(f"{key}: within kappa hand {kappa(d.y[te], full.predict(d.hand[te])):.4f} stack {kappa(d.y[te], sp):.4f} {time.time() - t0:.0f}s")


# ================================ stats ====================================
def boot_W(d, nights, B, seed):
    """Night bootstrap weights (B, n_nights), stratified by lab of each night."""
    rng = np.random.default_rng(seed); W = np.zeros((B, len(nights)))
    lab_of = d.night_lab[nights]
    for l in np.unique(lab_of):
        ii = np.where(lab_of == l)[0]
        draws = rng.integers(0, len(ii), (B, len(ii)))
        for b in range(B):
            np.add.at(W[b], ii[draws[b]], 1)
    return W


class Cmp:
    """Per-lab and pooled kappa comparisons of predicted labels on the same rows."""
    def __init__(self, d, idx, B=2000, seed=7):
        self.d, self.idx = d, idx
        self.nights = np.unique(d.night[idx]); self.W = boot_W(d, self.nights, B, seed)

    def cms(self, pred):
        un, C = night_cms(self.d, self.idx, pred)
        assert np.array_equal(un, self.nights)
        return C.reshape(len(un), -1)

    def delta(self, pa, pb, mask_nights=None):
        Ca, Cb = self.cms(pa), self.cms(pb)
        m = np.ones(len(self.nights), bool) if mask_nights is None else mask_nights
        ka, kb = kappa_cm(Ca[m].sum(0).reshape(K, K)), kappa_cm(Cb[m].sum(0).reshape(K, K))
        Wm = self.W[:, m]
        ba = kappa_cm((Wm @ Ca[m]).reshape(-1, K, K)); bb = kappa_cm((Wm @ Cb[m]).reshape(-1, K, K))
        dd = ba - bb
        return dict(ka=float(ka), kb=float(kb), d=float(ka - kb), se=float(dd.std(ddof=1)),
                    ci=[float(np.percentile(dd, 2.5)), float(np.percentile(dd, 97.5))])


def re_hksj(y, se):
    from scipy import stats
    y, v = np.asarray(y, float), np.maximum(np.asarray(se, float), 1e-6) ** 2
    k_ = len(y); w = 1 / v; yf = (w * y).sum() / w.sum()
    Q = (w * (y - yf) ** 2).sum(); c = w.sum() - (w ** 2).sum() / w.sum()
    tau2 = max(0.0, (Q - (k_ - 1)) / c) if c > 0 else 0.0
    ws = 1 / (v + tau2); mu = (ws * y).sum() / ws.sum()
    se_hk = np.sqrt((ws * (y - mu) ** 2).sum() / ((k_ - 1) * ws.sum()))
    se_hk = max(se_hk, 1e-9); tq = stats.t.ppf(0.975, k_ - 1)
    se_dl = np.sqrt(1 / ws.sum())
    return dict(mu=float(mu), ci=[float(mu - tq * se_hk), float(mu + tq * se_hk)], p_one=float(1 - stats.t.cdf(mu / se_hk, k_ - 1)),
                se_hksj=float(se_hk), tau2=float(tau2), dl_ci=[float(mu - 1.96 * se_dl), float(mu + 1.96 * se_dl)], k=k_)


def holm(ps):
    ps = np.asarray(ps); o = np.argsort(ps); adj = np.zeros(len(ps)); run = 0
    for r, i in enumerate(o):
        run = max(run, (len(ps) - r) * ps[i]); adj[i] = min(1.0, run)
    return adj.tolist()


def assemble(d):
    """Out-of-lab predictions for every arm, over all rows (each lab predicted by its fold)."""
    A = {}
    def put(name, f, pred):
        A.setdefault(name, np.full(d.N, -1))[d.lab == f] = pred
    for f in range(4):
        te = np.where(d.lab == f)[0]; _, tr, va, _ = fold_sets(d, f)
        gb, lg = load(f"hand_gbm_f{f}"), load(f"hand_lr_f{f}")
        put("GBM-HAND", f, gb["p_full_te"].argmax(1)); put("LR-HAND", f, lg["p_full_te"].argmax(1))
        for h in ("UBM", "PERM", "MLP"):
            for adv in ("adv", ""):
                pv, pt = head_probs(h + adv, f)
                put(f"{h}{adv}", f, pt.argmax(1))
                put(f"S-{h}{adv}", f, stack_pred(d.y[va], [pv, gb["p_part_va"]], [pt, gb["p_part_te"]]))
                put(f"SLR-{h}{adv}", f, stack_pred(d.y[va], [pv, lg["p_part_va"]], [pt, lg["p_part_te"]]))
                put(f"AVG-{h}{adv}", f, (np.log(pt + 1e-6) + np.log(gb["p_part_te"] + 1e-6)).argmax(1))
                for s in SEEDS:
                    pv1, pt1 = head_probs(h + adv, f, [s])
                    put(f"S-{h}{adv}-s{s}", f, stack_pred(d.y[va], [pv1, gb["p_part_va"]], [pt1, gb["p_part_te"]]))
    return A


def stage_stats(d):
    from sklearn.metrics import f1_score
    A = assemble(d); allr = np.arange(d.N); cmp = Cmp(d, allr)
    lab_masks = {LABS[l]: d.night_lab[cmp.nights] == l for l in range(4)}
    hmc = d.night_lab[cmp.nights] == 1; lp = d.hmc_lp[cmp.nights]
    lab_masks["HMC-35"], lab_masks["HMC-128"] = hmc & (lp == "35"), hmc & (lp == "128")

    def per_lab(a, b, units=LABS):
        return {u: cmp.delta(A[a], A[b], lab_masks[u]) for u in units if lab_masks[u].sum() > 0}

    def re(a, b, units=LABS):
        pl = per_lab(a, b, units)
        return dict(per_lab=pl, re=re_hksj([pl[u]["d"] for u in pl], [pl[u]["se"] for u in pl]),
                    pooled=cmp.delta(A[a], A[b]))
    S = dict(n_rows=int(d.N), n_nights=int(len(d.units)), nights_per_lab={l: int((d.night_lab == i).sum()) for i, l in enumerate(LABS)},
             class_counts=np.bincount(d.y, minlength=K).tolist(),
             hmc_groups={g: int(((d.night_lab == 1) & (d.hmc_lp == g)).sum()) for g in ("35", "128")})
    # scores
    S["scores"] = {}
    for name, p in A.items():
        if "-s" in name[-3:]:
            continue
        row = {"pooled": float(kappa(d.y, p)), "macroF1": float(f1_score(d.y, p, average="macro"))}
        for u, m in lab_masks.items():
            rr = np.isin(d.night, cmp.nights[m]); row[u] = float(kappa(d.y[rr], p[rr])) if rr.any() else None
        S["scores"][name] = row
    # confirmatory family
    H = {"H1": re("S-UBMadv", "GBM-HAND"), "H2": re("S-UBMadv", "S-PERMadv"), "H3": re("S-UBMadv", "S-MLPadv")}
    adj = holm([H[k_]["re"]["p_one"] for k_ in ("H1", "H2", "H3")])
    for k_, a in zip(("H1", "H2", "H3"), adj):
        H[k_]["p_holm"] = a
    S["confirmatory"] = H
    primary_pass = H["H1"]["p_holm"] < 0.05 and H["H2"]["p_holm"] < 0.05 and H["H1"]["re"]["ci"][0] > 0
    # kill tests
    KT = {}
    KT["K1_perm"] = dict(fires=not (H["H2"]["p_holm"] < 0.05 and H["H2"]["re"]["ci"][0] > 0))
    KT["K2_handmlp"] = dict(fires=H["H3"]["re"]["ci"][0] <= 0)
    k3 = re("S-UBMadv", "GBM-HAND", ["BOAS", "ZAN", "SURREY", "HMC-35"])
    KT["K3_hmc128"] = dict(without_hmc128=k3, hmc35=per_lab("S-UBMadv", "GBM-HAND", ["HMC-35"]),
                           hmc128=per_lab("S-UBMadv", "GBM-HAND", ["HMC-128"]), fires=k3["re"]["mu"] <= 0)
    k4a, k4b = re("SLR-UBMadv", "LR-HAND"), re("AVG-UBMadv", "GBM-HAND")
    sgn = np.sign(H["H1"]["re"]["mu"])
    KT["K4_classifier"] = dict(lr_hand=k4a, avg_stacker=k4b,
                               fires=bool(np.sign(k4a["re"]["mu"]) != sgn or np.sign(k4b["re"]["mu"]) != sgn))
    loo = {}
    for drop in LABS:
        keep = [u for u in LABS if u != drop]; pl = H["H1"]["per_lab"]
        loo[drop] = re_hksj([pl[u]["d"] for u in keep], [pl[u]["se"] for u in keep])
    KT["K5_one_lab"] = dict(loo=loo, fires=bool(min(v["mu"] for v in loo.values()) <= 0))
    nl = [load(f"null_r{r}") for r in range(NREP)]; real = load("null_r-1")
    def null_stat(o):
        P = np.full(d.N, -1)
        for f in range(4):
            P[d.lab == f] = o[f"pred_f{f}"]
        pl = {u: cmp.delta(P, A["GBM-HAND"], lab_masks[u]) for u in LABS}
        return re_hksj([pl[u]["d"] for u in LABS], [pl[u]["se"] for u in LABS])["mu"], float(kappa(d.y, P))
    if real is not None and all(x is not None for x in nl):
        rs, rk = null_stat(real); ns = np.array([null_stat(o) for o in nl])
        p_null = float((1 + (ns[:, 0] >= rs).sum()) / (len(ns) + 1))
        KT["K6_null"] = dict(real_delta=rs, real_kappa=rk, null_mean=float(ns[:, 0].mean()), null_p95=float(np.percentile(ns[:, 0], 95)),
                             null_kappa_mean=float(ns[:, 1].mean()), p_null=p_null, n=len(ns), fires=p_null >= 0.05)
        np.save(os.path.join(RES, "null_deltas.npy"), ns)
    else:
        KT["K6_null"] = dict(fires=None, note="null incomplete")
    seed_mu = [re(f"S-UBMadv-s{s}", "GBM-HAND")["re"]["mu"] for s in SEEDS]
    KT["seed_flag"] = dict(per_seed_mu=seed_mu, fires=bool(len(set(np.sign(seed_mu))) > 1))
    S["kill_tests"] = KT
    # secondary
    sec = {}
    sec["adv_vs_nonadv_stack"] = re("S-UBMadv", "S-UBM")
    sec["S-UBM_vs_GBM"] = re("S-UBM", "GBM-HAND"); sec["S-PERMadv_vs_GBM"] = re("S-PERMadv", "GBM-HAND")
    sec["S-MLPadv_vs_GBM"] = re("S-MLPadv", "GBM-HAND")
    sec["UBMadv_vs_UBM_alone"] = re("UBMadv", "UBM"); sec["UBMadv_vs_PERMadv_alone"] = re("UBMadv", "PERMadv")
    lid = {}
    for h in ("UBM", "PERM", "MLP"):
        for adv in ("", "adv"):
            lid[h + adv] = [float(load(f"head_{h}{adv}_f{f}_s0")["labid_ba"]) for f in range(4)]
    lid["ref"] = {k_: float(v) for k_, v in load("labid_ref").items()} if load("labid_ref") else None
    sec["labid_ba"] = lid
    # per-stage F1
    B = cmp.W.shape[0]
    Ca = cmp.cms(A["S-UBMadv"]).reshape(-1, K, K); Cb = cmp.cms(A["GBM-HAND"]).reshape(-1, K, K)
    def f1s(C):
        tp = np.diagonal(C, axis1=-2, axis2=-1); return 2 * tp / (C.sum(-1) + C.sum(-2) + 1e-9)
    fa, fb = f1s(Ca.sum(0)), f1s(Cb.sum(0))
    W = cmp.W[:1000]
    da = f1s(np.einsum("bn,nij->bij", W, Ca)) - f1s(np.einsum("bn,nij->bij", W, Cb))
    p2 = [float(min(1, 2 * min((da[:, k_] <= 0).mean(), (da[:, k_] >= 0).mean()))) for k_ in range(K)]
    sec["per_stage_f1"] = {st: dict(stack=float(fa[k_]), hand=float(fb[k_]), d=float(fa[k_] - fb[k_]),
                                    ci=[float(np.percentile(da[:, k_], 2.5)), float(np.percentile(da[:, k_], 97.5))], p=p2[k_], p_holm=h_)
                           for k_, (st, h_) in enumerate(zip(["W", "N1", "N2", "N3", "REM"], holm(p2)))}
    # within vs cross
    w = [load(f"within_l{l}_k{k_}") for l in range(4) for k_ in range(3)]
    if all(x is not None for x in w):
        Pw_s, Pw_h = np.full(d.N, -1), np.full(d.N, -1)
        for x in w:
            Pw_s[x["te"]] = x["pred_stack"]; Pw_h[x["te"]] = x["pred_hand"]
        wl = {u: cmp.delta(Pw_s, Pw_h, lab_masks[u]) for u in LABS}
        cl = per_lab("S-UBM", "GBM-HAND"); cla = H["H1"]["per_lab"]
        gaps = {u: dict(within=wl[u]["d"], cross_nonadv=cl[u]["d"], cross_adv=cla[u]["d"], gap=wl[u]["d"] - cl[u]["d"],
                        gap_se=float(np.hypot(wl[u]["se"], cl[u]["se"]))) for u in LABS}
        sec["within_vs_cross"] = dict(per_lab=gaps, within_pooled=cmp.delta(Pw_s, Pw_h),
                                      within_re=re_hksj([wl[u]["d"] for u in LABS], [wl[u]["se"] for u in LABS]),
                                      gap_re=re_hksj([gaps[u]["gap"] for u in LABS], [gaps[u]["gap_se"] for u in LABS]),
                                      within_hand_kappa=float(kappa(d.y, Pw_h)), within_stack_kappa=float(kappa(d.y, Pw_s)))
    S["secondary"] = sec
    S["lambda_chosen"] = {h: [chosen_lam(h, f) for f in range(4)] for h in ("UBM", "PERM", "MLP")}
    S["lambda_inner_kappa"] = {h: [load(f"lam_{h}_f{f}")["inner_kappa"].mean(1).round(4).tolist() for f in range(4)] for h in ("UBM", "PERM", "MLP")}
    S["gbm_leaves"] = [int(load(f"hand_gbm_f{f}")["hp"]) for f in range(4)]
    S["lr_C"] = [float(load(f"hand_lr_f{f}")["hp"]) for f in range(4)]
    S["head_epochs"] = {f"{h}{a}": [[int(load(f"head_{h}{a}_f{f}_s{s}")["epochs"]) for s in SEEDS] for f in range(4)]
                        for h in ("UBM", "PERM", "MLP") for a in ("", "adv")}
    S["proc_rms_by_lab"] = {l: float(d.proc_rms[d.lab == i].mean()) for i, l in enumerate(LABS)}
    # verdict by rule
    usable = sum(lab_masks[u].sum() > 0 for u in LABS)
    kills = [k_ for k_ in ("K1_perm", "K2_handmlp", "K3_hmc128", "K4_classifier", "K5_one_lab") if KT[k_]["fires"]]
    null_fail = KT["K6_null"].get("fires") is True
    if usable < 3:
        v = "BLOCKED"
    elif not primary_pass or null_fail:
        v = "NULL"
    elif kills:
        v = "KILLED"
    else:
        strong = (H["H1"]["re"]["mu"] >= 0.02 and all(H["H1"]["per_lab"][u]["d"] > 0 for u in LABS)
                  and np.mean(lid["UBMadv"]) < np.mean(lid["UBM"]) and not KT["seed_flag"]["fires"])
        v = "STRONG" if strong else "WEAK"
    S["verdict_by_rule"] = dict(verdict=v, primary_pass=bool(primary_pass), kills=kills, null_fail=null_fail)
    np.savez_compressed(os.path.join(RES, "oof_predictions.npz"), y=d.y, lab=d.lab, night=d.night,
                        **{k_.replace("-", "_"): v_ for k_, v_ in A.items()})
    json.dump(S, open(os.path.join(RES, "summary.json"), "w"), indent=1, default=float)
    log("VERDICT", S["verdict_by_rule"])
    log("H1", json.dumps(H["H1"]["re"]), "pooled", json.dumps(H["H1"]["pooled"]))


if __name__ == "__main__":
    stage = sys.argv[1]
    shard = (0, 1)
    for a in sys.argv:
        if a.startswith("--shard="):
            i, n = a.split("=")[1].split("/"); shard = (int(i), int(n))
    if stage == "prep":
        prep(); sys.exit()
    d = Data()
    log(f"stage {stage} shard {shard} N={d.N}")
    {"gbm": lambda: stage_hand(d), "lam": lambda: stage_lam(d, shard), "heads": lambda: stage_heads(d, shard),
     "labidref": lambda: stage_labid_ref(d), "null": lambda: stage_null(d, shard, NREP),
     "within": lambda: stage_within(d, shard), "stats": lambda: stage_stats(d)}[stage]()
