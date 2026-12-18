"""W6 label-free similarity search: analysis (pre-registered in docs/preregistration.md).
usage: python analyze.py selftest | python analyze.py run
No model is fitted on labels anywhere. Labels are used only to score retrieved neighbours.
"""
import glob, json, os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import w6lib as L

RES = "DATA_DIR/w6/results"
K = (1, 5, 20)
N_BOOT, N_PERM, PCA_K, CSLS_K = 2000, 200, 32, 10
ENCS = ["small", "base", "small_perm", "base_perm"]
POOLS = ["tm", "ch"]
TRANS = ["raw", "z", "zw"]
UBM_CANDIDATES = [f"ubm_{e}_{p}|{t}" for e in ("small", "base") for p in POOLS for t in TRANS]
HAND_CANDIDATES = [f"hand|{t}" for t in TRANS]
AMP_CANDIDATES = [f"amp|{t}" for t in TRANS]
DATASETS = ["D1_hmc", "D2_zan", "D3_eyes_eoec", "D4_mi_lr", "D5_eyes_cog"]
HELD_OUT = DATASETS[1:]


# ------------------------------------------------------------------ data
def load_units(ds):
    files = sorted(glob.glob(f"{L.WORK}/{ds}/*.npz"))
    parts = [dict(np.load(f, allow_pickle=False)) for f in files]
    return {k: np.concatenate([p[k] for p in parts]) for k in parts[0]}


def dataset(name):
    """Returns dict(feats={base: X}, y, subj, zunit, classes, mask) restricted to the dataset's query/pile set.
    z statistics are computed on ALL windows of the z-unit BEFORE masking (label-free)."""
    if name in ("D1_hmc", "D2_zan"):
        A = load_units("hmc" if name == "D1_hmc" else "zan"); zunit = A["unit"]
        mask = A["y"] >= 0; y = A["y"]
    elif name.startswith("D3") or name.startswith("D5"):
        A = load_units("eyes"); zunit = A["subj"]          # z over all 5 task files of the subject's session
        if name.startswith("D3"):
            lab = {"eyesclosed": 0, "eyesopen": 1}
        else:
            lab = {"eyesopen": 0, "mathematic": 1, "memory": 2, "music": 3}
        y = np.array([lab.get(t, -1) for t in A["task"]]); mask = y >= 0
    elif name == "D4_mi_lr":
        A = load_units("mi"); zunit = A["subj"]; y = A["y"]; mask = y >= 0
    elif name == "SYN":
        A = SYN; zunit = A["subj"]; y = A["y"]; mask = y >= 0
    bases = ["hand", "amp"] + [f"ubm_{e}_{p}" for e in ENCS for p in POOLS]
    return dict(raw={b: np.asarray(A[b], np.float64) for b in bases}, y=y, subj=A["subj"], zunit=zunit,
                mask=mask, unit=A["unit"])


def transform(D, base, t):
    X = D["raw"][base]
    if t == "raw":
        Xt = L.global_std(X[D["mask"]])
    elif t == "z":
        Xt = L.global_std(L.unit_z(X, D["zunit"])[D["mask"]])
    elif t == "zw":
        Xt = L.pca_whiten(L.unit_z(X, D["zunit"])[D["mask"]], PCA_K)
    return np.nan_to_num(Xt)


# ------------------------------------------------------------------ metrics
def evaluate(X, y, subj, do_ap=True, csls=False):
    nb = L.knn_other_subject(X, subj, max(K), csls_k=CSLS_K if csls else 0)
    out = {"nb": nb}
    for k in K:
        out[f"p{k}"] = L.per_query_prec(nb, y, k)
    if do_ap:
        out["ap"] = L.ranks_ap(X, y, subj)
    out["hub_skew5"] = L.hubness_skew(nb, 5)
    return out


def paired_boot(va, vb, y, subj, n=N_BOOT, seed=0):
    rng = np.random.default_rng(seed); us = np.unique(subj)
    idx = {u: np.nonzero(subj == u)[0] for u in us}; cl = np.unique(y)
    d = np.zeros(n)
    for b in range(n):
        p = np.concatenate([idx[u] for u in rng.choice(us, len(us))])
        yy = y[p]; present = [c for c in cl if (yy == c).any()]
        d[b] = np.mean([va[p][yy == c].mean() for c in present]) - np.mean([vb[p][yy == c].mean() for c in present])
    return d


def perm_null(nb_a, nb_b, y, subj, k=5, n=N_PERM, seed=1):
    """Within-subject label permutation (keeps each subject's class composition); neighbour lists fixed."""
    rng = np.random.default_rng(seed); out = np.zeros(n); us = np.unique(subj)
    idx = [np.nonzero(subj == u)[0] for u in us]
    for r in range(n):
        yp = y.copy()
        for ii in idx:
            yp[ii] = y[rng.permutation(ii)]
        out[r] = L.macro(L.per_query_prec(nb_a, yp, k), yp) - L.macro(L.per_query_prec(nb_b, yp, k), yp)
    return out


def holm(ps):
    ps = np.asarray(ps, float); o = np.argsort(ps); m = len(ps); adj = np.zeros(m); run = 0
    for r, i in enumerate(o):
        run = max(run, (m - r) * ps[i]); adj[i] = min(1.0, run)
    return adj


# ------------------------------------------------------------------ main pipeline
def run_dataset(name, arms=None, do_ap=True, keep=None):
    D = dataset(name); y = D["y"][D["mask"]]; subj = D["subj"][D["mask"]]
    arms = arms or (HAND_CANDIDATES + AMP_CANDIDATES +
                    [f"ubm_{e}_{p}|{t}" for e in ENCS for p in POOLS for t in TRANS])
    R = {}
    for a in arms:
        b, t = a.split("|")
        X = transform(D, b, t)
        R[a] = evaluate(X, y, subj, do_ap)
        if keep is None or a in keep:
            R[a]["X"] = X
        del X
    return D, y, subj, R


def summarise(R, y):
    rows = {}
    for a, r in R.items():
        rows[a] = {f"macro_p{k}": L.macro(r[f"p{k}"], y) for k in K}
        if "ap" in r:
            rows[a]["macro_map"] = L.macro(r["ap"], y)
        rows[a]["hub_skew5"] = r["hub_skew5"]
        rows[a]["per_class_p5"] = {int(c): float(r["p5"][y == c].mean()) for c in np.unique(y)}
    return rows


def residualise(X, A):
    A1 = np.c_[A, np.ones(len(A))]
    beta, *_ = np.linalg.lstsq(A1, X, rcond=None)
    return X - A1 @ beta


def main_run():
    os.makedirs(RES, exist_ok=True)
    allres, cache = {}, {}
    ubm_star = perm_star = None
    for name in DATASETS:          # D1 first: UBM* is selected on it, then only needed matrices are kept (memory)
        t0 = time.time()
        D, y, subj, R = run_dataset(name, keep=None if ubm_star is None else set(HAND_CANDIDATES) | {ubm_star, perm_star})
        allres[name] = dict(n=int(len(y)), n_subj=int(len(np.unique(subj))),
                            class_counts={int(c): int((y == c).sum()) for c in np.unique(y)},
                            arms=summarise(R, y))
        if ubm_star is None:       # ---- pre-registered selection on D1
            d1 = allres["D1_hmc"]["arms"]
            ubm_star = max(UBM_CANDIDATES, key=lambda a: (round(d1[a]["macro_p5"], 6), -UBM_CANDIDATES.index(a)))
            perm_star = ubm_star.replace("ubm_small_", "ubm_small_perm_").replace("ubm_base_", "ubm_base_perm_")
        keep_arms = set(HAND_CANDIDATES) | {ubm_star, perm_star}
        for a in list(R):
            if a not in keep_arms:
                R[a].pop("X", None); R[a].pop("ap", None)
        keep_base = {"hand", "amp"} | ({f"ubm_{e}_{p}" for e in ENCS for p in POOLS} if name in ("D1_hmc", "D2_zan")
                                       else {ubm_star.split("|")[0]})
        D["raw"] = {b: (v.astype(np.float32) if name in ("D1_hmc", "D2_zan") else v) for b, v in D["raw"].items() if b in keep_base}
        cache[name] = (D, y, subj, R)
        import gc; gc.collect()
        print(name, len(y), f"{time.time() - t0:.0f}s", flush=True)
    out = dict(ubm_star=ubm_star, perm_star=perm_star, datasets={})
    praw = []
    for name in DATASETS:
        D, y, subj, R = cache[name]; S = allres[name]["arms"]
        hand_star = max(HAND_CANDIDATES, key=lambda a: S[a]["macro_p5"])
        amp_star = max(AMP_CANDIDATES, key=lambda a: S[a]["macro_p5"])
        va, vb, vp = R[ubm_star]["p5"], R[hand_star]["p5"], R[perm_star]["p5"]
        delta = L.macro(va, y) - L.macro(vb, y)
        bd = paired_boot(va, vb, y, subj); bp = paired_boot(va, vp, y, subj, seed=3)
        pn = perm_null(R[ubm_star]["nb"], R[hand_star]["nb"], y, subj)
        p_boot = float((bd <= 0).mean()); p_perm = float((1 + (pn >= delta).sum()) / (1 + len(pn)))
        # perm null of each arm vs chance (global label shuffle, 200 reps) for UBM* and HAND*
        rng = np.random.default_rng(5)
        chance = {a: [L.macro(L.per_query_prec(R[a]["nb"], yp, 5), yp) for yp in
                      (rng.permutation(y) for _ in range(N_PERM))] for a in (ubm_star, hand_star)}
        # kill tests
        dd = dict(hand_star=hand_star, amp_star=amp_star, delta_p5=delta,
                  ubm_p5=L.macro(va, y), hand_p5=L.macro(vb, y), perm_p5=L.macro(vp, y), amp_p5=S[amp_star]["macro_p5"],
                  delta_ci=[float(np.percentile(bd, 2.5)), float(np.percentile(bd, 97.5))], p_boot=p_boot,
                  p_perm=p_perm, p_primary=max(p_boot, p_perm),
                  perm_null_mean=float(pn.mean()), perm_null_sd=float(pn.std()),
                  ubm_minus_perm=L.macro(va, y) - L.macro(vp, y),
                  ubm_minus_perm_ci=[float(np.percentile(bp, 2.5)), float(np.percentile(bp, 97.5))],
                  chance_ubm_mean=float(np.mean(chance[ubm_star])), chance_ubm_max=float(np.max(chance[ubm_star])),
                  chance_hand_mean=float(np.mean(chance[hand_star])), chance_hand_max=float(np.max(chance[hand_star])),
                  delta_map=S[ubm_star]["macro_map"] - S[hand_star]["macro_map"],
                  delta_p1=S[ubm_star]["macro_p1"] - S[hand_star]["macro_p1"],
                  delta_p20=S[ubm_star]["macro_p20"] - S[hand_star]["macro_p20"])
        # K3 leave-one-class-out
        cl = np.unique(y)
        dd["loco_delta"] = {int(c): float(np.mean([va[y == k].mean() - vb[y == k].mean() for k in cl if k != c]))
                            for c in cl}
        dd["per_class_delta"] = {int(c): float(va[y == c].mean() - vb[y == c].mean()) for c in cl}
        # K4 CSLS
        ca = evaluate(R[ubm_star]["X"], y, subj, False, True); cb = evaluate(R[hand_star]["X"], y, subj, False, True)
        dd["csls_delta_p5"] = L.macro(ca["p5"], y) - L.macro(cb["p5"], y)
        dd["csls_ubm_p5"], dd["csls_hand_p5"] = L.macro(ca["p5"], y), L.macro(cb["p5"], y)
        dd["hub_skew5_ubm"], dd["hub_skew5_hand"] = R[ubm_star]["hub_skew5"], R[hand_star]["hub_skew5"]
        # mutual-NN precision@5: only neighbours that also list the query in their own top-5
        def mutual(nb):
            top = nb[:, :5]; sets = [set(r) for r in top]
            vals = []
            for q in range(len(top)):
                m = [j for j in top[q] if q in sets[j]]
                vals.append(np.mean(y[m] == y[q]) if m else np.nan)
            return np.array(vals)
        ma, mb = mutual(R[ubm_star]["nb"]), mutual(R[hand_star]["nb"])
        okm = ~np.isnan(ma) & ~np.isnan(mb)
        dd["mutual_delta_p5"] = float(np.nanmean([np.nanmean(ma[y == c]) - np.nanmean(mb[y == c]) for c in cl]))
        dd["mutual_coverage_ubm"], dd["mutual_coverage_hand"] = float((~np.isnan(ma)).mean()), float((~np.isnan(mb)).mean())
        # K2 residualise UBM* on AMP (same transform), label-free
        tU = ubm_star.split("|")[1]
        XA = transform(D, "amp", tU)
        Xr = residualise(R[ubm_star]["X"], XA)
        er = evaluate(Xr, y, subj, False)
        dd["resid_amp_ubm_p5"] = L.macro(er["p5"], y); dd["resid_amp_delta_p5"] = dd["resid_amp_ubm_p5"] - dd["hand_p5"]
        out["datasets"][name] = dd
        if name in HELD_OUT:
            praw.append(dd["p_primary"])
    adj = holm(praw)
    passes = 0
    for i, name in enumerate(HELD_OUT):
        dd = out["datasets"][name]; dd["p_holm"] = float(adj[i])
        dd["pass_primary"] = bool(dd["delta_p5"] >= 0.03 and dd["p_holm"] < 0.05 and dd["ubm_minus_perm_ci"][0] > 0)
        dd["kill_perm"] = bool(dd["ubm_minus_perm_ci"][0] <= 0)
        dd["kill_amp"] = bool(dd["amp_p5"] >= dd["ubm_p5"] or dd["resid_amp_delta_p5"] < 0.03)
        dd["kill_class"] = bool(min(dd["loco_delta"].values()) <= 0.01)
        dd["kill_hub"] = bool(dd["csls_delta_p5"] <= 0)
        dd["pass_after_kills"] = bool(dd["pass_primary"] and not (dd["kill_amp"] or dd["kill_class"] or dd["kill_hub"]))
        passes += dd["pass_after_kills"]
    out["n_pass_held_out"] = int(passes)
    out["n_pass_before_kills"] = int(sum(out["datasets"][n]["pass_primary"] for n in HELD_OUT))
    # ---- secondary: cross-dataset sleep retrieval (query lab -> pile of the other lab)
    out["cross"] = cross_dataset(cache)
    json.dump(dict(primary=out, tables=allres), open(f"{RES}/results.json", "w"), indent=1, default=float)
    return out, allres


def cross_dataset(cache):
    Da, ya, sa, _ = cache["D1_hmc"]; Db, yb, sb, _ = cache["D2_zan"]
    res = {}
    for base in ["hand", "amp"] + [f"ubm_{e}_{p}" for e in ENCS for p in POOLS]:
        for t in ("z", "zw"):
            Za = L.unit_z(Da["raw"][base], Da["zunit"])[Da["mask"]]
            Zb = L.unit_z(Db["raw"][base], Db["zunit"])[Db["mask"]]
            Z = np.vstack([Za, Zb])
            X = L.global_std(Z) if t == "z" else L.pca_whiten(Z, PCA_K)
            Xn = L.l2n(np.nan_to_num(X)); na = len(Za)
            for direc, (q, p, yq, yp) in {"hmc->zan": (slice(0, na), slice(na, None), ya, yb),
                                          "zan->hmc": (slice(na, None), slice(0, na), yb, ya)}.items():
                S = Xn[q] @ Xn[p].T
                nb = np.argsort(-S, 1)[:, :5]
                v = (yp[nb] == yq[:, None]).mean(1)
                res[f"{base}|{t}|{direc}"] = L.macro(v, yq)
    return res


# ------------------------------------------------------------------ self-test (synthetic, planted structure)
def selftest():
    global SYN
    rng = np.random.default_rng(0)
    n_subj, per = 12, 60; y = np.tile(np.arange(3), n_subj * per // 3); subj = np.repeat(np.arange(n_subj).astype(str), per)
    signal_ = np.eye(3)[y] @ rng.standard_normal((3, 16)) * 1.5
    offs = np.repeat(rng.standard_normal((n_subj, 16)) * 3, per, 0)     # strong subject offset (removed by z)
    good = signal_ + offs + rng.standard_normal((len(y), 16))
    noise = offs + rng.standard_normal((len(y), 16))
    SYN = dict(y=y, subj=subj, unit=subj, hand=noise, amp=noise[:, :4])
    for e in ENCS:
        for p in POOLS:
            SYN[f"ubm_{e}_{p}"] = good if not e.endswith("perm") else noise
    D, yy, ss, R = run_dataset("SYN")
    S = summarise(R, yy)
    g, n = S["ubm_small_tm|z"]["macro_p5"], S["hand|z"]["macro_p5"]
    graw = S["ubm_small_tm|raw"]["macro_p5"]
    print(f"planted z: {g:.3f}  noise z: {n:.3f}  planted raw: {graw:.3f}  chance=0.333")
    assert g > 0.8 and abs(n - 1 / 3) < 0.08, "metric self-test failed"
    # other-subject constraint
    nb = R["ubm_small_tm|z"]["nb"]; assert (ss[nb] != ss[:, None]).all(), "same-subject neighbour leaked"
    pn = perm_null(R["ubm_small_tm|z"]["nb"], R["hand|z"]["nb"], yy, ss, n=50)
    print(f"perm-null delta mean {pn.mean():.3f} sd {pn.std():.3f} (observed {g - n:.3f})")
    assert abs(pn.mean()) < 0.03
    bd = paired_boot(R["ubm_small_tm|z"]["p5"], R["hand|z"]["p5"], yy, ss, n=200)
    print(f"boot CI {np.percentile(bd, 2.5):.3f}..{np.percentile(bd, 97.5):.3f}")
    print("SELFTEST OK")


if __name__ == "__main__":
    if sys.argv[1] == "selftest":
        selftest()
    else:
        out, _ = main_run()
        print(json.dumps({k: v for k, v in out.items() if k != "cross"}, indent=1, default=float)[:6000])
