"""S2 label-free retrieval confirmation: analysis exactly as pre-registered in docs/preregistration.md.
usage: python analyze.py selftest | python analyze.py run
No model is fitted on labels for any retrieval number. Labels only score neighbours (and train the secondary
few-shot classifiers, which are clearly separated).
"""
import glob, json, os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import s2lib as L

RES = os.environ.get("S2_RES", "DATA_DIR/ubm-research/s2_retrieval/results")
N_BOOT, N_PERM, PCA_K, CSLS_K, K = 2000, 1000, 32, 10, 5
BAR = 0.03
LABS = ["boas", "surrey", "eyes"]
SLEEP = ["boas", "surrey"]
UBM, PERM = "ubm_base_ch|z", "ubm_base_perm_ch|z"
HAND_C = ["hand|raw", "hand|z", "hand|zw"]
ART_C = ["art|raw", "art|z", "art|zw"]
TIME_C = ["time|raw", "time|z"]
AMP_C = ["amp|raw", "amp|z"]
REPORT = ["ubm_base_ch|raw", "ubm_base_tm|z", "ubm_base_perm_ch|raw", "emg|z"]


# ------------------------------------------------------------------ data
def load_lab(lab):
    if lab == "SYN":
        return SYN
    files = sorted(glob.glob(f"{L.WORK}/{lab}/*.npz"))
    parts = [dict(np.load(f, allow_pickle=False)) for f in files]
    keys = [k for k in parts[0] if not k.startswith("meta_") and k != "art_names" and
            all(k in p for p in parts)]
    A = {k: np.concatenate([p[k] for p in parts]) for k in keys}
    A["n_units"] = len(parts)
    return A


def transform(A, base, t, mask):
    X = np.asarray(A[base], np.float64)
    if t == "raw":
        Xt = L.global_std(X[mask])
    elif t == "z":
        Xt = L.global_std(L.unit_z(X, A["unit"])[mask])   # z over ALL windows of the unit (label-free), then mask
    elif t == "zw":
        Xt = L.pca_whiten(L.unit_z(X, A["unit"])[mask], PCA_K)
    return np.nan_to_num(Xt)


def residualise(X, Z):
    Z1 = np.c_[Z, np.ones(len(Z))]
    beta, *_ = np.linalg.lstsq(Z1, X, rcond=None)
    return X - Z1 @ beta


# ------------------------------------------------------------------ metrics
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


# ------------------------------------------------------------------ one analysis set (P1 = all labelled, P2 = no Wake)
def arm_set(A, mask, arms, ap_arms=()):
    y = A["y"][mask]; subj = A["subj"][mask]
    R, X = {}, {}
    for a in arms:
        b, t = a.split("|")
        if b not in A:
            continue
        X[a] = transform(A, b, t, mask)
        R[a] = evaluate(X[a], y, subj, ap=a in ap_arms)
    return y, subj, R, X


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


def run_lab(lab, A):
    res = dict(n_units=int(A["n_units"]))
    allarms = HAND_C + ART_C + TIME_C + AMP_C + [UBM, PERM] + REPORT
    lab_mask = A["y"] >= 0
    y, subj, R, X = arm_set(A, lab_mask, allarms, ap_arms=set(HAND_C) | {UBM, PERM} | set(ART_C))
    S = summarise(R, y); res["P1_arms"] = S
    res["n"] = int(len(y)); res["class_counts"] = {int(c): int((y == c).sum()) for c in np.unique(y)}
    hs, ars, ts = best(S, HAND_C), best(S, ART_C), best(S, TIME_C)
    res.update(hand_star=hs, art_star=ars, time_star=ts)
    # P1
    res["P1"] = contrast(R[UBM], R[hs], y, subj, seed=10)
    res["P1"]["delta_map"] = S[UBM]["macro_map"] - S[hs]["macro_map"]
    res["ubm_vs_perm"] = contrast(R[UBM], R[PERM], y, subj, seed=20, do_perm=False)
    # chance (global label shuffle, 200 reps) for UBM* and HAND*
    rng = np.random.default_rng(5)
    res["chance"] = {a: float(np.mean([L.macro(L.per_query_prec(R[a]["nb"], yp, K), yp)
                                       for yp in (rng.permutation(y) for _ in range(200))])) for a in (UBM, hs)}
    # P3 symmetric amplitude/line-noise control: residualise BOTH arms on AMP (per-unit z), compare
    XA = transform(A, "amp", "z", lab_mask)
    eu, eh = evaluate(residualise(X[UBM], XA), y, subj), evaluate(residualise(X[hs], XA), y, subj)
    res["P3"] = contrast(eu, eh, y, subj, seed=30)
    # ---------------- kill tests
    k = {}
    # K-ART: (a) artifact arm matches UBM; (b) both arms residualised on ART (per-unit z)
    k["art_star_p5"] = S[ars]["macro_p5"]; k["art_matches"] = bool(S[ars]["macro_p5"] >= S[UBM]["macro_p5"] - 0.01)
    XR = transform(A, "art", "z", lab_mask)
    eua, eha = evaluate(residualise(X[UBM], XR), y, subj), evaluate(residualise(X[hs], XR), y, subj)
    k["art_resid"] = contrast(eua, eha, y, subj, seed=40, do_perm=False)
    k["art_resid_kill"] = bool(k["art_resid"]["ci"][0] <= 0)
    # residualise on ART + AMP jointly (reported)
    eub, ehb = evaluate(residualise(X[UBM], np.c_[XR, XA]), y, subj), evaluate(residualise(X[hs], np.c_[XR, XA]), y, subj)
    k["art_amp_resid"] = contrast(eub, ehb, y, subj, seed=41, do_perm=False)
    # K-TIME
    k["time_star_p5"] = S[ts]["macro_p5"]; k["time_matches"] = bool(S[ts]["macro_p5"] >= S[UBM]["macro_p5"] - 0.01)
    # K-HUB: CSLS and mutual-NN
    ca, cb = evaluate(X[UBM], y, subj, csls=True), evaluate(X[hs], y, subj, csls=True)
    k["csls_delta"] = L.macro(ca["p5"], y) - L.macro(cb["p5"], y)
    k["mutual_delta"], k["mutual_cov_ubm"], k["mutual_cov_hand"] = mutual_delta(R[UBM]["nb"], R[hs]["nb"], y)
    k["hub_kill"] = bool(k["csls_delta"] <= 0 or k["mutual_delta"] <= 0)
    # K-STAGE: leave-one-class-out and per-class
    cl = np.unique(y); va, vb = R[UBM]["p5"], R[hs]["p5"]
    k["per_class_delta"] = {int(c): float(va[y == c].mean() - vb[y == c].mean()) for c in cl}
    k["loco_delta"] = {int(c): float(np.mean([va[y == j].mean() - vb[y == j].mean() for j in cl if j != c])) for c in cl}
    k["stage_kill"] = bool(min(k["loco_delta"].values()) <= 0.01)
    # K-LEN: equal number of labelled windows per unit (5 seeded subsamples), retrieval re-run
    nmin = min(int((subj == u).sum()) for u in np.unique(subj)); ds = []
    for sd in range(5):
        r = np.random.default_rng(11 + sd); keep = np.zeros(len(y), bool)
        for u in np.unique(subj):
            ii = np.nonzero(subj == u)[0]; keep[r.choice(ii, nmin, replace=False)] = True
        ea_, eb_ = evaluate(X[UBM][keep], y[keep], subj[keep]), evaluate(X[hs][keep], y[keep], subj[keep])
        ds.append(L.macro(ea_["p5"], y[keep]) - L.macro(eb_["p5"], y[keep]))
    k["len_nmin"] = nmin; k["len_subsampled_delta"] = float(np.mean(ds)); k["len_kill"] = bool(np.mean(ds) < BAR)
    from scipy.stats import spearmanr
    us = np.unique(subj)
    psd = [L.macro(va[subj == u], y[subj == u]) - L.macro(vb[subj == u], y[subj == u]) for u in us]
    nwin = [int((A["unit"] == u).sum()) for u in us]
    k["per_subject_delta"] = dict(zip([str(u) for u in us], map(float, psd)))
    k["spearman_delta_vs_nwin"] = float(spearmanr(psd, nwin)[0])
    loso = [L.macro(va[subj != u], y[subj != u]) - L.macro(vb[subj != u], y[subj != u]) for u in us]
    k["leave_one_subject_out_min_delta"] = float(min(loso))
    k["any_kill"] = bool(k["art_matches"] or k["art_resid_kill"] or k["time_matches"] or k["hub_kill"]
                         or k["stage_kill"] or k["len_kill"])
    res["kills"] = k
    # ---------------- P2 (sleep only): no Wake in queries or pile (z stats still from ALL windows of the night)
    if lab in SLEEP:
        m2 = np.isin(A["y"], [1, 2, 3, 4])
        y2, s2, R2, X2 = arm_set(A, m2, HAND_C + ART_C + [UBM, PERM])
        S2 = summarise(R2, y2); hs2 = best(S2, HAND_C)
        res["P2_arms"] = S2; res["P2_hand_star"] = hs2
        res["P2"] = contrast(R2[UBM], R2[hs2], y2, s2, seed=50)
        res["P2_ubm_vs_perm"] = contrast(R2[UBM], R2[PERM], y2, s2, seed=60, do_perm=False)
        XR2 = transform(A, "art", "z", m2)
        e1, e2 = evaluate(residualise(X2[UBM], XR2), y2, s2), evaluate(residualise(X2[hs2], XR2), y2, s2)
        res["P2_art_resid"] = contrast(e1, e2, y2, s2, seed=70, do_perm=False)
        res["P2_art_star_p5"] = S2[best(S2, ART_C)]["macro_p5"]
    # ---------------- secondary: cluster purity and few-shot label transfer (within lab, leave-one-subject-out)
    res["cluster"] = cluster_purity({a: X[a] for a in (UBM, hs, PERM, ars, "amp|z") if a in X}, y)
    res["label_transfer"] = label_transfer(X[UBM], X[hs], transform(A, "hand", "z", lab_mask), y, subj)
    return res


def cluster_purity(Xs, y):
    from sklearn.cluster import KMeans
    from sklearn.metrics import adjusted_rand_score
    out = {}
    for a, X in Xs.items():
        lab = KMeans(len(np.unique(y)), n_init=10, random_state=0).fit_predict(X)
        pur = sum(np.bincount(y[lab == c]).max() for c in np.unique(lab)) / len(y)
        out[a] = dict(purity=float(pur), ari=float(adjusted_rand_score(y, lab)))
    return out


def knn_vote(Xq, Xp, yp, k=10):
    Sm = L.l2n(Xq.astype(np.float32)) @ L.l2n(Xp.astype(np.float32)).T
    nb = np.argsort(-Sm, 1)[:, :k]; cl = np.unique(yp)
    votes = np.stack([(yp[nb] == c).sum(1) for c in cl], 1)
    return cl[votes.argmax(1)]


def scores(yt, yp):
    from sklearn.metrics import balanced_accuracy_score, cohen_kappa_score
    return dict(bacc=float(balanced_accuracy_score(yt, yp)), kappa=float(cohen_kappa_score(yt, yp)))


def label_transfer(XU, XH, XHz, y, subj, k=10):
    """New subject's windows labelled by majority vote of k=10 nearest labelled windows of OTHER subjects
    (UBM* space, HAND* space) vs a supervised classifier on HANDz trained on the same pile (logistic regression,
    C=1, balanced; and LightGBM 200 trees). Scores pooled over subjects, plus per-subject mean kappa."""
    from sklearn.linear_model import LogisticRegression
    import lightgbm as lgb
    pred = {m: np.zeros(len(y), int) for m in ("knn_ubm", "knn_hand", "lr_handz", "gbm_handz")}
    for u in np.unique(subj):
        q, p = subj == u, subj != u
        pred["knn_ubm"][q] = knn_vote(XU[q], XU[p], y[p], k)
        pred["knn_hand"][q] = knn_vote(XH[q], XH[p], y[p], k)
        pred["lr_handz"][q] = LogisticRegression(C=1.0, max_iter=2000, class_weight="balanced").fit(XHz[p], y[p]).predict(XHz[q])
        pred["gbm_handz"][q] = lgb.LGBMClassifier(n_estimators=200, class_weight="balanced", verbose=-1,
                                                  n_jobs=4).fit(XHz[p], y[p]).predict(XHz[q])
    out = {}
    for m, pr in pred.items():
        s = scores(y, pr)
        s["kappa_per_subject_mean"] = float(np.mean([scores(y[subj == u], pr[subj == u])["kappa"]
                                                     for u in np.unique(subj) if len(np.unique(y[subj == u])) > 1]))
        out[m] = s
    return out


def cross_lab(As):
    """Query from one lab, pile from the other; z per unit; global standardisation fitted on the union."""
    out = {}
    pairs = [("boas", "surrey"), ("surrey", "boas")]
    if "eyes_ds004148" in As:
        pairs += [("eyes", "eyes_ds004148"), ("eyes_ds004148", "eyes")]
    for qa, pa in pairs:
        if qa not in As or pa not in As:
            continue
        Aq, Ap = As[qa], As[pa]
        mq, mp = Aq["y"] >= 0, Ap["y"] >= 0
        yq, yp, sq = Aq["y"][mq], Ap["y"][mp], Aq["subj"][mq]
        r = {}
        for base in ("ubm_base_ch", "ubm_base_perm_ch", "hand", "art", "amp"):
            if Aq[base].shape[1] != Ap[base].shape[1]:
                continue
            Zq = L.unit_z(np.asarray(Aq[base], np.float64), Aq["unit"])[mq]
            Zp = L.unit_z(np.asarray(Ap[base], np.float64), Ap["unit"])[mp]
            Z = L.global_std(np.vstack([Zq, Zp])); n = len(Zq)
            S = L.l2n(Z[:n].astype(np.float32)) @ L.l2n(Z[n:].astype(np.float32)).T
            nb = np.argsort(-S, 1)[:, :20]
            v5 = (yp[nb[:, :5]] == yq[:, None]).mean(1)
            r[base] = dict(p5=L.macro(v5, yq), v5=v5,
                           lt=scores(yq, knn_vote(Z[:n], Z[n:], yp)))
        if "ubm_base_ch" in r and "hand" in r:
            bd = paired_boot(r["ubm_base_ch"]["v5"], r["hand"]["v5"], yq, sq, seed=80)
            r["delta_ubm_hand"] = dict(delta=r["ubm_base_ch"]["p5"] - r["hand"]["p5"],
                                       ci=[float(np.percentile(bd, 2.5)), float(np.percentile(bd, 97.5))])
            # supervised HANDz classifier trained on the pile lab, applied to the query lab
            from sklearn.linear_model import LogisticRegression
            Zq = L.global_std(L.unit_z(np.asarray(Aq["hand"], np.float64), Aq["unit"])[mq])
            Zp = L.global_std(L.unit_z(np.asarray(Ap["hand"], np.float64), Ap["unit"])[mp])
            lr = LogisticRegression(C=1.0, max_iter=2000, class_weight="balanced").fit(Zp, yp)
            r["lr_handz_lt"] = scores(yq, lr.predict(Zq))
        for b in list(r):
            if isinstance(r[b], dict):
                r[b].pop("v5", None)
        out[f"{qa}->{pa}"] = r
    return out


# ------------------------------------------------------------------ verdict
def verdict(res):
    labs = [l for l in LABS if l in res]
    ps, names = [], []
    for l in labs:
        ps += [res[l]["P1"]["p"], res[l]["P3"]["p"]]; names += [f"{l}:P1", f"{l}:P3"]
    for l in SLEEP:
        if l in res:
            ps.append(res[l]["P2"]["p"]); names.append(f"{l}:P2")
    adj = dict(zip(names, holm(ps)))
    v = dict(holm=adj, labs={})
    for l in labs:
        r = res[l]
        ok = (r["P1"]["delta"] >= BAR and adj[f"{l}:P1"] < 0.05 and r["P3"]["delta"] >= BAR and adj[f"{l}:P3"] < 0.05
              and r["ubm_vs_perm"]["ci"][0] > 0)
        v["labs"][l] = dict(pass_before_kills=bool(ok), pass_after_kills=bool(ok and not r["kills"]["any_kill"]))
    p2 = any(res[l]["P2"]["delta"] > 0 and adj[f"{l}:P2"] < 0.05 for l in SLEEP if l in res)
    v["P2_condition"] = bool(p2)
    nb = sum(v["labs"][l]["pass_before_kills"] for l in labs); na = sum(v["labs"][l]["pass_after_kills"] for l in labs)
    v["n_pass_before_kills"], v["n_pass_after_kills"] = int(nb), int(na)
    sig_small = sum(res[l]["P1"]["delta"] > 0 and adj[f"{l}:P1"] < 0.05 for l in labs)
    if nb >= 2 and p2 and na >= 2:
        v["verdict"] = "STRONG"
    elif nb >= 2 and p2 and na < 2:
        v["verdict"] = "KILLED"
    elif na >= 1 or (nb >= 2 and not p2) or sig_small >= 2:
        v["verdict"] = "WEAK"
    else:
        v["verdict"] = "NULL"
    return v


def strip(o):
    if isinstance(o, dict):
        return {k: strip(v) for k, v in o.items() if k not in ("nb",)}
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, np.bool_):
        return bool(o)
    return o


def resume():
    res = json.load(open(f"{RES}/results_partial.json"))
    As = {lab: load_lab(lab) for lab in LABS}
    v = verdict(res)
    cx = cross_lab(As)
    json.dump(strip(dict(verdict=v, labs=res, cross_lab=cx)), open(f"{RES}/results.json", "w"), indent=1, default=float)
    return v


def main_run():
    os.makedirs(RES, exist_ok=True)
    res, As = {}, {}
    for lab in LABS:
        t0 = time.time()
        A = load_lab(lab); As[lab] = A
        res[lab] = run_lab(lab, A)
        json.dump(strip(res), open(f"{RES}/results_partial.json", "w"), indent=1, default=float)
        print(lab, res[lab]["n"], f"{time.time() - t0:.0f}s", flush=True)
    v = verdict(res)
    if os.path.isdir(f"{L.WORK}/eyes_ds004148") and glob.glob(f"{L.WORK}/eyes_ds004148/*.npz"):
        As["eyes_ds004148"] = load_lab("eyes_ds004148")
    cx = cross_lab(As)
    json.dump(strip(dict(verdict=v, labs=res, cross_lab=cx)), open(f"{RES}/results.json", "w"), indent=1, default=float)
    return v


# ------------------------------------------------------------------ self-test (synthetic, planted structure)
def selftest():
    global SYN, LABS, SLEEP
    rng = np.random.default_rng(0)
    n_subj, per = 12, 60
    y = np.tile(np.arange(5), n_subj * per // 5); subj = np.repeat(np.array([f"s{i:02d}" for i in range(n_subj)]), per)
    y[::7] = -1  # unscored
    sig = np.eye(5)[np.maximum(y, 0)] @ rng.standard_normal((5, 16)) * 1.5
    offs = np.repeat(rng.standard_normal((n_subj, 16)) * 3, per, 0)
    good = sig + offs + rng.standard_normal((len(y), 16)); noise = offs + rng.standard_normal((len(y), 16))
    SYN = dict(y=y, subj=subj, unit=subj, n_units=n_subj, hand=noise, amp=noise[:, :4], art=noise[:, 4:10],
               time=noise[:, :2], emg=noise[:, :2], ubm_base_ch=good, ubm_base_tm=good, ubm_base_perm_ch=noise)
    global N_PERM, N_BOOT
    N_PERM, N_BOOT = 50, 200
    r = run_lab("boas", SYN)
    print("UBM", round(r["P1"]["a"], 3), "HAND", round(r["P1"]["b"], 3), "P2 delta", round(r["P2"]["delta"], 3),
          "P3 delta", round(r["P3"]["delta"], 3), "perm null mean", round(r["P1"]["null_mean"], 3))
    assert r["P1"]["a"] > 0.8 and abs(r["P1"]["b"] - 0.2) < 0.06, "metric self-test failed"
    assert abs(r["P1"]["null_mean"]) < 0.03
    nb = L.knn_other_subject(SYN["ubm_base_ch"], subj)
    assert (subj[nb] != subj[:, None]).all(), "same-subject neighbour leaked"
    print("label transfer", {m: round(s["bacc"], 2) for m, s in r["label_transfer"].items()})
    print("SELFTEST OK")


if __name__ == "__main__":
    if sys.argv[1] == "selftest":
        selftest()
    else:
        print(json.dumps(resume() if sys.argv[1] == "resume" else main_run(), indent=1, default=float))
