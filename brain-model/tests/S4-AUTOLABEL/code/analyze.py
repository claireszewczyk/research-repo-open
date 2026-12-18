"""S4 cross-lab auto-labelling of sleep: analysis exactly as pre-registered in docs/preregistration.md.
usage: python analyze.py selftest | python analyze.py run [--quick]
Labels of the TARGET lab are used only to score predictions (and, in the secondary L1/L3/L10 curves, the drawn
labelled target nights join the archive). Every normalisation is label-free: per-night z over ALL kept epochs of the
night, then global standardisation fitted on the archive's windows.
"""
import glob, json, os, sys, time, itertools
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import s4lib as L

RES = os.environ.get("S4_RES", "DATA_DIR/ubm-research/s4_autolabel/results")
LABS = ["boas", "surrey", "zan", "hmc"]
N_BOOT, N_SWAP, N_LNULL = 2000, 1000, 1000
BAR = 0.05
K_MAIN = 10
CL5 = np.arange(5)
SUP = ["lr", "gbm", "lr_coral", "gbm_coral"]   # the four supervised variants; BEST_SUP = max over them (oracle)
DRAWS = {1: 10, 3: 10, 10: 10}


# ------------------------------------------------------------------ data
def load_lab(lab):
    files = sorted(glob.glob(f"{L.WORK}/{lab}/*.npz"))
    parts = [dict(np.load(f, allow_pickle=False)) for f in files]
    hn = parts[0]["hand_names"]; c4 = np.array([n.startswith("C4_") for n in hn])
    out = dict(y=np.concatenate([p["y"] for p in parts]), unit=np.concatenate([p["unit"] for p in parts]))
    out["unit"] = np.array([f"{lab}:{u}" for u in out["unit"]])
    for b in ("ubm_base_ch", "ubm_base_perm_ch", "ubm_c4_ch", "hand", "art", "amp"):
        out[b] = np.concatenate([np.asarray(p[b], np.float32) for p in parts])
    out["hand_c4"] = out["hand"][:, c4]
    out["eog"] = out["art"][:, -4:]           # EOG1 block (4 features)
    out["lab"] = np.array([lab] * len(out["y"]))
    return out


def build_table(As):
    """Concatenate labs; per-night z of every block (label-free, all kept epochs of the night)."""
    T = {k: np.concatenate([As[l][k] for l in As]) for k in ("y", "unit", "lab")}
    for b in ("ubm_base_ch", "ubm_base_perm_ch", "ubm_c4_ch", "hand", "art", "amp", "hand_c4", "eog"):
        T[b] = np.concatenate([L.unit_z(As[l][b].astype(np.float64), As[l]["unit"]).astype(np.float32) for l in As])
    T["hart"] = np.concatenate([T["hand"], T["art"], T["amp"]], 1)
    return T


FEATS = {"ubm": "ubm_base_ch", "perm": "ubm_base_perm_ch", "hand": "hand", "hart": "hart",
         "ubm_c4": "ubm_c4_ch", "hand_c4": "hand_c4"}


def gstd(Xa, Xt):
    mu, sd = Xa.mean(0), Xa.std(0) + 1e-8
    return (Xa - mu) / sd, (Xt - mu) / sd


def blocks_eog(T, base, ai, ti):
    """'with EOG' condition: base block and EOG block, each globally standardised on the archive and row-L2-normalised,
    concatenated with equal weight."""
    Xa, Xt = gstd(T[FEATS.get(base, base)][ai], T[FEATS.get(base, base)][ti])
    Ea, Et = gstd(T["eog"][ai], T["eog"][ti])
    return np.c_[L.l2n(Xa), L.l2n(Ea)], np.c_[L.l2n(Xt), L.l2n(Et)]


# ------------------------------------------------------------------ predictors
def topk(Xt, Xa, kmax=20, csls_r=None, block=2048):
    Xt, Xa = L.l2n(Xt.astype(np.float32)), L.l2n(Xa.astype(np.float32))
    nb = np.zeros((len(Xt), kmax), np.int64); sim = np.zeros((len(Xt), kmax), np.float32)
    for i in range(0, len(Xt), block):
        S = Xt[i:i + block] @ Xa.T
        if csls_r is not None:
            S = 2 * S - csls_r[None, :]
        part = np.argpartition(-S, kmax, axis=1)[:, :kmax]
        o = np.take_along_axis(S, part, 1).argsort(1)[:, ::-1]
        nb[i:i + block] = np.take_along_axis(part, o, 1); sim[i:i + block] = np.take_along_axis(S, nb[i:i + block], 1)
    return nb, sim


def csls_r(Xa, Xt, k=10, block=2048):
    """Hubness penalty of each archive item: mean cosine to its k nearest target windows (label-free)."""
    Xt, Xa = L.l2n(Xt.astype(np.float32)), L.l2n(Xa.astype(np.float32)); r = np.zeros(len(Xa), np.float32)
    for i in range(0, len(Xa), block):
        S = Xa[i:i + block] @ Xt.T
        r[i:i + block] = -np.sort(-np.partition(-S, k, axis=1)[:, :k], 1).mean(1) if S.shape[1] > k else S.mean(1)
    return r


def vote(nb, ya, k=K_MAIN, sim=None, classes=CL5):
    """S2 knn_vote (majority; ties -> lowest class index) or distance-weighted (cosine weights)."""
    lab = ya[nb[:, :k]]
    w = np.ones_like(lab, np.float64) if sim is None else np.maximum(sim[:, :k], 0) + 1e-9
    votes = np.stack([((lab == c) * w).sum(1) for c in classes], 1)
    return classes[votes.argmax(1)]


def coral(Xs, Xt):
    """CORAL (Sun et al. 2016): re-colour source features with the target covariance (both + identity)."""
    def msqrt(C, inv=False):
        w, V = np.linalg.eigh(C); w = np.maximum(w, 1e-8)
        return (V * (w ** (-0.5 if inv else 0.5))) @ V.T
    Cs = np.cov(Xs, rowvar=False) + np.eye(Xs.shape[1]); Ct = np.cov(Xt, rowvar=False) + np.eye(Xs.shape[1])
    return Xs @ msqrt(Cs, inv=True) @ msqrt(Ct)


def fit_predict(kind, Xa, ya, Xt):
    """Returns class probabilities on Xt (columns = sorted classes present in ya) and the class list."""
    if kind.startswith("lr"):
        from sklearn.linear_model import LogisticRegression
        m = LogisticRegression(C=1.0, max_iter=2000, class_weight="balanced").fit(Xa, ya)
    else:
        import lightgbm as lgb
        m = lgb.LGBMClassifier(n_estimators=200, class_weight="balanced", verbose=-1, n_jobs=4, random_state=0).fit(Xa, ya)
    return m.predict_proba(Xt), m.classes_


def em_prior(P, iters=200, tol=1e-6):
    """Saerens et al. (2002) EM label-shift adaptation. Models are class-balanced, so the training prior is uniform."""
    k = P.shape[1]; p0 = np.full(k, 1.0 / k); p = p0.copy()
    for _ in range(iters):
        Q = P * (p / p0); Q /= Q.sum(1, keepdims=True); pn = Q.mean(0)
        if np.abs(pn - p).max() < tol:
            p = pn; break
        p = pn
    Q = P * (p / p0)
    return Q / Q.sum(1, keepdims=True)


# ------------------------------------------------------------------ metrics
def cm_nights(yt, yp, units, K=5):
    us = np.unique(units)
    return us, np.stack([np.bincount(yt[units == u] * K + yp[units == u], minlength=K * K).reshape(K, K) for u in us])


def kappa_cm(cm):
    n = cm.sum()
    if n == 0:
        return np.nan
    po = np.trace(cm) / n; pe = (cm.sum(0) * cm.sum(1)).sum() / n ** 2
    return float((po - pe) / (1 - pe)) if pe < 1 else 0.0


def f1_cm(cm):
    tp = np.diag(cm); p = cm.sum(0); r = cm.sum(1)
    return {int(c): float(2 * tp[c] / (p[c] + r[c])) if (p[c] + r[c]) > 0 else float("nan") for c in range(len(cm))}


def paired(cmA, cmB, seed=0, n_boot=N_BOOT, n_swap=N_SWAP):
    """Night bootstrap CI of kappa(A)-kappa(B) and night-wise arm-swap permutation p."""
    rng = np.random.default_rng(seed); n = len(cmA)
    d = kappa_cm(cmA.sum(0)) - kappa_cm(cmB.sum(0))
    bd = np.array([kappa_cm(cmA[i].sum(0)) - kappa_cm(cmB[i].sum(0)) for i in (rng.integers(0, n, n) for _ in range(n_boot))])
    sw = []
    for _ in range(n_swap):
        s = rng.random(n) < 0.5
        A = np.where(s[:, None, None], cmB, cmA).sum(0); B = np.where(s[:, None, None], cmA, cmB).sum(0)
        sw.append(kappa_cm(A) - kappa_cm(B))
    sw = np.array(sw)
    r = dict(delta=float(d), a=kappa_cm(cmA.sum(0)), b=kappa_cm(cmB.sum(0)),
             ci=[float(np.nanpercentile(bd, 2.5)), float(np.nanpercentile(bd, 97.5))],
             p_boot=float((bd <= 0).mean()), p_swap=float((1 + (sw >= d).sum()) / (1 + n_swap)))
    r["p"] = max(r["p_boot"], r["p_swap"])
    return r


def holm(ps):
    ps = np.asarray(ps, float); o = np.argsort(ps); m = len(ps); adj = np.zeros(m); run = 0
    for r, i in enumerate(o):
        run = max(run, (m - r) * ps[i]); adj[i] = min(1.0, run)
    return adj


# ------------------------------------------------------------------ one experiment: archive rows -> target rows
def experiment(T, ai, ti, knn_arms=("ubm", "perm", "hand", "hart"), sup_feats=("hand",), sup_kinds=SUP,
               classes=CL5, extra=False, prior=False, store_nb=False):
    """ai/ti: boolean masks over T (archive = ALL windows of archive nights; target = ALL windows of target nights).
    Training/pile uses archive rows with label in `classes`; scoring uses target rows with label in `classes`."""
    ya_all, yt_all = T["y"][ai], T["y"][ti]
    la = np.isin(ya_all, classes); lt = np.isin(yt_all, classes)
    ya, yt = ya_all[la], yt_all[lt]; ut = T["unit"][ti][lt]
    preds, out_nb, probs = {}, {}, {}
    for arm in knn_arms:
        Xa, Xt = gstd(T[FEATS[arm]][ai], T[FEATS[arm]][ti])
        nb, sim = topk(Xt[lt], Xa[la], 20)
        preds[f"knn_{arm}"] = vote(nb, ya, K_MAIN, classes=classes)
        if arm == "ubm":
            out_nb["ubm"] = nb
            if extra:
                for k in (5, 20):
                    preds[f"knn_ubm_k{k}"] = vote(nb, ya, k, classes=classes)
                preds["knn_ubm_dw"] = vote(nb, ya, K_MAIN, sim=sim, classes=classes)
                r = csls_r(Xa[la], Xt)                     # target windows: all windows of the target lab
                nbc, _ = topk(Xt[lt], Xa[la], 20, csls_r=r)
                preds["knn_ubm_csls"] = vote(nbc, ya, K_MAIN, classes=classes)
                occ = np.bincount(nb[:, :K_MAIN].ravel(), minlength=la.sum())
                from scipy.stats import skew
                out_nb["hub_skew"] = float(skew(occ)); out_nb["hub_top1pct_share"] = float(
                    np.sort(occ)[::-1][:max(1, len(occ) // 100)].sum() / occ.sum())
    for f in sup_feats:
        Xa, Xt = gstd(T[FEATS[f]][ai], T[FEATS[f]][ti])
        for kind in sup_kinds:
            Xtr = coral(Xa, Xt) if kind.endswith("coral") else Xa
            P, cls = fit_predict(kind, Xtr[la], ya, Xt[lt])
            preds[f"{kind}_{f}"] = cls[P.argmax(1)]
            if prior:
                preds[f"{kind}_{f}_em"] = cls[em_prior(P).argmax(1)]
    K = 5
    cms = {m: cm_nights(yt, p.astype(int), ut, K)[1] for m, p in preds.items()}
    return dict(yt=yt, ya=ya, ut=ut, preds=preds, cms=cms, nb=out_nb)


def best_sup(E, feat="hand", em=False):
    cands = [f"{k}_{feat}{'_em' if em else ''}" for k in SUP if f"{k}_{feat}{'_em' if em else ''}" in E["cms"]]
    return max(cands, key=lambda m: kappa_cm(E["cms"][m].sum(0)))


def kappas(E):
    return {m: kappa_cm(c.sum(0)) for m, c in E["cms"].items()}


def label_null_knn(nb, ya, ua, yt, ut, seed=0, n=N_LNULL, classes=CL5):
    rng = np.random.default_rng(seed); idx = [np.nonzero(ua == u)[0] for u in np.unique(ua)]
    out = np.zeros(n)
    for r in range(n):
        yp = ya.copy()
        for ii in idx:
            yp[ii] = ya[rng.permutation(ii)]
        out[r] = kappa_cm(np.bincount(yt * 5 + vote(nb, yp, K_MAIN, classes=classes), minlength=25).reshape(5, 5))
    return out


# ------------------------------------------------------------------ analysis
def night_masks(T, lab):
    return T["lab"] == lab


def run(quick=False):
    os.makedirs(RES, exist_ok=True)
    t00 = time.time()
    As = {lab: load_lab(lab) for lab in LABS}
    T = build_table(As)
    res = dict(n_nights={l: int(len(np.unique(As[l]["unit"]))) for l in LABS},
               n_scored={l: int((As[l]["y"] >= 0).sum()) for l in LABS},
               class_counts={l: {int(c): int((As[l]["y"] == c).sum()) for c in CL5} for l in LABS})
    log = lambda *a: print(f"[{time.time() - t00:6.0f}s]", *a, flush=True)
    # ---------------- PRIMARY: L0 leave-one-lab-out
    prim, E0 = {}, {}
    for tl in LABS:
        ti = T["lab"] == tl; ai = ~ti
        E = experiment(T, ai, ti, sup_feats=("hand", "hart"), extra=True, prior=True)
        E0[tl] = E; kp = kappas(E); bs = best_sup(E)
        r = dict(kappa=kp, best_sup=bs, hub=E["nb"].get("hub_skew"), hub_top1=E["nb"].get("hub_top1pct_share"))
        r["P"] = paired(E["cms"]["knn_ubm"], E["cms"][bs], seed=10)
        r["ubm_vs_perm"] = paired(E["cms"]["knn_ubm"], E["cms"]["knn_perm"], seed=20, n_swap=10)
        ua = T["unit"][ai][np.isin(T["y"][ai], CL5)]
        ln = label_null_knn(E["nb"]["ubm"], E["ya"], ua, E["yt"], E["ut"], seed=30)
        r["label_null"] = dict(mean=float(ln.mean()), p95=float(np.percentile(ln, 95)),
                               p=float((1 + (ln >= kp["knn_ubm"]).sum()) / (1 + len(ln))))
        # source-prior classifier (draw from the archive's stage distribution)
        rng = np.random.default_rng(40); pri = np.bincount(E["ya"], minlength=5) / len(E["ya"])
        r["prior_clf_kappa"] = float(np.mean([kappa_cm(np.bincount(E["yt"] * 5 + rng.choice(5, len(E["yt"]), p=pri),
                                                                 minlength=25).reshape(5, 5)) for _ in range(200)]))
        r["prior_majority_kappa"] = 0.0
        bse = best_sup(E, em=True); r["best_sup_em"] = bse
        r["K_PRIOR"] = paired(E["cms"]["knn_ubm"], E["cms"][bse], seed=41, n_swap=10)
        bsa = best_sup(E, "hart"); r["best_sup_hart"] = bsa
        r["K_ART"] = paired(E["cms"]["knn_ubm"], E["cms"][bsa], seed=42, n_swap=10)
        r["csls_delta"] = kp["knn_ubm_csls"] - kp[bs]
        cm_all = {m: E["cms"][m].sum(0) for m in E["cms"]}
        r["f1"] = {m: f1_cm(cm_all[m]) for m in ("knn_ubm", "knn_hand", "knn_perm", bs)}
        r["confusion"] = {m: cm_all[m].tolist() for m in ("knn_ubm", bs)}
        r["pred_dist"] = {m: (np.bincount(E["preds"][m].astype(int), minlength=5) / len(E["yt"])).tolist()
                          for m in ("knn_ubm", bs)}
        r["true_dist"] = (np.bincount(E["yt"], minlength=5) / len(E["yt"])).tolist()
        prim[tl] = r
        log("L0", tl, {m: round(v, 3) for m, v in kp.items()})
        json.dump(strip(dict(primary=prim)), open(f"{RES}/partial_primary.json", "w"), indent=1, default=float)
    res["primary"] = prim
    # ---------------- K-WAKE: 4-class, Wake removed from archive pile and target scoring, all arms retrained
    kw = {}
    for tl in LABS:
        ti = T["lab"] == tl
        E = experiment(T, ~ti, ti, knn_arms=("ubm", "perm"), classes=np.arange(1, 5))
        bs = best_sup(E); kw[tl] = dict(kappa=kappas(E), best_sup=bs,
                                       P=paired(E["cms"]["knn_ubm"], E["cms"][bs], seed=50, n_swap=10))
        log("noW", tl, round(kw[tl]["P"]["delta"], 3))
    res["K_WAKE"] = kw
    # ---------------- K-CHANNEL: C4 only (UBM re-embedded from C4 alone; HAND C4 columns)
    kc = {}
    for tl in LABS:
        ti = T["lab"] == tl
        E = experiment(T, ~ti, ti, knn_arms=("ubm_c4",), sup_feats=("hand_c4",))
        bs = best_sup(E, "hand_c4"); kp = kappas(E)
        kc[tl] = dict(kappa=kp, best_sup=bs, delta=kp["knn_ubm_c4"] - kp[bs],
                      P=paired(E["cms"]["knn_ubm_c4"], E["cms"][bs], seed=60, n_swap=10))
        log("C4", tl, round(kc[tl]["delta"], 3))
    res["K_CHANNEL"] = kc
    # ---------------- K-SOURCE: drop one source lab (two-lab archives)
    ks = {}
    for tl in LABS:
        ti = T["lab"] == tl; ks[tl] = {}
        for drop in [l for l in LABS if l != tl]:
            ai = ~ti & (T["lab"] != drop)
            E = experiment(T, ai, ti, knn_arms=("ubm",))
            kp = kappas(E); bs = best_sup(E)
            ks[tl][f"without_{drop}"] = dict(knn_ubm=kp["knn_ubm"], best_sup=bs, best_sup_kappa=kp[bs],
                                             delta=kp["knn_ubm"] - kp[bs])
        log("drop-source", tl, {k: round(v["delta"], 3) for k, v in ks[tl].items()})
    res["K_SOURCE"] = ks
    # ---------------- 12 ordered pairs (single-lab archive -> target), L0
    pairs = {}
    for sl, tl in itertools.permutations(LABS, 2):
        E = experiment(T, T["lab"] == sl, T["lab"] == tl)
        kp = kappas(E); bs = best_sup(E)
        pairs[f"{sl}->{tl}"] = dict(kappa=kp, best_sup=bs, delta=kp["knn_ubm"] - kp[bs],
                                    delta_lr_hand=kp["knn_ubm"] - kp["lr_hand"])
        log("pair", sl, tl, round(pairs[f"{sl}->{tl}"]["delta"], 3))
    res["pairs"] = pairs
    # ---------------- secondary: LR on UBM*, LR on HANDz+UBM*, with-EOG condition, lab fingerprint
    sec = {}
    for tl in LABS:
        ti = T["lab"] == tl; ai = ~ti
        ya_all = T["y"][ai]; la = ya_all >= 0; lt = T["y"][ti] >= 0
        yt, ut = T["y"][ti][lt], T["unit"][ti][lt]
        s = {}
        Xa, Xt = gstd(T["ubm_base_ch"][ai], T["ubm_base_ch"][ti])
        Ha, Ht = gstd(T["hand"][ai], T["hand"][ti])
        for name, (A_, B_) in (("lr_ubm", (Xa, Xt)), ("lr_hand_ubm", (np.c_[Ha, Xa], np.c_[Ht, Xt]))):
            P, cls = fit_predict("lr", A_[la], ya_all[la], B_[lt])
            s[name] = kappa_cm(np.bincount(yt * 5 + cls[P.argmax(1)], minlength=25).reshape(5, 5))
        Ua, Ut = blocks_eog(T, "ubm", ai, ti); nb, _ = topk(Ut[lt], Ua[la], 20)
        s["knn_ubm_eog"] = kappa_cm(np.bincount(yt * 5 + vote(nb, ya_all[la]), minlength=25).reshape(5, 5))
        HEa, HEt = np.c_[Ha, gstd(T["eog"][ai], T["eog"][ti])[0]], np.c_[Ht, gstd(T["eog"][ai], T["eog"][ti])[1]]
        for kind in SUP:
            Xtr = coral(HEa, HEt) if kind.endswith("coral") else HEa
            P, cls = fit_predict(kind, Xtr[la], ya_all[la], HEt[lt])
            s[f"{kind}_hand_eog"] = kappa_cm(np.bincount(yt * 5 + cls[P.argmax(1)], minlength=25).reshape(5, 5))
        s["eog_delta"] = s["knn_ubm_eog"] - max(s[f"{k}_hand_eog"] for k in SUP)
        sec[tl] = s; log("secondary", tl, {k: round(v, 3) for k, v in s.items()})
    sec["lab_id"] = lab_id(T)
    log("lab-id", sec["lab_id"])
    res["secondary"] = sec
    json.dump(strip(res), open(f"{RES}/partial_all.json", "w"), indent=1, default=float)
    # ---------------- secondary: L1 / L3 / L10 curves
    if not quick:
        res["curves"] = curves(T, log)
    res["verdict"] = verdict(res)
    json.dump(strip(res), open(f"{RES}/results.json", "w"), indent=1, default=float)
    log("VERDICT", res["verdict"]["verdict"])
    return res


def curves(T, log):
    out = {}
    for tl in LABS:
        nights = np.unique(T["unit"][T["lab"] == tl]); out[tl] = {}
        for n, nd in DRAWS.items():
            rows = []
            for d in range(nd):
                rng = np.random.default_rng(1000 * n + d + 17 * LABS.index(tl))
                lab_n = set(rng.choice(nights, n, replace=False))
                add = np.isin(T["unit"], list(lab_n)); ti = (T["lab"] == tl) & ~add; ai = (T["lab"] != tl) | add
                E = experiment(T, ai, ti, knn_arms=("ubm", "hand"))
                kp = kappas(E); bs = best_sup(E)
                rows.append(dict(knn_ubm=kp["knn_ubm"], knn_hand=kp["knn_hand"], best_sup=kp[bs], best_sup_arm=bs,
                                 **{s: kp[f"{s}_hand"] for s in SUP}))
            agg = {k: [float(np.mean([r[k] for r in rows])), float(np.std([r[k] for r in rows]))]
                   for k in rows[0] if k != "best_sup_arm"}
            dl = [r["knn_ubm"] - r["best_sup"] for r in rows]
            agg["delta_mean"] = float(np.mean(dl)); agg["delta_sd"] = float(np.std(dl))
            agg["frac_draws_knn_ubm_ahead"] = float(np.mean([x > 0 for x in dl]))
            out[tl][f"L{n}"] = agg; log("curve", tl, n, round(agg["delta_mean"], 3))
    return out


def lab_id(T):
    """Balanced accuracy of predicting the LAB (dataset, not person) from each representation; 4-fold by night."""
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import balanced_accuracy_score
    m = T["y"] >= 0; rng = np.random.default_rng(0)
    units = np.unique(T["unit"][m]); fold = dict(zip(units, rng.integers(0, 4, len(units))))
    f = np.array([fold[u] for u in T["unit"][m]]); lab = T["lab"][m]
    sub = rng.random(m.sum()) < 0.35  # subsample epochs for speed
    out = {}
    for name in ("ubm", "perm", "hand"):
        X = T[FEATS[name]][m]; pr = np.empty(len(lab), object)
        for k in range(4):
            tr, te = (f != k) & sub, f == k
            Xa, Xt = gstd(X[tr], X[te])
            pr[te] = LogisticRegression(C=1.0, max_iter=1000).fit(Xa, lab[tr]).predict(Xt)
        out[name] = float(balanced_accuracy_score(lab, pr))
    return out


def verdict(res):
    P = res["primary"]; labs = [l for l in LABS if l in P]
    adj = dict(zip(labs, holm([P[l]["P"]["p"] for l in labs])))
    v = dict(holm=adj, labs={})
    for l in labs:
        r = P[l]
        ok = bool(r["P"]["delta"] >= BAR and adj[l] < 0.05 and r["label_null"]["p"] < 0.05
                  and r["ubm_vs_perm"]["ci"][0] > 0)
        kills = dict(K_PRIOR=bool(r["K_PRIOR"]["ci"][0] <= 0 or r["prior_clf_kappa"] >= r["kappa"]["knn_ubm"] - BAR),
                     K_ART=bool(r["K_ART"]["ci"][0] <= 0),
                     K_WAKE=bool(res["K_WAKE"][l]["P"]["ci"][0] <= 0),
                     K_HUB=bool(r["csls_delta"] <= 0),
                     K_SOURCE=bool(sum(x["delta"] <= 0 for x in res["K_SOURCE"][l].values()) >= 2),
                     K_CHANNEL=bool(res["K_CHANNEL"][l]["delta"] <= 0))
        v["labs"][l] = dict(pass_before_kills=ok, kills=kills, pass_after_kills=bool(ok and not any(kills.values())))
    nb = sum(v["labs"][l]["pass_before_kills"] for l in labs); na = sum(v["labs"][l]["pass_after_kills"] for l in labs)
    npos = sum(p["delta"] > 0 for p in res["pairs"].values())
    v.update(n_pass_before_kills=int(nb), n_pass_after_kills=int(na), pairs_positive=f"{npos}/{len(res['pairs'])}",
             pairs_condition=bool(npos >= 7))
    sig_small = sum(P[l]["P"]["delta"] > 0 and adj[l] < 0.05 for l in labs)
    if nb >= 3 and na >= 3 and v["pairs_condition"]:
        v["verdict"] = "STRONG"
    elif nb >= 3:
        v["verdict"] = "KILLED"
    elif na >= 1 or sig_small >= 3:
        v["verdict"] = "WEAK"
    else:
        v["verdict"] = "NULL"
    return v


def strip(o):
    if isinstance(o, dict):
        return {str(k): strip(v) for k, v in o.items() if k not in ("nb",)}
    if isinstance(o, (list, tuple)):
        return [strip(x) for x in o]
    if isinstance(o, np.floating):
        return float(o)
    if isinstance(o, np.integer):
        return int(o)
    if isinstance(o, np.bool_):
        return bool(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    return o


# ------------------------------------------------------------------ self-test (synthetic, planted structure)
def selftest():
    """4 synthetic labs. 'ubm' carries a lab-invariant class signal plus a per-night offset; 'hand' carries the class
    signal through a LAB-SPECIFIC random rotation (so supervised transfer breaks, CORAL partly fixes); 'perm' is noise.
    Checks: kappa implementation vs sklearn; label null ~0; kNN-ubm >> kNN-perm; unit_z per night; pipeline runs."""
    global N_BOOT, N_SWAP, N_LNULL
    from sklearn.metrics import cohen_kappa_score
    N_BOOT, N_SWAP, N_LNULL = 200, 100, 50
    rng = np.random.default_rng(0); As = {}
    proto = rng.standard_normal((5, 24)) * 1.2
    for li, lab in enumerate(LABS):
        R = np.linalg.qr(rng.standard_normal((24, 24)))[0]; rows = []
        for n in range(6):
            y = rng.choice(5, 240, p=[.15, .1, .45, .15, .15]); y[::11] = -1
            off = rng.standard_normal(24) * 3
            sig = proto[np.maximum(y, 0)]
            ubm = sig + off + rng.standard_normal((240, 24))
            hand = (sig @ R) * (1 + li) + off + rng.standard_normal((240, 24))
            rows.append(dict(y=y, unit=np.array([f"{lab}:n{n}"] * 240), ubm_base_ch=ubm, ubm_base_perm_ch=rng.standard_normal((240, 24)),
                             ubm_c4_ch=ubm[:, :8], hand=hand, art=rng.standard_normal((240, 22)),
                             amp=rng.standard_normal((240, 8))))
        A = {k: np.concatenate([r[k] for r in rows]) for k in rows[0]}
        A["hand_c4"] = A["hand"][:, :8]; A["eog"] = A["art"][:, -4:]; A["lab"] = np.array([lab] * len(A["y"]))
        As[lab] = A
    T = build_table(As)
    ti = T["lab"] == "hmc"
    E = experiment(T, ~ti, ti, sup_feats=("hand",), extra=True, prior=True)
    kp = kappas(E)
    yp = E["preds"]["knn_ubm"].astype(int)
    assert abs(kp["knn_ubm"] - cohen_kappa_score(E["yt"], yp)) < 1e-9, "kappa mismatch"
    print({k: round(v, 3) for k, v in kp.items()})
    assert kp["knn_ubm"] > 0.8 and kp["knn_perm"] < 0.1, "planted structure not recovered"
    assert kp["lr_hand"] < kp["knn_ubm"], "rotation should break supervised transfer"
    ua = T["unit"][~ti][np.isin(T["y"][~ti], CL5)]
    ln = label_null_knn(E["nb"]["ubm"], E["ya"], ua, E["yt"], E["ut"], n=50)
    print("label null mean", round(ln.mean(), 3)); assert abs(ln.mean()) < 0.05
    pr = paired(E["cms"]["knn_ubm"], E["cms"]["lr_hand"]); print("paired", {k: pr[k] for k in ("delta", "ci", "p")})
    assert pr["p"] < 0.05
    pr0 = paired(E["cms"]["knn_ubm"], E["cms"]["knn_ubm"]); assert abs(pr0["delta"]) < 1e-12
    Z = T["ubm_base_ch"][T["unit"] == "boas:n0"]; assert np.allclose(Z.mean(0), 0, atol=1e-4)
    print("SELFTEST OK")


if __name__ == "__main__":
    if sys.argv[1] == "selftest":
        selftest()
    else:
        run(quick="--quick" in sys.argv)
