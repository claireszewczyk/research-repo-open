"""F3 retrieval analysis (pre-registered; see docs/preregistration.md).

usage: python -I code/analysis.py <story1> <story2> [story3]   -> results/results.json
       python -I code/analysis.py --selftest                     (synthetic data, no real features)
"""
import json, sys
from pathlib import Path
import numpy as np

import os
ROOT = Path(os.environ.get("F3_ROOT", Path(__file__).resolve().parents[1]))
F, X = ROOT / "cache" / "feat", ROOT / "cache" / "x"
sys.path.insert(0, str(Path(__file__).resolve().parent))
MARGIN, CEIL, NBOOT, NSHIFT, FD_MAX, PCA_K = 0.03, 0.90, int(os.environ.get("F3_NBOOT", 10000)), int(os.environ.get("F3_NSHIFT", 1000)), 0.5, 100
UBM_ARMS = ["ubm_pooled", "ubm_time"]
HAND_ARMS = ["hand_ts", "hand_ts_pca", "hand_mean"]


# ------------------------------------------------------------------ loading / arms
def load_story(story):
    from embed import aud_parcels
    aud = aud_parcels() - 1                          # 0-based parcel rows
    nonaud = np.setdiff1d(np.arange(379), aud)
    people, feats, excl = [], {}, {}
    for f in sorted((F / story).glob("sub-*.npz")):
        s = f.stem
        meta = np.load(X / story / f"{s}.npz")
        if float(meta["fd"].mean()) > FD_MAX:
            excl[s] = f"mean FD {float(meta['fd'].mean()):.2f} > {FD_MAX}"; continue
        d = dict(np.load(f))
        people.append(s)
        ts = d["hand_ts"]                            # (W, 379, 20)
        a = {"hand_ts": ts.reshape(len(ts), -1), "hand_mean": ts.mean(2),
             "hand_ts_noaud": ts[:, nonaud].reshape(len(ts), -1), "hand_mean_noaud": ts[:, nonaud].mean(2),
             "hand_ts_audonly": ts[:, aud].reshape(len(ts), -1),
             "fd_ts": d["fd_ts"], "gs_ts": d["gs_ts"]}
        for k in ("ubm_pooled", "ubm_time", "perm_pooled", "perm_time", "noaud_pooled", "noaud_time"):
            if k in d:
                a[k] = d[k]
        for k, v in a.items():
            feats.setdefault(k, []).append(v.astype(np.float32))
    W = {len(v) for v in feats["hand_ts"]}
    assert len(W) == 1, f"unequal window counts {W}"
    return people, {k: np.stack(v) for k, v in feats.items() if len(v) == len(people)}, excl


def centre(Z):
    """Per-person centring (label-free: mean over all of that person's windows)."""
    return Z - Z.mean(1, keepdims=True)


def unit(Z):
    return Z / np.maximum(np.linalg.norm(Z, axis=-1, keepdims=True), 1e-12)


def add_pca(feats, others, src, dst):
    """PCA (k=100) fitted on the per-person-centred `src` windows of OTHER stories only."""
    from sklearn.decomposition import PCA
    pool = np.concatenate([centre(o[src]).reshape(-1, o[src].shape[-1]) for o in others])
    pca = PCA(min(PCA_K, *pool.shape), random_state=0).fit(pool)
    n, W, D = feats[src].shape
    feats[dst] = pca.transform(centre(feats[src]).reshape(-1, D)).reshape(n, W, PCA_K).astype(np.float32)


# ------------------------------------------------------------------ retrieval ranks
def ranks(Z, centred=True):
    """Z (n, W, D) -> pairwise ranks R[p, q, i, j] (rank of candidate j for query i, 1 = best;
    diagonal p == q unused) and ISC-average ranks A[p, i, j]."""
    U = unit(centre(Z) if centred else Z)
    n, W, _ = U.shape
    R = np.zeros((n, n, W, W), np.int16)
    for p in range(n):
        S = np.einsum("id,qjd->qij", U[p], U)                          # (n, W, W)
        R[p] = _rank_rows(S)
    A = np.zeros((n, W, W), np.int16)
    tot = U.sum(0)
    for p in range(n):
        M = unit((tot - U[p]) / (n - 1))
        A[p] = _rank_rows(U[p] @ M.T)
    return R, A


def _rank_rows(S):
    """rank of each entry within its last-axis row (1 = highest similarity)."""
    order = np.argsort(-S, axis=-1, kind="stable")
    return (np.argsort(order, axis=-1, kind="stable") + 1).astype(np.int16)


def diag_ranks(R, A, shift=None):
    """Rank of the correct candidate; shift (n,) re-labels person p's windows i -> (i + shift_p) mod W."""
    n, _, W, _ = R.shape
    i = np.arange(W)
    tgt = np.broadcast_to(i, (n, W)) if shift is None else (i[None, :] + shift[:, None]) % W  # (n, W)
    pr = np.stack([R[p][:, i, tgt[p]] for p in range(n)])                            # (n, n, W)
    mask = ~np.eye(n, dtype=bool)
    pair = np.stack([pr[p][mask[p]] for p in range(n)])                              # (n, n-1, W)
    isc = np.stack([A[p][i, tgt[p]] for p in range(n)])                              # (n, W)
    return pair, isc


def summarise(pair, isc, R=None, A=None):
    W = isc.shape[1]
    out = {}
    for name, rk in (("pair", pair), ("isc", isc)):
        ax = tuple(range(1, rk.ndim))
        out[name] = {"top1": (rk <= 1).mean(ax), "top5": (rk <= 5).mean(ax), "mrr": (1.0 / rk).mean(ax)}
    if R is not None:   # +-1 window tolerance (secondary): best-ranked candidate within |j - i| <= 1
        n = R.shape[0]; i = np.arange(W)
        near = np.abs(i[:, None] - i[None, :]) <= 1
        best_pair = np.stack([np.array([[near[w, R[p, q, w].argmin()] for w in range(W)] for q in range(n) if q != p]) for p in range(n)])
        best_isc = np.stack([[near[w, A[p, w].argmin()] for w in range(W)] for p in range(n)])
        out["pair"]["top1_tol1"] = best_pair.mean((1, 2)); out["isc"]["top1_tol1"] = best_isc.mean(1)
    return out


# ------------------------------------------------------------------ statistics
def boot_p(d, rng, n=NBOOT):
    m = d.mean()
    bs = np.array([d[rng.integers(0, len(d), len(d))].mean() for _ in range(n)])
    return float(m), float((bs <= 0).mean()), [float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))]


def holm(ps):
    ps = np.asarray(ps, float); o = np.argsort(ps); adj = np.empty_like(ps); run = 0.0
    for k, idx in enumerate(o):
        run = max(run, (len(ps) - k) * ps[idx]); adj[idx] = min(1.0, run)
    return adj.tolist()


def shift_null(RU, AU, RH, AH, setup, metric_k, obs, rng, n=NSHIFT):
    nP, W = AU.shape[0], AU.shape[1]
    null = np.empty(n); nullU = np.empty(n); nullH = np.empty(n)
    for r in range(n):
        sh = rng.integers(3, W - 2, nP)
        pu, iu = diag_ranks(RU, AU, sh); ph, ih = diag_ranks(RH, AH, sh)
        u = (pu if setup == "pair" else iu) <= metric_k; h = (ph if setup == "pair" else ih) <= metric_k
        ax = tuple(range(1, u.ndim))
        nullU[r], nullH[r] = u.mean(ax).mean(), h.mean(ax).mean(); null[r] = nullU[r] - nullH[r]
    return float((1 + (null >= obs).sum()) / (1 + n)), float(np.percentile(nullU, 95)), float(np.percentile(nullH, 95))


# ------------------------------------------------------------------ main
def evaluate(feats, arms):
    out = {}
    for a in arms:
        if a not in feats:
            continue
        R, A = ranks(feats[a])
        pair, isc = diag_ranks(R, A)
        out[a] = dict(R=R, A=A, s=summarise(pair, isc, R, A))
    return out


def story_block(story, people, feats, ev, sel_ubm, rng, primary=True, ev_raw=None):
    W = feats["hand_ts"].shape[1]
    res = {"story": story, "n_people": len(people), "n_windows": W, "chance_top1": 1 / W, "chance_top5": 5 / W,
           "arms": {a: {setup: {m: float(v.mean()) for m, v in ev[a]["s"][setup].items()} for setup in ("pair", "isc")} for a in ev}}
    if ev_raw:
        res["arms_uncentred"] = {a: {setup: {m: float(v.mean()) for m, v in ev_raw[a]["s"][setup].items()} for setup in ("pair", "isc")} for a in ev_raw}
    comps = {}
    for setup in ("pair", "isc"):
        hands = [h for h in HAND_ARMS if h in ev]
        hbest = max(hands, key=lambda h: ev[h]["s"][setup]["top5"].mean())
        metric = "top5" if ev[hbest]["s"][setup]["top5"].mean() < CEIL else "top1"
        k = 5 if metric == "top5" else 1
        d = ev[sel_ubm]["s"][setup][metric] - ev[hbest]["s"][setup][metric]
        gap, p, ci = boot_p(d, rng)
        p_shift, u95, h95 = shift_null(ev[sel_ubm]["R"], ev[sel_ubm]["A"], ev[hbest]["R"], ev[hbest]["A"], setup, k, gap, rng)
        comps[setup] = dict(ubm=sel_ubm, hand_best=hbest, metric=metric, ubm_value=float(ev[sel_ubm]["s"][setup][metric].mean()),
                            hand_value=float(ev[hbest]["s"][setup][metric].mean()), gap=gap, ci95=ci, p_boot=p, p_shift=p_shift,
                            ubm_shift_null95=u95, hand_shift_null95=h95, frac_people_positive=float((d > 0).mean()),
                            per_person_gap=d.round(4).tolist())
    res["primary"] = comps
    # K1 PERM (same readout, pairwise top-5)
    perm = sel_ubm.replace("ubm", "perm")
    if perm in ev:
        d = ev[sel_ubm]["s"]["pair"]["top5"] - ev[perm]["s"]["pair"]["top5"]
        g, p, ci = boot_p(d, rng)
        res["K1_perm"] = dict(gap=g, p_boot=p, ci95=ci, fires=bool(g <= 0 or p >= 0.05))
    # K2 auditory
    noaud_ubm = sel_ubm.replace("ubm", "noaud")
    res["K2_auditory"] = {"hand_ts_audonly_pair_top5": res["arms"].get("hand_ts_audonly", {}).get("pair", {}).get("top5")}
    if noaud_ubm in ev:
        hn = [h for h in ("hand_ts_noaud", "hand_ts_pca_noaud", "hand_mean_noaud") if h in ev]
        hb = max(hn, key=lambda h: ev[h]["s"]["pair"]["top5"].mean())
        d = ev[noaud_ubm]["s"]["pair"]["top5"] - ev[hb]["s"]["pair"]["top5"]
        g, p, ci = boot_p(d, rng)
        res["K2_auditory"].update(ubm=noaud_ubm, hand_best=hb, gap=g, p_boot=p, ci95=ci, fires=bool(g <= 0))
    # K3 motion / global signal: own retrieval vs their time-shift null (pairwise top-5)
    k3 = {}
    for a in ("fd_ts", "gs_ts"):
        obs = float(ev[a]["s"]["pair"]["top5"].mean())
        nulls = []
        for r in range(200):
            pr, _ = diag_ranks(ev[a]["R"], ev[a]["A"], rng.integers(3, W - 2, len(people)))
            nulls.append((pr <= 5).mean())
        k3[a] = dict(top5=obs, p_shift=float((1 + (np.array(nulls) >= obs).sum()) / 201))
    k3["triggered"] = bool(min(v["p_shift"] for v in k3.values()) < 0.05)
    res["K3_motion_gs"] = k3
    # K5 people
    d = np.array(comps["pair"]["per_person_gap"])
    hb = comps["pair"]["hand_best"]; met = comps["pair"]["metric"]; kk = 5 if met == "top5" else 1
    loo = []
    for p in range(len(people)):
        keep = np.setdiff1d(np.arange(len(people)), [p])
        gu = (ev[sel_ubm]["R"][np.ix_(keep, keep)], ev[sel_ubm]["A"][keep])
        gh = (ev[hb]["R"][np.ix_(keep, keep)], ev[hb]["A"][keep])
        pu, _ = diag_ranks(*gu); ph, _ = diag_ranks(*gh)
        loo.append(float((pu <= kk).mean() - (ph <= kk).mean()))
    sign = np.sign(d.mean())
    res["K5_people"] = dict(frac_positive=float((d > 0).mean()), loo_min=min(loo), loo_max=max(loo),
                            fires=bool((d > 0).mean() < 0.6 or any(np.sign(l) != sign for l in loo)))
    return res


def k4_block(feats, sel_ubm, hbest, setup, rng, m="top5"):
    """Drop first and last 30 s: windows with tau >= 30 and tau + 20 <= dur - 30 (i.e. drop 1 at start, 3 at end)."""
    W = feats["hand_ts"].shape[1]
    keep = np.arange(1, W - 3)
    sub = {a: feats[a][:, keep] for a in (sel_ubm, hbest)}
    ev = evaluate(sub, [sel_ubm, hbest])
    d = ev[sel_ubm]["s"][setup][m] - ev[hbest]["s"][setup][m]
    g, p, ci = boot_p(d, rng, 2000)
    return dict(gap=g, p_boot=p, ci95=ci)


def few_shot(feats, arms, rng):
    """Secondary: ridge from features -> story time, trained on 10 people, tested on the rest."""
    from sklearn.linear_model import RidgeCV
    n, W = feats["hand_ts"].shape[:2]
    perm = np.random.default_rng(0).permutation(n); tr, te = perm[:10], perm[10:]
    tau = 20 + 10 * np.arange(W)
    out = {}
    for a in arms:
        if a not in feats:
            continue
        Z = centre(feats[a]); Z = Z / Z.reshape(-1, Z.shape[-1]).std(0).clip(1e-6)
        m = RidgeCV(alphas=np.logspace(-2, 6, 17)).fit(Z[tr].reshape(-1, Z.shape[-1]), np.tile(tau, len(tr)))
        pred = m.predict(Z[te].reshape(-1, Z.shape[-1])).reshape(len(te), W)
        err = np.abs(pred - tau[None])
        out[a] = dict(median_abs_err_s=float(np.median(err)), within_10s=float((err <= 10).mean()))
    return out


def main(stories):
    rng = np.random.default_rng(20261218)
    loaded = {s: load_story(s) for s in stories}
    for s in stories:
        others = [loaded[o][1] for o in stories if o != s]
        if others:
            add_pca(loaded[s][1], others, "hand_ts", "hand_ts_pca")
            add_pca(loaded[s][1], others, "hand_ts_noaud", "hand_ts_pca_noaud")
    arms = HAND_ARMS + UBM_ARMS + ["perm_pooled", "perm_time", "noaud_pooled", "noaud_time", "hand_ts_noaud",
                                   "hand_ts_pca_noaud", "hand_mean_noaud", "hand_ts_audonly", "fd_ts", "gs_ts"]
    results = {"exclusions": {s: loaded[s][2] for s in stories}, "people": {s: loaded[s][0] for s in stories}}
    ev1 = evaluate(loaded[stories[0]][1], arms)
    sel = max(UBM_ARMS, key=lambda a: ev1[a]["s"]["pair"]["top5"].mean())     # frozen selection rule
    results["selected_ubm_arm"] = sel
    blocks, pvals = [], []
    for k, s in enumerate(stories):
        people, feats, _ = loaded[s]
        ev = ev1 if k == 0 else evaluate(feats, arms)
        ev_raw = {a: dict(s=summarise(*diag_ranks(*ranks(feats[a], centred=False)))) for a in HAND_ARMS + UBM_ARMS + ["perm_pooled", "perm_time"] if a in feats}
        b = story_block(s, people, feats, ev, sel, rng, ev_raw=ev_raw)
        b["K4_onset_drift"] = {setup: k4_block(feats, sel, b["primary"][setup]["hand_best"], setup, rng, b["primary"][setup]["metric"]) for setup in ("pair", "isc")}
        b["few_shot"] = few_shot(feats, HAND_ARMS + UBM_ARMS + ["perm_pooled", "perm_time"], rng)
        blocks.append(b)
        if k < 2:
            pvals += [b["primary"]["pair"]["p_boot"], b["primary"]["isc"]["p_boot"]]
        del ev
    adj = holm(pvals)
    for k in range(min(2, len(blocks))):
        blocks[k]["primary"]["pair"]["p_holm"], blocks[k]["primary"]["isc"]["p_holm"] = adj[2 * k], adj[2 * k + 1]
    results["stories"] = blocks
    results["verdict_inputs"] = verdict(blocks[:2])
    (ROOT / "results").mkdir(exist_ok=True)
    json.dump(results, open(ROOT / "results" / "results.json", "w"), indent=1)
    print(json.dumps(results["verdict_inputs"], indent=1))


def verdict(b):
    def passes(c):
        return c["gap"] >= MARGIN and c.get("p_holm", 1) < 0.05 and c["p_shift"] < 0.05
    pair_ok = all(passes(x["primary"]["pair"]) for x in b)
    isc_ok = all(passes(x["primary"]["isc"]) for x in b)
    k1 = any(x.get("K1_perm", {}).get("fires", True) for x in b)
    k2 = any(x["K2_auditory"].get("fires", False) for x in b)
    k4 = any(x["K4_onset_drift"]["pair"]["gap"] < MARGIN / 2 for x in b)
    k5 = any(x["K5_people"]["fires"] for x in b)
    k3 = any(x["K3_motion_gs"]["triggered"] for x in b)
    story1_all = passes(b[0]["primary"]["pair"]) and passes(b[0]["primary"]["isc"])
    s2_same_sign = len(b) > 1 and b[1]["primary"]["pair"]["gap"] >= MARGIN / 2
    mech = "STRONG" if pair_ok and isc_ok and not k1 else ("WEAK" if (pair_ok or (story1_all and s2_same_sign)) and not k1 else "NULL")
    kills = dict(K1=k1, K2=k2, K4=k4, K5=k5, K3_triggered_needs_regression_check=k3)
    call = "KILLED" if mech in ("STRONG", "WEAK") and (k2 or k4 or k5) else mech
    return dict(mechanical=mech, kills=kills, call=call, pair_ok=pair_ok, isc_ok=isc_ok)


def selftest():
    """Synthetic: shared story signal + noise; arm 'good' carries more shared signal than 'bad'."""
    rng = np.random.default_rng(1)
    n, W = 12, 30
    shared = rng.normal(size=(W, 50))
    good = shared[None] * 1.0 + rng.normal(size=(n, W, 50)) * 3
    bad = shared[None] * 0.3 + rng.normal(size=(n, W, 50)) * 3
    for name, Z in (("good", good), ("bad", bad), ("noise", rng.normal(size=(n, W, 50)))):
        R, A = ranks(Z.astype(np.float32)); pair, isc = diag_ranks(R, A); s = summarise(pair, isc, R, A)
        print(name, {k: round(float(v["top5"].mean()), 3) for k, v in s.items()}, "chance", round(5 / W, 3))
    R, A = ranks(good.astype(np.float32)); pr, ir = diag_ranks(R, A, rng.integers(3, W - 2, n))
    print("good under time shift", round(float((pr <= 5).mean()), 3), round(float((ir <= 5).mean()), 3))
    # rank sanity: diagonal-only similarity must give rank 1
    Z = np.stack([np.eye(W)] * 4).astype(np.float32) + 0.01
    R, A = ranks(Z, centred=False); pr, ir = diag_ranks(R, A); assert (pr == 1).all() and (ir == 1).all()
    print("holm", holm([0.01, 0.04, 0.03, 0.2]))
    print("selftest OK")


if __name__ == "__main__":
    selftest() if sys.argv[1] == "--selftest" else main(sys.argv[1:])
