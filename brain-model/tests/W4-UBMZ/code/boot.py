"""boot.py: night-level bootstrap (B = 2000), tests, Holm, kill tests and the mechanical verdict.
Kappa is computed from the pooled confusion matrix over all held-out windows of a dataset (W4 rule)."""
import glob, json, os
import numpy as np
B_BOOT, K = 2000, 5
STAGES = ["W", "N1", "N2", "N3", "REM"]
DSETS = ["ds007181", "ds005207"]
MIN_EFFECT = 0.010


def kappa_from_conf(Cm):
    n = Cm.sum((-1, -2))
    po = np.trace(Cm, axis1=-2, axis2=-1) / n
    pe = (Cm.sum(-1) * Cm.sum(-2)).sum(-1) / n ** 2
    return (po - pe) / (1 - pe)


def f1_from_conf(Cm):
    d = np.diagonal(Cm, axis1=-2, axis2=-1)
    return 2 * d / np.maximum(Cm.sum(-1) + Cm.sum(-2), 1)


def balacc_from_conf(Cm):
    rows = Cm.sum(-1)
    return np.nanmean(np.where(rows > 0, np.diagonal(Cm, axis1=-2, axis2=-1) / np.maximum(rows, 1), np.nan), -1)


def conf_by_night(y, pred, g):
    nn = int(g.max()) + 1
    out = np.zeros((nn, K, K), np.int64)
    np.add.at(out, (g, y, pred), 1)
    return out


class Ctx:
    def __init__(self, res, dry):
        self.res, self.dry = res, dry
        self.meta = {ds: np.load(f"{res}/meta_{ds}.npz") for ds in DSETS}
        rng = np.random.default_rng(7)
        self.W = {ds: rng.multinomial(len(self.meta[ds]["units"]), np.full(len(self.meta[ds]["units"]), 1 / len(self.meta[ds]["units"])), B_BOOT)
                  for ds in DSETS}
        self.DI = rng.integers(0, 20, (B_BOOT, 20))
        self._c = {}

    def conf(self, ds, arm, z, N):
        k = (ds, arm, z, N)
        if k not in self._c:
            p = np.load(f"{self.res}/fits/{ds}__{arm}__{z}__N{N}.npz")["pred"]
            m = self.meta[ds]
            self._c[k] = np.stack([conf_by_night(m["y"], pd, m["g"]) for pd in p])  # (draws, nights, K, K)
        return self._c[k]

    def boot_kappa(self, ds, arm, z, N, keep=None):
        C = self.conf(ds, arm, z, N).astype(np.float64)
        W = self.W[ds] if keep is None else self.W_keep(ds, keep)
        pooled = np.einsum("bn,dnk->bdk", W, C.reshape(C.shape[0], C.shape[1], -1)).reshape(B_BOOT, C.shape[0], K, K)
        kb = kappa_from_conf(pooled)  # (B, draws)
        if C.shape[0] == 1:
            return kb[:, 0]
        return np.take_along_axis(kb, self.DI, 1).mean(1)

    def W_keep(self, ds, keep):
        rng = np.random.default_rng(8)
        n = len(self.meta[ds]["units"]); idx = np.where(keep)[0]
        W = np.zeros((B_BOOT, n)); W[:, idx] = rng.multinomial(len(idx), np.full(len(idx), 1 / len(idx)), B_BOOT)
        return W

    def point(self, ds, arm, z, N, keep=None):
        C = self.conf(ds, arm, z, N)
        if keep is not None:
            C = C[:, keep]
        return float(kappa_from_conf(C.sum(1)).mean())

    def contrast(self, ds, a, b, N="all", keep=None):
        """a, b = (arm, zsrc). Paired: same bootstrap weights for both arms."""
        pa, pb = self.point(ds, *a, N, keep), self.point(ds, *b, N, keep)
        d = self.boot_kappa(ds, *a, N, keep) - self.boot_kappa(ds, *b, N, keep)
        return dict(ds=ds, a=f"{a[0]}[{a[1]}]", b=f"{b[0]}[{b[1]}]", N=str(N), kappa_a=pa, kappa_b=pb, delta=pa - pb,
                    ci=[float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))],
                    p=float((1 + (d <= 0).sum()) / (B_BOOT + 1)))

    def per_night_kappa(self, ds, arm, z, N="all"):
        C = self.conf(ds, arm, z, N).sum(0)
        with np.errstate(invalid="ignore", divide="ignore"):
            return kappa_from_conf(C.astype(float))

    def f1(self, ds, arm, z, N="all"):
        C = self.conf(ds, arm, z, N)
        return f1_from_conf(C.sum(1)).mean(0)

    def f1_contrast(self, ds, a, b, N="all"):
        out = {}
        Ca, Cb = self.conf(ds, *a, N).astype(float), self.conf(ds, *b, N).astype(float)
        W = self.W[ds]
        def fb(C):
            pooled = np.einsum("bn,dnk->bdk", W, C.reshape(C.shape[0], C.shape[1], -1)).reshape(B_BOOT, C.shape[0], K, K)
            f = f1_from_conf(pooled)  # (B, draws, K)
            return f[:, 0] if C.shape[0] == 1 else np.take_along_axis(f, self.DI[:, :, None], 1).mean(1)
        d = fb(Ca) - fb(Cb)
        pa, pb = self.f1(ds, *a, N), self.f1(ds, *b, N)
        for k, s in enumerate(STAGES):
            out[s] = dict(f1_a=float(pa[k]), f1_b=float(pb[k]), delta=float(pa[k] - pb[k]),
                          ci=[float(np.percentile(d[:, k], 2.5)), float(np.percentile(d[:, k], 97.5))])
        return out


def holm(ps):
    ps = np.asarray(ps, float); o = np.argsort(ps); m = len(ps); adj = np.empty(m); run = 0
    for r, i in enumerate(o):
        run = max(run, min(1.0, (m - r) * ps[i])); adj[i] = run
    return adj.tolist()


def main(res, dry):
    cx = Ctx(res, dry)
    E = "eval"
    PRIM_A, PRIM_B = ("UBMz-b+HANDz", E), ("HANDz", E)
    S = {"family": {}, "secondary": {}, "kills": {}, "f1": {}, "null": {}, "extra": {}, "n_nights": {}, "n_windows": {}}
    allc = []
    for ds in DSETS:
        S["n_nights"][ds] = int(len(cx.meta[ds]["units"])); S["n_windows"][ds] = int(len(cx.meta[ds]["y"]))
    # ---- primary
    prim = {ds: cx.contrast(ds, PRIM_A, PRIM_B) for ds in DSETS}
    hp = holm([prim[ds]["p"] for ds in DSETS])
    for ds, h in zip(DSETS, hp):
        prim[ds]["p_holm"] = h; prim[ds]["pass"] = bool(h < 0.05)
    S["family"] = prim
    # ---- null
    for ds in DSETS:
        reps = [json.load(open(f)) for f in sorted(glob.glob(f"{res}/null/{ds}_rep*.json"))]
        if reps:
            nd = np.array([r["delta"] for r in reps]); obs = prim[ds]["delta"]
            S["null"][ds] = dict(reps=len(reps), observed=obs, null_mean=float(nd.mean()), null_sd=float(nd.std()),
                                 null_p95=float(np.percentile(nd, 95)), p=float((1 + (nd >= obs).sum()) / (len(nd) + 1)))
    # ---- secondary family (Holm over 6)
    sec = []
    for ds in DSETS:
        sec.append(("S1 z-scoring helps: UBMz-b+HANDz vs UBM-b+HANDz", cx.contrast(ds, PRIM_A, ("UBM-b+HANDz", E))))
        sec.append(("S2 learned weights: UBMz-b+HANDz vs PERMz-b+HANDz", cx.contrast(ds, PRIM_A, ("PERMz-b+HANDz", E))))
        sec.append(("S4 few labels (N=4): UBMz-b+HANDz vs HANDz", cx.contrast(ds, PRIM_A, PRIM_B, N=4)))
    hs = holm([c["p"] for _, c in sec])
    for (name, c), h in zip(sec, hs):
        c["name"] = name; c["p_holm"] = h; c["pass"] = bool(h < 0.05)
    S["secondary"] = [c for _, c in sec]
    # ---- per-stage F1
    for ds in DSETS:
        S["f1"][ds] = {"UBMz-b+HANDz vs HANDz (N=all)": cx.f1_contrast(ds, PRIM_A, PRIM_B),
                       "UBMz-b+HANDz vs HANDz (N=4)": cx.f1_contrast(ds, PRIM_A, PRIM_B, N=4),
                       "UBMz-b+HANDz[hour] vs HANDz[hour] (N=all)": cx.f1_contrast(ds, ("UBMz-b+HANDz", "hour"), ("HANDz", "hour")),
                       "UBMz-b+HANDz vs PERMz-b+HANDz (N=all)": cx.f1_contrast(ds, PRIM_A, ("PERMz-b+HANDz", E))}
    # ---- kill tests (evaluated in every dataset; fire if any dataset fires)
    KL = {}
    for ds in DSETS:
        dp = prim[ds]["delta"]; k = {}
        c1 = cx.contrast(ds, ("PERMz-b+HANDz", E), PRIM_B); s2 = [c for c in S["secondary"] if c["ds"] == ds and c["name"].startswith("S2")][0]
        k["K1_PERMz"] = dict(permz_gain=c1, s2_p=s2["p"], fires=bool(c1["delta"] >= 0.5 * dp or s2["p"] >= 0.05))
        kn = cx.per_night_kappa(ds, *PRIM_A) - cx.per_night_kappa(ds, *PRIM_B)
        order = np.argsort(-np.nan_to_num(kn, nan=-np.inf)); keep = np.ones(len(kn), bool); keep[order[:2]] = False
        c2 = cx.contrast(ds, PRIM_A, PRIM_B, keep=keep)
        k["K2_one_or_two_nights"] = dict(dropped=[str(cx.meta[ds]["units"][i]) for i in order[:2]], dropped_deltas=[float(kn[i]) for i in order[:2]],
                                         after_drop=c2, share_nights_positive=float(np.nanmean(kn > 0)), median_night_delta=float(np.nanmedian(kn)),
                                         fires=bool(c2["ci"][0] <= 0))
        c3 = cx.contrast(ds, ("UBMz-b+HANDz", "hour"), ("HANDz", "hour"))
        k["K3_first_hour_leak"] = dict(hour=c3, ratio_to_primary=float(c3["delta"] / dp) if dp != 0 else None,
                                       fires=bool(c3["ci"][0] <= 0 or c3["delta"] < 0.5 * dp))
        c4 = cx.contrast(ds, ("UBMz-b+HANDz+EXGz", E), ("HANDz+EXGz", E))
        k["K4_EOG_EMG"] = dict(with_exg=c4, fires=bool(c4["ci"][0] <= 0 or c4["delta"] < 0.5 * dp))
        KL[ds] = k
    S["kills"] = KL
    fired = {kn: any(KL[ds][kn]["fires"] for ds in DSETS) for kn in KL[DSETS[0]]}
    # ---- extra descriptive contrasts
    extra = []
    pairs = [(("UBMz-b+HANDz", "night"), ("HANDz", "night")), (("UBMz-b+HANDz", "hour"), ("HANDz", E)),
             (("HANDz", "hour"), ("HANDz", E)), (("HANDz", "night"), ("HANDz", E)),
             (("UBMz-b", E), ("UBM-b", E)), (("UBMz-b", E), ("PERMz-b", E)), (("UBMz-b", E), ("HANDz", E)),
             (("UBMz-b", "hour"), ("UBM-b", E)), (("UBMz-b", "night"), ("UBM-b", E)),
             (("UBM-b+HANDz", E), ("HANDz", E)), (("PERMz-b+HANDz", E), ("HANDz", E)),
             (("UBMz-s+HANDz", E), ("HANDz", E)), (("UBMz-s+HANDz", E), ("UBM-s+HANDz", E)), (("UBMz-s", E), ("UBM-s", E)),
             (("UBMz-s+HANDz", "hour"), ("HANDz", "hour")), (("PERMz-b+HANDz", "hour"), ("HANDz", "hour")),
             (("UBMz-b+HANDz", "hour"), ("PERMz-b+HANDz", "hour")), (("HANDz", E), ("HAND", E)),
             (("EXGz", E), ("HANDz", E)), (("HANDz+EXGz", E), ("HANDz", E))]
    for ds in DSETS:
        for N in ("all", 4):
            for a, b in pairs:
                extra.append(cx.contrast(ds, a, b, N=N))
            extra.append(cx.contrast(ds, ("UBMz-b+HANDz", "hour"), ("HANDz", "hour"), N=4) if N == 4 else cx.contrast(ds, ("UBMz-b+HANDz", "night"), ("HANDz", "night"), N=4))
    S["extra"] = extra
    allc = list(prim.values()) + S["secondary"] + extra
    # ---- scores table
    import analyze
    rows = []
    for ds, arm, z, N in analyze.fit_jobs():
        C = cx.conf(ds, arm, z, N); kp = kappa_from_conf(C.sum(1))
        kb = cx.boot_kappa(ds, arm, z, N); f1 = f1_from_conf(C.sum(1)).mean(0); ba = balacc_from_conf(C.sum(1)).mean()
        rows.append(dict(ds=ds, arm=arm, zsrc=z, N=str(N), kappa=float(kp.mean()), kappa_draw_sd=float(kp.std()),
                         ci_lo=float(np.percentile(kb, 2.5)), ci_hi=float(np.percentile(kb, 97.5)), balacc=float(ba),
                         **{f"f1_{s}": float(f1[i]) for i, s in enumerate(STAGES)}))
    import pandas as pd
    pd.DataFrame(rows).to_csv(f"{res}/scores.csv", index=False)
    # per-night kappas for the primary arms
    pn = []
    for ds in DSETS:
        for arm, z in (PRIM_A, PRIM_B, ("UBMz-b+HANDz", "hour"), ("HANDz", "hour"), ("PERMz-b+HANDz", E), ("UBM-b+HANDz", E)):
            for u, kv in zip(cx.meta[ds]["units"], cx.per_night_kappa(ds, arm, z)):
                pn.append(dict(ds=ds, night=str(u), arm=arm, zsrc=z, kappa=float(kv)))
    pd.DataFrame(pn).to_csv(f"{res}/per_night_kappa.csv", index=False)
    # ---- bonus cross-lab
    X = {"transfer": [], "labid": []}
    for f in sorted(glob.glob(f"{res}/xlab/transfer__*.npz")):
        _, arm, z, src, _, dst = os.path.basename(f)[:-4].split("__")
        m = cx.meta[dst]; C = conf_by_night(m["y"], np.load(f)["pred"], m["g"]).astype(float)
        kb = kappa_from_conf(np.einsum("bn,nk->bk", cx.W[dst], C.reshape(len(C), -1)).reshape(B_BOOT, K, K))
        X["transfer"].append(dict(arm=arm, zsrc=z, train=src, test=dst, kappa=float(kappa_from_conf(C.sum(0))),
                                  ci=[float(np.percentile(kb, 2.5)), float(np.percentile(kb, 97.5))]))
    for f in sorted(glob.glob(f"{res}/xlab/labid__*.json")):
        X["labid"].append(json.load(open(f)))
    S["crosslab"] = X
    # ---- mechanical verdict (preregistration §8)
    nulls_ok = all(S["null"].get(ds, {}).get("p", 1.0) < 0.05 for ds in DSETS)
    big = all(prim[ds]["delta"] >= MIN_EFFECT for ds in DSETS)
    passed = all(prim[ds]["pass"] for ds in DSETS) and nulls_ok and big
    if not passed:
        verdict = "NULL"
    elif any(fired.values()):
        verdict = "KILLED"
    else:
        s1 = all(c["ci"][0] > 0 for c in S["secondary"] if c["name"].startswith("S1"))
        s4 = all(c["ci"][0] > 0 for c in S["secondary"] if c["name"].startswith("S4"))
        verdict = "STRONG" if (all(prim[ds]["delta"] >= 0.020 for ds in DSETS) and s1 and s4) else "WEAK"
    S["mechanical"] = dict(primary_passed_both=all(prim[ds]["pass"] for ds in DSETS), nulls_ok=nulls_ok, min_effect_ok=big,
                           kills_fired=fired, verdict=verdict)
    json.dump(S, open(f"{res}/summary.json", "w"), indent=1)
    json.dump(allc, open(f"{res}/all_contrasts.json", "w"), indent=1)
    print(json.dumps(S["mechanical"], indent=1))
    return S
