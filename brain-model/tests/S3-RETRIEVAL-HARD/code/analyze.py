"""S3 retrieval vs the hardest handcrafted baseline: analysis exactly as pre-registered in docs/preregistration.md.
usage: python analyze.py selftest | python analyze.py run
Built on S2 analyze.py (metrics, bootstrap, permutation null, Holm, CSLS, mutual-NN, kills) and S2 posthoc.py
(the concatenated HAND+ART+AMP arm). No model is fitted on labels for any number here.
"""
import glob, json, os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import s3lib as L

RES = os.environ.get("S3_RES", "DATA_DIR/ubm-research/s3_hardbase/results")
N_BOOT, N_PERM, PCA_K, CSLS_K, K = 2000, 1000, 32, 10, 5
BAR = {"ALL": 0.03, "NW": 0.02}
LOCO_BAR = {"ALL": 0.01, "NW": 0.0}
LABS = ["hmc", "zan", "eesm", "france", "cuba"]
SLEEP = ["hmc", "zan", "eesm"]
UBM, PERM = "ubm_base_ch|z", "ubm_base_perm_ch|z"
HARD_C = ["hard|zcat", "hard|zw32", "hard|zw64"]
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
    # ART columns: keep the names common to every unit (EOG count can differ between nights)
    if all("art_names" in p for p in parts):
        common = [n for n in parts[0]["art_names"] if all(n in set(p["art_names"]) for p in parts)]
        for p in parts:
            ix = [list(p["art_names"]).index(n) for n in common]
            p["art"] = p["art"][:, ix]
    keys = [k for k in parts[0] if not k.startswith("meta_") and k != "art_names" and all(k in p for p in parts)]
    A = {k: np.concatenate([p[k] for p in parts]) for k in keys}
    A["n_units"] = len(parts)
    return A


def _hard_z(A):
    if "_hardz" not in A:
        A["_hardz"] = np.c_[L.unit_z(np.asarray(A["hand"], np.float64), A["unit"]),
                            L.unit_z(np.asarray(A["art"], np.float64), A["unit"]),
                            L.unit_z(np.asarray(A["amp"], np.float64), A["unit"])]
    return A["_hardz"]


def transform(A, base, t, mask):
    if base == "hard":   # HAND+ART+AMP, each z-scored per recording over ALL its windows, concatenated
        Z = _hard_z(A)[mask]
        if t == "zcat":
            Xt = L.global_std(Z)                       # = S2 posthoc.py definition
        else:
            Xt = L.pca_whiten(Z, int(t[2:]))           # whitened (PCA to 32 or 64 components)
        return np.nan_to_num(Xt)
    X = np.asarray(A[base], np.float64)
    if t == "raw":
        Xt = L.global_std(X[mask])
    elif t == "z":
        Xt = L.global_std(L.unit_z(X, A["unit"])[mask])
    elif t == "zw":
        Xt = L.pca_whiten(L.unit_z(X, A["unit"])[mask], PCA_K)
    return np.nan_to_num(Xt)


def has_base(A, b):
    return all(k in A for k in ("hand", "art", "amp")) if b == "hard" else b in A


def residualise(X, Z):
    Z1 = np.c_[Z, np.ones(len(Z))]
    beta, *_ = np.linalg.lstsq(Z1, X, rcond=None)
    return X - Z1 @ beta


# ------------------------------------------------------------------ metrics (S2, unchanged)
def evaluate(X, y, subj, ap=False, csls=False):
    nb = L.knn_other_subject(X, subj, 20, csls_k=CSLS_K if csls else 0)
    out = dict(nb=nb, p1=L.per_query_prec(nb, y, 1), p5=L.per_query_prec(nb, y, 5), p20=L.per_query_prec(nb, y, 20),
               hub=L.hubness_skew(nb, 5))
    if ap:
        out["ap"] = L.ranks_ap(X, y, subj)
    return out


def paired_boot(va, vb, y, subj, n=None, seed=0):
    n = n or N_BOOT
    rng = np.random.default_rng(seed); us = np.unique(subj)
    idx = {u: np.nonzero(subj == u)[0] for u in us}; cl = np.unique(y)
    d = np.zeros(n)
    for b in range(n):
        p = np.concatenate([idx[u] for u in rng.choice(us, len(us))])
        yy = y[p]; pr = [c for c in cl if (yy == c).any()]
        d[b] = np.mean([va[p][yy == c].mean() for c in pr]) - np.mean([vb[p][yy == c].mean() for c in pr])
    return d


def perm_null(nb_a, nb_b, y, subj, n=None, seed=1):
    """Within-subject label permutation (keeps each subject's class composition); neighbour lists fixed."""
    n = n or N_PERM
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


# ------------------------------------------------------------------ one analysis set
def analyse_set(A, mask, tag, seed0):
    """tag ALL = every labelled window; NW = sleep without Wake (N1/N2/N3/REM in queries AND pile)."""
    y = A["y"][mask]; subj = A["subj"][mask]
    arms = HARD_C + HAND_C + ART_C + TIME_C + AMP_C + [UBM, PERM] + REPORT
    R, X = {}, {}
    for a in arms:
        b, t = a.split("|")
        if not has_base(A, b):
            continue
        X[a] = transform(A, b, t, mask)
        R[a] = evaluate(X[a], y, subj, ap=a in set(HARD_C) | {UBM, PERM})
    S = summarise(R, y)
    res = dict(arms=S, n=int(len(y)), n_subjects=int(len(np.unique(subj))),
               class_counts={int(c): int((y == c).sum()) for c in np.unique(y)})
    hs, hn, ars, ts = best(S, HARD_C), best(S, HAND_C), best(S, ART_C), best(S, TIME_C)
    res.update(hard_star=hs, hand_star=hn, art_star=ars, time_star=ts)
    # co-primary contrast: UBM* vs HARD*
    res["primary"] = contrast(R[UBM], R[hs], y, subj, seed=seed0)
    res["primary"]["delta_map"] = S[UBM]["macro_map"] - S[hs]["macro_map"]
    res["ubm_vs_perm"] = contrast(R[UBM], R[PERM], y, subj, seed=seed0 + 10, do_perm=False)
    res["ubm_vs_hand_star"] = contrast(R[UBM], R[hn], y, subj, seed=seed0 + 11, do_perm=False)
    res["ubm_vs_art_star"] = contrast(R[UBM], R[ars], y, subj, seed=seed0 + 12, do_perm=False)
    rng = np.random.default_rng(5)
    res["chance"] = {a: float(np.mean([L.macro(L.per_query_prec(R[a]["nb"], yp, K), yp)
                                       for yp in (rng.permutation(y) for _ in range(200))])) for a in (UBM, hs)}
    XA = transform(A, "amp", "z", mask); XR = transform(A, "art", "z", mask)
    # reported: symmetric AMP residualisation
    res["amp_resid"] = contrast(evaluate(residualise(X[UBM], XA), y, subj), evaluate(residualise(X[hs], XA), y, subj),
                                y, subj, seed=seed0 + 13, do_perm=False)
    # ---------------- kill tests
    k = {}
    k["art_star_p5"] = S[ars]["macro_p5"]; k["art_matches"] = bool(S[ars]["macro_p5"] >= S[UBM]["macro_p5"] - 0.01)
    k["art_resid"] = contrast(evaluate(residualise(X[UBM], XR), y, subj), evaluate(residualise(X[hs], XR), y, subj),
                              y, subj, seed=seed0 + 14, do_perm=False)
    k["art_resid_kill"] = bool(k["art_resid"]["ci"][0] <= 0)
    k["art_amp_resid"] = contrast(evaluate(residualise(X[UBM], np.c_[XR, XA]), y, subj),
                                  evaluate(residualise(X[hs], np.c_[XR, XA]), y, subj), y, subj, seed=seed0 + 15,
                                  do_perm=False)
    k["time_star_p5"] = S[ts]["macro_p5"]; k["time_matches"] = bool(S[ts]["macro_p5"] >= S[UBM]["macro_p5"] - 0.01)
    ca, cb = evaluate(X[UBM], y, subj, csls=True), evaluate(X[hs], y, subj, csls=True)
    k["csls_delta"] = L.macro(ca["p5"], y) - L.macro(cb["p5"], y)
    k["mutual_delta"], k["mutual_cov_ubm"], k["mutual_cov_hard"] = mutual_delta(R[UBM]["nb"], R[hs]["nb"], y)
    k["hub_kill"] = bool(k["csls_delta"] <= 0 or k["mutual_delta"] <= 0)
    cl = np.unique(y); va, vb = R[UBM]["p5"], R[hs]["p5"]
    k["per_class_delta"] = {int(c): float(va[y == c].mean() - vb[y == c].mean()) for c in cl}
    k["loco_delta"] = {int(c): float(np.mean([va[y == j].mean() - vb[y == j].mean() for j in cl if j != c])) for c in cl}
    k["stage_kill"] = bool(min(k["loco_delta"].values()) <= LOCO_BAR[tag])
    nmin = min(int((subj == u).sum()) for u in np.unique(subj)); ds = []
    for sd in range(5):
        r = np.random.default_rng(11 + sd); keep = np.zeros(len(y), bool)
        for u in np.unique(subj):
            ii = np.nonzero(subj == u)[0]; keep[r.choice(ii, nmin, replace=False)] = True
        ea_, eb_ = evaluate(X[UBM][keep], y[keep], subj[keep]), evaluate(X[hs][keep], y[keep], subj[keep])
        ds.append(L.macro(ea_["p5"], y[keep]) - L.macro(eb_["p5"], y[keep]))
    k["len_nmin"] = nmin; k["len_subsampled_delta"] = float(np.mean(ds)); k["len_kill"] = bool(np.mean(ds) < BAR[tag])
    from scipy.stats import spearmanr
    us = np.unique(subj)
    psd = [L.macro(va[subj == u], y[subj == u]) - L.macro(vb[subj == u], y[subj == u]) for u in us]
    nwin = [int((A["unit"] == u).sum()) for u in us]
    k["per_subject_delta"] = dict(zip([str(u) for u in us], map(float, psd)))
    k["subjects_delta_pos"] = f"{sum(d > 0 for d in psd)}/{len(psd)}"
    k["spearman_delta_vs_nwin"] = float(spearmanr(psd, nwin)[0])
    loso = [L.macro(va[subj != u], y[subj != u]) - L.macro(vb[subj != u], y[subj != u]) for u in us]
    k["loso_min_delta"] = float(min(loso)); k["loso_kill"] = bool(min(loso) <= 0)
    k["any_kill"] = bool(k["art_matches"] or k["art_resid_kill"] or k["time_matches"] or k["hub_kill"]
                         or k["stage_kill"] or k["len_kill"] or k["loso_kill"])
    res["kills"] = k
    return res


def run_lab(lab, A):
    res = dict(n_units=int(A["n_units"]))
    res["ALL"] = analyse_set(A, A["y"] >= 0, "ALL", 100)
    if lab in SLEEP:
        res["NW"] = analyse_set(A, np.isin(A["y"], [1, 2, 3, 4]), "NW", 200)
    return res


# ------------------------------------------------------------------ verdict
def verdict(res):
    labs = [l for l in LABS if l in res]
    names = [f"{l}:NW" for l in SLEEP if l in res] + [f"{l}:ALL" for l in labs]
    ps = [res[n.split(":")[0]][n.split(":")[1]]["primary"]["p"] for n in names]
    adj = dict(zip(names, holm(ps)))
    v = dict(holm=adj, labs={})
    cnt = {"NW": [0, 0], "ALL": [0, 0]}; sig_small = 0
    for n in names:
        l, tag = n.split(":"); r = res[l][tag]
        ok = (r["primary"]["delta"] >= BAR[tag] and adj[n] < 0.05 and r["ubm_vs_perm"]["ci"][0] > 0)
        after = bool(ok and not r["kills"]["any_kill"])
        v["labs"][n] = dict(delta=r["primary"]["delta"], holm_p=adj[n], pass_before_kills=bool(ok), pass_after_kills=after,
                            kills=[x for x in ("art_matches", "art_resid_kill", "time_matches", "hub_kill", "stage_kill",
                                               "len_kill", "loso_kill") if r["kills"][x]])
        cnt[tag][0] += ok; cnt[tag][1] += after
        if (not ok) and r["primary"]["delta"] > 0 and adj[n] < 0.05:
            sig_small += 1
    v["counts"] = {t: dict(before=int(c[0]), after=int(c[1])) for t, c in cnt.items()}
    nsleep = sum(l in res for l in SLEEP); nrest = sum(l in res for l in labs if l not in SLEEP)
    pb = cnt["NW"][0] >= 2 and cnt["ALL"][0] >= 3
    pa = cnt["NW"][1] >= 2 and cnt["ALL"][1] >= 3
    one = cnt["NW"][1] >= 2 or cnt["ALL"][1] >= 3
    if nsleep < 3 or nrest < 1:
        v["verdict"] = "BLOCKED"
    elif pb and pa:
        v["verdict"] = "STRONG"
    elif pb:
        v["verdict"] = "KILLED"
    elif one or sig_small >= 2:
        v["verdict"] = "WEAK"
    else:
        v["verdict"] = "NULL"
    v["sig_but_below_bar"] = int(sig_small)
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


def main_run():
    os.makedirs(RES, exist_ok=True)
    pp = f"{RES}/results_partial.json"
    res = json.load(open(pp)) if os.path.exists(pp) else {}
    for lab in LABS:
        if lab in res or not glob.glob(f"{L.WORK}/{lab}/*.npz"):
            continue
        t0 = time.time()
        res[lab] = strip(run_lab(lab, load_lab(lab)))
        json.dump(res, open(pp, "w"), indent=1, default=float)
        print(lab, res[lab]["ALL"]["n"], f"{time.time() - t0:.0f}s", flush=True)
    v = verdict(res)
    json.dump(strip(dict(verdict=v, labs=res)), open(f"{RES}/results.json", "w"), indent=1, default=float)
    return v


# ------------------------------------------------------------------ self-test (synthetic, planted structure)
def selftest():
    global SYN, N_PERM, N_BOOT
    rng = np.random.default_rng(0)
    n_subj, per = 12, 60
    y = np.tile(np.arange(5), n_subj * per // 5); subj = np.repeat(np.array([f"s{i:02d}" for i in range(n_subj)]), per)
    y[::7] = -1
    sig = np.eye(5)[np.maximum(y, 0)] @ rng.standard_normal((5, 16)) * 1.5
    offs = np.repeat(rng.standard_normal((n_subj, 16)) * 3, per, 0)
    good = sig + offs + rng.standard_normal((len(y), 16)); noise = offs + rng.standard_normal((len(y), 16))
    SYN = dict(y=y, subj=subj, unit=subj, n_units=n_subj, hand=noise, amp=noise[:, :4], art=noise[:, 4:10],
               time=noise[:, :2], emg=noise[:, :2], ubm_base_ch=good, ubm_base_tm=good, ubm_base_perm_ch=noise)
    N_PERM, N_BOOT = 50, 200
    r = run_lab("hmc", SYN)
    a = r["ALL"]
    print("UBM", round(a["primary"]["a"], 3), "HARD", round(a["primary"]["b"], 3), a["hard_star"],
          "NW delta", round(r["NW"]["primary"]["delta"], 3), "null mean", round(a["primary"]["null_mean"], 3))
    assert a["primary"]["a"] > 0.8 and abs(a["primary"]["b"] - 0.2) < 0.06, "metric self-test failed"
    assert abs(a["primary"]["null_mean"]) < 0.03
    nb = L.knn_other_subject(SYN["ubm_base_ch"], subj)
    assert (subj[nb] != subj[:, None]).all(), "same-subject neighbour leaked"
    # reverse planting: HARD carries the signal -> delta must be strongly negative
    SYN2 = dict(SYN); SYN2["hand"] = good; SYN2["ubm_base_ch"] = noise; SYN2.pop("_hardz", None)
    r2 = analyse_set(SYN2, SYN2["y"] >= 0, "ALL", 100)
    print("reverse delta", round(r2["primary"]["delta"], 3))
    assert r2["primary"]["delta"] < -0.3
    fake = {l: strip(run_lab(l, SYN)) if l in SLEEP else {"ALL": strip(a)} for l in LABS}
    for l in fake:   # with 50 permutations the p floor is 1/51; mimic the 1,000-rep floor for the rule check
        for t in fake[l]:
            if isinstance(fake[l][t], dict) and "primary" in fake[l][t]:
                fake[l][t]["primary"]["p"] = 0.001
    v = verdict(fake); print("verdict on planted data:", v["verdict"], v["counts"])
    assert v["verdict"] in ("STRONG", "KILLED")
    print("SELFTEST OK")


if __name__ == "__main__":
    if sys.argv[1] == "selftest":
        selftest()
    else:
        print(json.dumps(main_run(), indent=1, default=float))
