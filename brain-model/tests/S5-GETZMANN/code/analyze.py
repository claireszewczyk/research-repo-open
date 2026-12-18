"""S5 label-free retrieval on Getzmann ds005385: analysis exactly as pre-registered in docs/preregistration.md.
usage: python analyze.py selftest | python analyze.py run
No model is fitted on labels for any retrieval number. Labels only score neighbours (P1) or are the votes of
reference windows from OTHER labs (P2). Supervised classifiers appear only as clearly separated secondaries.
"""
import glob, json, os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import s5lib as L

RES = os.environ.get("S5_RES", "DATA_DIR/ubm-research/s5_getzmann/results")
N_BOOT, N_PERM, PCA_K, CSLS_K, K = 2000, 1000, 32, 10, 5
BAR = 0.03
UBM, PERM = "ubm_base_ch|z", "ubm_base_perm_ch|z"
HAA = "haa|z"  # HANDz + ARTz + AMPz concatenated (S2 posthoc.py arm), the hardest handcrafted arm
HAND_C = ["hand|raw", "hand|z", "hand|zw"]
ART_C = ["art|raw", "art|z", "art|zw"]
TIME_C = ["time|raw", "time|z"]
AMP_C = ["amp|raw", "amp|z"]
FILE_C = ["filep|raw", "filep|z"]
REPORT = ["ubm_base_ch|raw", "ubm_base_tm|z", "ubm_base_perm_ch|raw"]
SYN = None


# ------------------------------------------------------------------ data
def load_lab(lab):
    if lab == "SYN":
        return SYN
    files = sorted(glob.glob(f"{L.WORK}/{lab}/*.npz"))
    parts = [dict(np.load(f, allow_pickle=False)) for f in files]
    keys = [k for k in parts[0] if not k.startswith("meta_") and all(k in p for p in parts)]
    A = {k: np.concatenate([p[k] for p in parts]) for k in keys}
    A["n_units"] = len(parts)
    return A


def transform(A, base, t, mask):
    if base == "haa":
        return np.concatenate([transform(A, b, t, mask) for b in ("hand", "art", "amp")], 1)
    X = A[base]
    if t == "raw":
        Xt = L.global_std(np.asarray(X[mask], np.float32))
    elif t == "z":
        Xt = L.global_std(L.unit_z(X, A["unit"])[mask])  # z over ALL windows of the unit (label-free), then mask
    elif t == "zw":
        Xt = L.pca_whiten(L.unit_z(X, A["unit"])[mask], PCA_K).astype(np.float32)
    return np.nan_to_num(Xt)


def residualise(X, Z):
    Z1 = np.c_[Z, np.ones(len(Z))].astype(np.float64)
    beta, *_ = np.linalg.lstsq(Z1, np.asarray(X, np.float64), rcond=None)
    return (X - Z1 @ beta).astype(np.float32)


# ------------------------------------------------------------------ metrics (S2, unchanged)
def evaluate(X, y, subj, ap=False, csls=False):
    nb = L.knn_other_subject(X, subj, 20, csls_k=CSLS_K if csls else 0)
    out = dict(nb=nb, p1=L.per_query_prec(nb, y, 1), p5=L.per_query_prec(nb, y, 5), p20=L.per_query_prec(nb, y, 20),
               hub=L.hubness_skew(nb, 5))
    if ap:
        out["ap"] = L.ranks_ap(X, y, subj)
    return out


def paired_boot(va, vb, y, subj, n=N_BOOT, seed=0):
    rng = np.random.default_rng(seed); us = np.unique(subj)
    idx = {u: np.nonzero(subj == u)[0] for u in us}; cl = np.unique(y)
    d = np.zeros(n)
    for b in range(n):
        p = np.concatenate([idx[u] for u in rng.choice(us, len(us))])
        yy = y[p]; pr = [c for c in cl if (yy == c).any()]
        d[b] = np.mean([va[p][yy == c].mean() for c in pr]) - np.mean([vb[p][yy == c].mean() for c in pr])
    return d


def perm_null(nb_a, nb_b, y, subj, n=N_PERM, seed=1):
    """Within-subject label permutation (keeps each subject's class composition); neighbour lists fixed."""
    rng = np.random.default_rng(seed); out = np.zeros(n)
    idx = [np.nonzero(subj == u)[0] for u in np.unique(subj)]
    for r in range(n):
        yp = y.copy()
        for ii in idx:
            yp[ii] = y[rng.permutation(ii)]
        out[r] = L.macro(L.per_query_prec(nb_a, yp, K), yp) - L.macro(L.per_query_prec(nb_b, yp, K), yp)
    return out


def contrast(ea, eb, y, subj, seed=0, do_perm=True):
    va, vb = ea["p5"], eb["p5"]
    d = L.macro(va, y) - L.macro(vb, y)
    bd = paired_boot(va, vb, y, subj, seed=seed)
    r = dict(delta=d, a=L.macro(va, y), b=L.macro(vb, y), ci=[float(np.percentile(bd, 2.5)), float(np.percentile(bd, 97.5))],
             p_boot=float((bd <= 0).mean()))
    if do_perm:
        pn = perm_null(ea["nb"], eb["nb"], y, subj, seed=seed + 1)
        r.update(p_perm=float((1 + (pn >= d).sum()) / (1 + len(pn))), null_mean=float(pn.mean()), null_sd=float(pn.std()))
        r["p"] = max(r["p_boot"], r["p_perm"])
    return r


def holm(ps):
    ps = np.asarray(ps, float); o = np.argsort(ps); m = len(ps); adj = np.zeros(m); run = 0
    for r, i in enumerate(o):
        run = max(run, (m - r) * ps[i]); adj[i] = min(1.0, run)
    return adj


def mutual_delta(nba, nbb, y):
    def mutual(nb):
        top = nb[:, :5]; sets = [set(r) for r in top]; vals = []
        for q in range(len(top)):
            m = [j for j in top[q] if q in sets[j]]
            vals.append(np.mean(y[m] == y[q]) if m else np.nan)
        return np.array(vals)
    ma, mb = mutual(nba), mutual(nbb); cl = np.unique(y)
    return (float(np.nanmean([np.nanmean(ma[y == c]) - np.nanmean(mb[y == c]) for c in cl])),
            float((~np.isnan(ma)).mean()), float((~np.isnan(mb)).mean()))


def summarise(R, y):
    out = {}
    for a, r in R.items():
        out[a] = dict(macro_p1=L.macro(r["p1"], y), macro_p5=L.macro(r["p5"], y), macro_p20=L.macro(r["p20"], y),
                      hub_skew5=r["hub"], per_class_p5={int(c): float(r["p5"][y == c].mean()) for c in np.unique(y)})
        if "ap" in r:
            out[a]["macro_map"] = L.macro(r["ap"], y)
    return out


def best(S, cands):
    cands = [c for c in cands if c in S]
    return max(cands, key=lambda a: S[a]["macro_p5"])


# ------------------------------------------------------------------ P1 + kills (Getzmann)
def run_p1(A, log=print):
    res = dict(n_units=int(A["n_units"]))
    mask = A["y"] >= 0
    y, subj = A["y"][mask], A["subj"][mask]
    res["n"] = int(len(y)); res["class_counts"] = {int(c): int((y == c).sum()) for c in np.unique(y)}
    R, X = {}, {}
    arms = [UBM, PERM, HAA] + HAND_C + ART_C + TIME_C + AMP_C + FILE_C + REPORT
    for a in arms:
        b, t = a.split("|")
        if b != "haa" and b not in A:
            continue
        X[a] = transform(A, b, t, mask)
        R[a] = evaluate(X[a], y, subj, ap=a in (UBM, HAA, PERM, "hand|z"))
        log(f"  arm {a} p5={L.macro(R[a]['p5'], y):.4f}")
        if a in REPORT or a in ("ubm_base_tm|z",):
            del X[a]
    S = summarise(R, y); res["arms"] = S
    hs, ars, ts, fs_ = best(S, HAND_C), best(S, ART_C), best(S, TIME_C), best(S, FILE_C)
    res.update(hand_star=hs, art_star=ars, time_star=ts, file_star=fs_)
    # P1: UBM* vs HAND+ART+AMP
    res["P1"] = contrast(R[UBM], R[HAA], y, subj, seed=10)
    res["P1"]["delta_map"] = S[UBM]["macro_map"] - S[HAA]["macro_map"]
    res["P1_ubm_vs_perm"] = contrast(R[UBM], R[PERM], y, subj, seed=20, do_perm=False)
    res["ubm_vs_hand_star"] = contrast(R[UBM], R[hs], y, subj, seed=12, do_perm=False)
    rng = np.random.default_rng(5)
    res["chance"] = {a: float(np.mean([L.macro(L.per_query_prec(R[a]["nb"], yp, K), yp)
                                       for yp in (rng.permutation(y) for _ in range(200))])) for a in (UBM, HAA)}
    log(f"P1 delta={res['P1']['delta']:.4f} ci={res['P1']['ci']}")
    # ---------------- kills (comparator = HAA, as P1)
    k = {}
    XA, XR, XT, XF = (transform(A, b, "z", mask) for b in ("amp", "art", "time", "filep"))
    def resid_contrast(Z, seed, perm=False):
        ea, eb = evaluate(residualise(X[UBM], Z), y, subj), evaluate(residualise(X[HAA], Z), y, subj)
        return contrast(ea, eb, y, subj, seed=seed, do_perm=perm)
    k["amp_resid"] = resid_contrast(XA, 30, perm=True); k["amp_resid_kill"] = bool(k["amp_resid"]["ci"][0] <= 0)
    k["art_star_p5"] = S[ars]["macro_p5"]; k["art_matches"] = bool(S[ars]["macro_p5"] >= S[UBM]["macro_p5"] - 0.01)
    k["art_resid"] = resid_contrast(XR, 40); k["art_resid_kill"] = bool(k["art_resid"]["ci"][0] <= 0)
    k["art_amp_resid"] = resid_contrast(np.c_[XR, XA], 41, perm=True)
    k["time_star_p5"] = S[ts]["macro_p5"]; k["time_matches"] = bool(S[ts]["macro_p5"] >= S[UBM]["macro_p5"] - 0.01)
    k["time_resid"] = resid_contrast(XT, 42); k["time_resid_kill"] = bool(k["time_resid"]["ci"][0] <= 0)
    k["file_star_p5"] = S[fs_]["macro_p5"]; k["file_matches"] = bool(S[fs_]["macro_p5"] >= S[UBM]["macro_p5"] - 0.01)
    k["file_resid"] = resid_contrast(XF, 43); k["file_resid_kill"] = bool(k["file_resid"]["ci"][0] <= 0)
    k["all_twins_resid"] = resid_contrast(np.c_[XA, XR, XT, XF], 44)
    log("  residualisation kills done")
    ca, cb = evaluate(X[UBM], y, subj, csls=True), evaluate(X[HAA], y, subj, csls=True)
    k["csls_delta"] = L.macro(ca["p5"], y) - L.macro(cb["p5"], y)
    k["mutual_delta"], k["mutual_cov_ubm"], k["mutual_cov_haa"] = mutual_delta(R[UBM]["nb"], R[HAA]["nb"], y)
    k["hub_kill"] = bool(k["csls_delta"] <= 0 or k["mutual_delta"] <= 0)
    cl = np.unique(y); va, vb = R[UBM]["p5"], R[HAA]["p5"]
    k["per_class_delta"] = {int(c): float(va[y == c].mean() - vb[y == c].mean()) for c in cl}
    k["loco_delta"] = {int(c): float(np.mean([va[y == j].mean() - vb[y == j].mean() for j in cl if j != c])) for c in cl}
    k["class_kill"] = bool(min(k["loco_delta"].values()) <= 0.01)
    # equal count: same number of windows per (subject, class); 5 seeded subsamples
    us = np.unique(subj)
    nmin = min(int(((subj == u) & (y == c)).sum()) for u in us for c in cl); ds = []
    for sd in range(5):
        r = np.random.default_rng(11 + sd); keep = np.zeros(len(y), bool)
        for u in us:
            for c in cl:
                ii = np.nonzero((subj == u) & (y == c))[0]; keep[r.choice(ii, nmin, replace=False)] = True
        ea_, eb_ = evaluate(X[UBM][keep], y[keep], subj[keep]), evaluate(X[HAA][keep], y[keep], subj[keep])
        ds.append(L.macro(ea_["p5"], y[keep]) - L.macro(eb_["p5"], y[keep]))
    k["len_nmin_per_class"] = nmin; k["len_subsampled_delta"] = float(np.mean(ds)); k["len_kill"] = bool(np.mean(ds) < BAR)
    from scipy.stats import spearmanr, binomtest
    psd = np.array([L.macro(va[subj == u], y[subj == u]) - L.macro(vb[subj == u], y[subj == u]) for u in us])
    lendiff = [int(((subj == u) & (y == 1)).sum()) - int(((subj == u) & (y == 0)).sum()) for u in us]
    k["spearman_delta_vs_EO_minus_EC_windows"] = float(spearmanr(psd, lendiff)[0])
    loso = [L.macro(va[subj != u], y[subj != u]) - L.macro(vb[subj != u], y[subj != u]) for u in us]
    k["loso_min_delta"] = float(min(loso)); k["loso_kill"] = bool(min(loso) < BAR)
    kp = int((psd > 0).sum()); kn = int((psd < 0).sum())
    k["subjects_delta_pos_neg_tie"] = [kp, kn, int(len(psd) - kp - kn)]
    k["sign_test_p"] = float(binomtest(kp, kp + kn, 0.5, alternative="greater").pvalue) if kp + kn else 1.0
    k["any_kill"] = bool(k["amp_resid_kill"] or k["art_matches"] or k["art_resid_kill"] or k["time_matches"]
                         or k["time_resid_kill"] or k["file_matches"] or k["file_resid_kill"] or k["hub_kill"]
                         or k["class_kill"] or k["len_kill"] or k["loso_kill"])
    res["kills"] = k
    log(f"  kills any={k['any_kill']}")
    # ---------------- descriptive: scaling curve (pile = N random OTHER people; queries = people outside the pile)
    res["scaling"] = scaling(X[UBM], X[HAA], y, subj)
    log("  scaling done")
    # ---------------- descriptive: per age band (group level only; age used for nothing else)
    res["age_band"] = age_bands(va, vb, y, subj)
    # ---------------- secondary: within-Getzmann label transfer (10 subject-grouped folds)
    res["label_transfer"] = label_transfer(X[UBM], X[HAA], transform(A, "hand", "z", mask), y, subj)
    log("  label transfer done")
    return res


def scaling(XU, XH, y, subj, sizes=(10, 30, 60), seeds=5, nq=4000):
    us = np.unique(subj); out = {}
    XUn, XHn = L.l2n(XU), L.l2n(XH)
    for n in [m for m in sizes if m < len(us)]:
        ds, a_, b_ = [], [], []
        for sd in range(seeds):
            r = np.random.default_rng(100 * n + sd)
            pile_u = r.choice(us, n, replace=False)
            pm = np.isin(subj, pile_u); qi = np.nonzero(~pm)[0]
            qi = r.choice(qi, min(nq, len(qi)), replace=False); pi = np.nonzero(pm)[0]
            v = {}
            for nm, Xn in (("u", XUn), ("h", XHn)):
                Sm = Xn[qi] @ Xn[pi].T
                nb = np.argpartition(-Sm, K, axis=1)[:, :K]
                v[nm] = (y[pi][nb] == y[qi][:, None]).mean(1)
            a_.append(L.macro(v["u"], y[qi])); b_.append(L.macro(v["h"], y[qi])); ds.append(a_[-1] - b_[-1])
        out[str(n)] = dict(ubm=float(np.mean(a_)), haa=float(np.mean(b_)), delta=float(np.mean(ds)),
                           delta_sd=float(np.std(ds)))
    return out


def age_bands(va, vb, y, subj):
    import io, subprocess, pandas as pd
    try:
        p = pd.read_csv(io.StringIO(subprocess.run(["curl", "-sfS", f"{L.S3}/ds005385/participants.tsv"],
                                                   capture_output=True, text=True, check=True).stdout), sep="\t")
    except Exception as e:
        return dict(error=str(e))
    age = dict(zip(p.participant_id, p.age)); out = {}
    if not all(s in age for s in np.unique(subj)):
        return dict(skipped="subjects not in participants.tsv (self-test)")
    band = np.array([int(min(age[s], 69) // 10 * 10) for s in subj])
    for b in np.unique(band):
        m = band == b
        out[f"{b}s"] = dict(n_people=int(len(np.unique(subj[m]))), delta=L.macro(va[m], y[m]) - L.macro(vb[m], y[m]),
                            ubm=L.macro(va[m], y[m]), haa=L.macro(vb[m], y[m]))
    return out


def knn_vote(Xq, Xp, yp, k=10):
    Sm = L.l2n(Xq.astype(np.float32)) @ L.l2n(Xp.astype(np.float32)).T
    nb = np.argpartition(-Sm, k, axis=1)[:, :k]; cl = np.unique(yp)
    votes = np.stack([(yp[nb] == c).sum(1) for c in cl], 1)
    return cl[votes.argmax(1)]


def scores(yt, yp):
    from sklearn.metrics import balanced_accuracy_score, cohen_kappa_score
    return dict(bacc=float(balanced_accuracy_score(yt, yp)), kappa=float(cohen_kappa_score(yt, yp)))


def label_transfer(XU, XH, XHz, y, subj, k=10, folds=10):
    from sklearn.linear_model import LogisticRegression
    import lightgbm as lgb
    us = np.unique(subj); fold = {u: i % folds for i, u in enumerate(np.random.default_rng(3).permutation(us))}
    f = np.array([fold[s] for s in subj])
    pred = {m: np.zeros(len(y), int) for m in ("knn_ubm", "knn_haa", "lr_handz", "gbm_handz")}
    for i in range(folds):
        q, p = f == i, f != i
        pred["knn_ubm"][q] = knn_vote(XU[q], XU[p], y[p], k)
        pred["knn_haa"][q] = knn_vote(XH[q], XH[p], y[p], k)
        pred["lr_handz"][q] = LogisticRegression(C=1.0, max_iter=2000, class_weight="balanced").fit(XHz[p], y[p]).predict(XHz[q])
        pred["gbm_handz"][q] = lgb.LGBMClassifier(n_estimators=200, class_weight="balanced", verbose=-1,
                                                  n_jobs=4).fit(XHz[p], y[p]).predict(XHz[q])
    return {m: scores(y, pr) for m, pr in pred.items()}


# ------------------------------------------------------------------ P2: frozen transfer from clean reference labs
def ba_counts(yt, yp, subj, us):
    """per subject x class: (n, correct)"""
    cl = np.unique(yt); n = np.zeros((len(us), len(cl))); c = np.zeros_like(n)
    si = {u: i for i, u in enumerate(us)}; s = np.array([si[x] for x in subj])
    for j, k in enumerate(cl):
        m = yt == k
        n[:, j] = np.bincount(s[m], minlength=len(us)); c[:, j] = np.bincount(s[m], weights=(yp[m] == k), minlength=len(us))
    return n, c


def run_p2(Aq, refs, log=print):
    """Query = Getzmann labelled windows; pile = labelled windows of the reference labs ONLY. Per base: z per unit within
    each lab, global standardisation fitted on the union, cosine kNN-10 majority vote. Balanced accuracy."""
    mq = Aq["y"] >= 0; yq, sq = Aq["y"][mq], Aq["subj"][mq]
    Zs = {}
    def zblock(base):
        parts = [L.unit_z(Aq[base], Aq["unit"])[mq]]
        for Ar in refs.values():
            mr = Ar["y"] >= 0; parts.append(L.unit_z(Ar[base], Ar["unit"])[mr])
        n = len(parts[0]); Z = L.global_std(np.vstack(parts)); return Z[:n], Z[n:]
    yp = np.concatenate([Ar["y"][Ar["y"] >= 0] for Ar in refs.values()])
    labp = np.concatenate([np.full(int((Ar["y"] >= 0).sum()), nm) for nm, Ar in refs.items()])
    for base in ("ubm_base_ch", "ubm_base_perm_ch", "hand", "art", "amp"):
        Zs[base] = zblock(base)
    Zs["haa"] = (np.concatenate([Zs[b][0] for b in ("hand", "art", "amp")], 1),
                 np.concatenate([Zs[b][1] for b in ("hand", "art", "amp")], 1))
    preds, out = {}, dict(n_query=int(len(yq)), n_pile=int(len(yp)),
                          pile_counts={nm: {int(c): int(((labp == nm) & (yp == c)).sum()) for c in np.unique(yp)} for nm in refs})
    for base in ("ubm_base_ch", "ubm_base_perm_ch", "hand", "art", "amp", "haa"):
        Zq, Zp = Zs[base]
        preds[base] = knn_vote(Zq, Zp, yp)
        out[base] = scores(yq, preds[base])
        for nm in refs:  # each reference lab alone (descriptive)
            out[base][f"only_{nm}"] = scores(yq, knn_vote(Zq, Zp[labp == nm], yp[labp == nm]))
        log(f"  P2 {base} bacc={out[base]['bacc']:.4f}")
    from sklearn.linear_model import LogisticRegression
    lr = LogisticRegression(C=1.0, max_iter=3000, class_weight="balanced").fit(Zs["hand"][1], yp)
    out["lr_handz_supervised"] = scores(yq, lr.predict(Zs["hand"][0]))
    us = np.unique(sq)
    nU, cU = ba_counts(yq, preds["ubm_base_ch"], sq, us); nH, cH = ba_counts(yq, preds["haa"], sq, us)
    _, cP = ba_counts(yq, preds["ubm_base_perm_ch"], sq, us)
    ba = lambda n, c: float(np.mean(c.sum(0) / n.sum(0)))
    d = ba(nU, cU) - ba(nH, cH)
    rng = np.random.default_rng(70); bd, bp = np.zeros(N_BOOT), np.zeros(N_BOOT)
    for b in range(N_BOOT):
        i = rng.integers(0, len(us), len(us))
        bd[b] = ba(nU[i], cU[i]) - ba(nH[i], cH[i]); bp[b] = ba(nU[i], cU[i]) - ba(nU[i], cP[i])
    # label-permutation null: within-subject permutation of Getzmann labels, predictions fixed
    idx = [np.nonzero(sq == u)[0] for u in us]; pn = np.zeros(N_PERM); rp = np.random.default_rng(71)
    for r in range(N_PERM):
        yy = yq.copy()
        for ii in idx:
            yy[ii] = yq[rp.permutation(ii)]
        pn[r] = scores(yy, preds["ubm_base_ch"])["bacc"] - scores(yy, preds["haa"])["bacc"]
    out["P2"] = dict(delta=d, a=ba(nU, cU), b=ba(nH, cH), ci=[float(np.percentile(bd, 2.5)), float(np.percentile(bd, 97.5))],
                     p_boot=float((bd <= 0).mean()), p_perm=float((1 + (pn >= d).sum()) / (1 + N_PERM)),
                     null_mean=float(pn.mean()))
    out["P2"]["p"] = max(out["P2"]["p_boot"], out["P2"]["p_perm"])
    out["P2_ubm_vs_perm"] = dict(delta=ba(nU, cU) - ba(nU, cP), ci=[float(np.percentile(bp, 2.5)), float(np.percentile(bp, 97.5))])
    log(f"P2 delta={d:.4f} ci={out['P2']['ci']}")
    return out


# ------------------------------------------------------------------ verdict (pre-registered)
def verdict(p1, p2):
    adj = holm([p1["P1"]["p"], p2["P2"]["p"]])
    P1ok = bool(p1["P1"]["delta"] >= BAR and adj[0] < 0.05 and p1["P1"]["ci"][0] > 0 and p1["P1_ubm_vs_perm"]["ci"][0] > 0)
    P2ok = bool(p2["P2"]["delta"] >= BAR and adj[1] < 0.05 and p2["P2"]["ci"][0] > 0)
    kill = bool(p1["kills"]["any_kill"])
    v = dict(holm_adj=dict(P1=float(adj[0]), P2=float(adj[1])), P1_pass=P1ok, P2_pass=P2ok, any_kill=kill)
    # D-2 key secondary (orchestrator request after S3; logged before any metric; does not change the verdict rule):
    # UBM* vs HAA with symmetric AMP residualisation of both arms (S3 amp_resid), and with ART+AMP jointly (S3
    # art_amp_resid). Pass = delta >= 0.03, CI lower > 0, Holm p < 0.05 with Holm across {P1, P2, KS-AMP, KS-ARTAMP}.
    ka, kb = p1["kills"]["amp_resid"], p1["kills"]["art_amp_resid"]
    adj4 = holm([p1["P1"]["p"], p2["P2"]["p"], ka["p"], kb["p"]])
    v["key_secondary"] = dict(holm4=dict(P1=float(adj4[0]), P2=float(adj4[1]), amp_resid=float(adj4[2]), art_amp_resid=float(adj4[3])),
                              amp_resid_pass=bool(ka["delta"] >= BAR and ka["ci"][0] > 0 and adj4[2] < 0.05),
                              art_amp_resid_pass=bool(kb["delta"] >= BAR and kb["ci"][0] > 0 and adj4[3] < 0.05))
    v["key_secondary"]["P1_and_amp_resid_both_pass"] = bool(P1ok and v["key_secondary"]["amp_resid_pass"] and adj4[0] < 0.05)
    small = (p1["P1"]["delta"] > 0 and adj[0] < 0.05) or (p2["P2"]["delta"] > 0 and adj[1] < 0.05)
    if P1ok and P2ok and not kill:
        v["verdict"] = "STRONG"
    elif P1ok and kill:
        v["verdict"] = "KILLED"
    elif (P1ok and not kill) or P2ok or small:
        v["verdict"] = "WEAK"
    else:
        v["verdict"] = "NULL"
    return v


def strip(o):
    if isinstance(o, dict):
        return {str(k): strip(v) for k, v in o.items() if k not in ("nb",)}
    if isinstance(o, (list, tuple)):
        return [strip(v) for v in o]
    if isinstance(o, np.floating):
        return float(o)
    if isinstance(o, np.integer):
        return int(o)
    if isinstance(o, np.bool_):
        return bool(o)
    return o


def main_run():
    os.makedirs(RES, exist_ok=True); t0 = time.time()
    log = lambda s: print(f"[{time.time() - t0:6.0f}s] {s}", flush=True)
    Aq = load_lab("getz"); log(f"getz units={Aq['n_units']} windows={len(Aq['y'])}")
    refs = {nm: load_lab(nm) for nm in ("ds004148", "eyes")}
    p2 = run_p2(Aq, refs, log)
    json.dump(strip(dict(P2=p2)), open(f"{RES}/results_partial.json", "w"), indent=1, default=float)
    p1 = run_p1(Aq, log)
    v = verdict(p1, p2)
    json.dump(strip(dict(verdict=v, P1=p1, P2=p2)), open(f"{RES}/results.json", "w"), indent=1, default=float)
    return v


# ------------------------------------------------------------------ self-test (synthetic, planted structure)
def _syn(n_subj, per, rng, lab_shift=0.0):
    y = np.tile(np.arange(2), n_subj * per // 2); subj = np.repeat(np.array([f"s{i:03d}" for i in range(n_subj)]), per)
    sig = np.eye(2)[y] @ np.array([[1.0] * 8 + [0.0] * 8, [0.0] * 8 + [1.0] * 8]) * 1.2
    offs = np.repeat(rng.standard_normal((n_subj, 16)) * 3, per, 0) + lab_shift
    good = sig + offs + rng.standard_normal((len(y), 16)); noise = offs + rng.standard_normal((len(y), 16))
    weak = 0.25 * sig + offs + rng.standard_normal((len(y), 16))
    return dict(y=y, subj=subj, unit=subj, n_units=n_subj, hand=weak, amp=noise[:, :4], art=noise[:, 4:10],
                time=noise[:, :2], filep=noise[:, 10:13], ubm_base_ch=good, ubm_base_tm=good, ubm_base_perm_ch=noise)


def selftest():
    global SYN, N_PERM, N_BOOT
    rng = np.random.default_rng(0)
    N_PERM, N_BOOT = 50, 200
    SYN = _syn(40, 20, rng)
    r = run_p1(SYN, log=lambda s: None)
    print("P1: UBM", round(r["P1"]["a"], 3), "HAA", round(r["P1"]["b"], 3), "null mean", round(r["P1"]["null_mean"], 3),
          "kills", r["kills"]["any_kill"], "scaling", {k: round(v["delta"], 3) for k, v in r["scaling"].items()})
    assert r["P1"]["a"] > 0.85 and r["P1"]["delta"] > 0.1, "metric self-test failed"
    assert abs(r["P1"]["null_mean"]) < 0.03
    nb = L.knn_other_subject(SYN["ubm_base_ch"], SYN["subj"])
    assert (SYN["subj"][nb] != SYN["subj"][:, None]).all(), "same-subject neighbour leaked"
    refs = {"r1": _syn(10, 20, rng, 5.0), "r2": _syn(10, 20, rng, -5.0)}
    for v in refs.values():
        v["subj"] = np.char.add("r", v["subj"]); v["unit"] = v["subj"]
    p2 = run_p2(SYN, refs, log=lambda s: None)
    print("P2: UBM", round(p2["P2"]["a"], 3), "HAA", round(p2["P2"]["b"], 3), "delta", round(p2["P2"]["delta"], 3))
    assert p2["P2"]["a"] > 0.9 and p2["P2"]["delta"] > 0.1
    print("verdict", verdict(r, p2)["verdict"])
    print("SELFTEST OK")


if __name__ == "__main__":
    if sys.argv[1] == "selftest":
        selftest()
    else:
        print(json.dumps(main_run(), indent=1, default=float))
