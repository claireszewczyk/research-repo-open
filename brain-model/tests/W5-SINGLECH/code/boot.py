"""boot.py: night-level bootstrap (B = 2000), tests, Holm, kill tests and the mechanical verdict (preregistration s.8).
Kappa from the pooled confusion matrix over all held-out scored windows of a dataset (W4 rule). Adapted from W4 boot.py."""
import glob, json, os
import numpy as np
B_BOOT, K = 2000, 5
STAGES = ["W", "N1", "N2", "N3", "REM"]
MIN_EFFECT = 0.010
PRIM = ("UBMz-b+HANDz", "HANDz")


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


def holm(ps):
    ps = np.asarray(ps, float); o = np.argsort(ps); m = len(ps); adj = np.empty(m); run = 0
    for r, i in enumerate(o):
        run = max(run, min(1.0, (m - r) * ps[i])); adj[i] = run
    return adj.tolist()


class Ctx:
    def __init__(self, res, dsets):
        self.res = res
        self.meta = {ds: np.load(f"{res}/meta_{ds}.npz") for ds in dsets}
        rng = np.random.default_rng(7)
        self.W = {ds: rng.multinomial(len(self.meta[ds]["units"]), np.full(len(self.meta[ds]["units"]), 1 / len(self.meta[ds]["units"])), B_BOOT)
                  for ds in dsets}
        self._c = {}

    def conf(self, ds, c, a):
        k = (ds, c, a)
        if k not in self._c:
            p = np.load(f"{self.res}/fits/{ds}__{c}__{a}.npz")["pred"][0]
            m = self.meta[ds]
            self._c[k] = conf_by_night(m["y"], p, m["g"]).astype(np.float64)  # (nights, K, K)
        return self._c[k]

    def Wk(self, ds, keep):
        if keep is None:
            return self.W[ds]
        rng = np.random.default_rng(8); n = len(self.meta[ds]["units"]); idx = np.where(keep)[0]
        W = np.zeros((B_BOOT, n)); W[:, idx] = rng.multinomial(len(idx), np.full(len(idx), 1 / len(idx)), B_BOOT)
        return W

    def boot_conf(self, ds, c, a, keep=None):
        C = self.conf(ds, c, a)
        return np.einsum("bn,nk->bk", self.Wk(ds, keep), C.reshape(len(C), -1)).reshape(B_BOOT, K, K)

    def point(self, ds, c, a, keep=None):
        C = self.conf(ds, c, a)
        return float(kappa_from_conf((C if keep is None else C[keep]).sum(0)))

    def delta_boot(self, ds, ca, cb, keep=None):
        return kappa_from_conf(self.boot_conf(ds, *ca, keep)) - kappa_from_conf(self.boot_conf(ds, *cb, keep))

    def contrast(self, ds, ca, cb, keep=None):
        """ca, cb = (cond, arm). Paired: same bootstrap weights for both."""
        pa, pb = self.point(ds, *ca, keep), self.point(ds, *cb, keep)
        d = self.delta_boot(ds, ca, cb, keep)
        return dict(ds=ds, a=f"{ca[1]}[{ca[0]}]", b=f"{cb[1]}[{cb[0]}]", kappa_a=pa, kappa_b=pb, delta=pa - pb,
                    ci=[float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))],
                    p=float((1 + (d <= 0).sum()) / (B_BOOT + 1)))

    def dd_contrast(self, ds, c1, c2, a=PRIM[0], b=PRIM[1]):
        """difference of gains: [a - b in c1] - [a - b in c2], paired over nights."""
        g1 = self.point(ds, c1, a) - self.point(ds, c1, b); g2 = self.point(ds, c2, a) - self.point(ds, c2, b)
        d = self.delta_boot(ds, (c1, a), (c1, b)) - self.delta_boot(ds, (c2, a), (c2, b))
        return dict(ds=ds, name=f"gain[{c1}] - gain[{c2}] ({a} vs {b})", gain_1=g1, gain_2=g2, delta=g1 - g2,
                    ci=[float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))],
                    p=float((1 + (d <= 0).sum()) / (B_BOOT + 1)))

    def f1_contrast(self, ds, ca, cb):
        fa, fb = f1_from_conf(self.conf(ds, *ca).sum(0)), f1_from_conf(self.conf(ds, *cb).sum(0))
        d = f1_from_conf(self.boot_conf(ds, *ca)) - f1_from_conf(self.boot_conf(ds, *cb))
        return {s: dict(f1_a=float(fa[k]), f1_b=float(fb[k]), delta=float(fa[k] - fb[k]),
                        ci=[float(np.percentile(d[:, k], 2.5)), float(np.percentile(d[:, k], 97.5))],
                        p=float((1 + (d[:, k] <= 0).sum()) / (B_BOOT + 1))) for k, s in enumerate(STAGES)}

    def per_night_kappa(self, ds, c, a):
        with np.errstate(invalid="ignore", divide="ignore"):
            return kappa_from_conf(self.conf(ds, c, a))


def main(res, dry, dsets):
    import analyze
    prim_ds = [d for d in dsets if d in ("ds007181", "ds005207")]
    cx = Ctx(res, dsets)
    S = {"n_nights": {}, "n_windows": {}, "family": {}, "null": {}, "secondary": [], "kills": {}, "f1": {}, "extra": []}
    for ds in dsets:
        S["n_nights"][ds] = int(len(cx.meta[ds]["units"])); S["n_windows"][ds] = int(len(cx.meta[ds]["y"]))
    A, Bm = ("AF", PRIM[0]), ("AF", PRIM[1])
    # ---- primary (Holm over the two primary datasets)
    prim = {ds: cx.contrast(ds, A, Bm) for ds in prim_ds}
    for ds, h in zip(prim_ds, holm([prim[ds]["p"] for ds in prim_ds])):
        prim[ds]["p_holm"] = h; prim[ds]["pass"] = bool(h < 0.05)
    S["family"] = prim
    # ---- shuffled-label null
    for ds in dsets:
        reps = [json.load(open(f)) for f in sorted(glob.glob(f"{res}/null/{ds}_rep*.json"))]
        if reps:
            c = analyze.PRIM_COND[ds]
            obs = cx.point(ds, c, PRIM[0]) - cx.point(ds, c, PRIM[1])
            nd = np.array([r["delta"] for r in reps])
            S["null"][ds] = dict(reps=len(reps), observed=obs, null_mean=float(nd.mean()), null_sd=float(nd.std()),
                                 null_p95=float(np.percentile(nd, 95)), p=float((1 + (nd >= obs).sum()) / (len(nd) + 1)))
    # ---- secondary family (Holm over 8)
    sec = []
    for ds in prim_ds:
        sec.append(("S1 mechanism: gain in A (F4) > gain in C (full montage + EOG/EMG)", cx.dd_contrast(ds, "AF", "C")))
        f1 = cx.f1_contrast(ds, A, Bm)
        for st in ("N1", "REM"):
            sec.append((f"S2 per-stage F1 {st}: UBMz-b+HANDz vs HANDz in A", dict(ds=ds, **f1[st])))
        sec.append(("S3 learned weights: UBMz-b+HANDz vs PERMz-b+HANDz in A", cx.contrast(ds, A, ("AF", "PERMz-b+HANDz"))))
    for (name, c), h in zip(sec, holm([c["p"] for _, c in sec])):
        c["name"] = name; c["p_holm"] = h; c["pass"] = bool(h < 0.05)
    S["secondary"] = [c for _, c in sec]
    # ---- per-stage F1 tables
    for ds in dsets:
        conds = analyze.COND_DS[ds]
        S["f1"][ds] = {f"UBMz-b+HANDz vs HANDz [{c}]": cx.f1_contrast(ds, (c, PRIM[0]), (c, PRIM[1])) for c in conds}
    # ---- kill tests (fire if they fire in either primary dataset)
    KL = {}
    for ds in prim_ds:
        dp = prim[ds]["delta"]; k = {}
        c1 = cx.contrast(ds, ("AF", "PERMz-b+HANDz"), Bm)
        s3 = [c for c in S["secondary"] if c["ds"] == ds and c["name"].startswith("S3")][0]
        k["K1_PERMz"] = dict(permz_gain=c1, s3_p=s3["p"], fires=bool(c1["delta"] >= 0.5 * dp or s3["p"] >= 0.05))
        kn = cx.per_night_kappa(ds, *A) - cx.per_night_kappa(ds, *Bm)
        order = np.argsort(-np.nan_to_num(kn, nan=-np.inf)); keep = np.ones(len(kn), bool); keep[order[:2]] = False
        c2 = cx.contrast(ds, A, Bm, keep=keep)
        k["K2_one_or_two_subjects"] = dict(dropped=[str(cx.meta[ds]["units"][i]) for i in order[:2]],
                                           dropped_deltas=[float(kn[i]) for i in order[:2]], after_drop=c2,
                                           share_nights_positive=float(np.nanmean(kn > 0)), median_night_delta=float(np.nanmedian(kn)),
                                           fires=bool(c2["ci"][0] <= 0))
        c3 = cx.contrast(ds, ("AC", PRIM[0]), ("AC", PRIM[1]))
        k["K3_central_channel"] = dict(central=c3, ratio_to_primary=float(c3["delta"] / dp) if dp != 0 else None,
                                       fires=bool(c3["ci"][0] <= 0 or c3["delta"] < 0.5 * dp))
        c4 = cx.contrast(ds, ("AF", "UBMz-b+HANDz+TIME"), ("AF", "HANDz+TIME"))
        k["K4_time_of_night"] = dict(with_time=c4, time_only_kappa=cx.point(ds, "AF", "TIME"),
                                     time_vs_handz=cx.contrast(ds, ("AF", "TIME"), Bm),
                                     fires=bool(c4["ci"][0] <= 0 or c4["delta"] < 0.5 * dp))
        KL[ds] = k
    S["kills"] = KL
    fired = {kn: any(KL[ds][kn]["fires"] for ds in prim_ds) for kn in KL[prim_ds[0]]} if prim_ds else {}
    # ---- descriptive contrasts (no Holm)
    ex = []
    for ds in dsets:
        for c in analyze.COND_DS[ds]:
            arms = analyze.arms_for(ds, c)
            pairs = [(PRIM[0], PRIM[1]), ("UBM-b+HANDz", "HANDz"), ("PERMz-b+HANDz", "HANDz"), ("PERM-b+HANDz", "HANDz"),
                     ("UBMz-s+HANDz", "HANDz"), ("UBM-s+HANDz", "HANDz"), ("UBMz-b", "UBM-b"), ("UBMz-b", "PERMz-b"),
                     ("UBMz-b", "HANDz"), ("HANDz", "HAND"), ("UBMz-s", "UBM-s"), (PRIM[0], "PERMz-b+HANDz"),
                     ("UBMz-b+HANDz+EXGz", "HANDz+EXGz"), ("HANDz+EXGz", "HANDz"), ("UBMz-b+HANDz+TIME", "HANDz+TIME"),
                     ("TIME", "HANDz"), ("HANDz+TIME", "HANDz")]
            for a, b in pairs:
                if a in arms and b in arms:
                    ex.append(cx.contrast(ds, (c, a), (c, b)))
        conds = analyze.COND_DS[ds]
        for c1, c2 in [("AF", "C"), ("AC", "C"), ("B", "C"), ("AF", "B"), ("AF", "AC"), ("AP", "C"), ("AP", "AF"), ("H1", "H2")]:
            if c1 in conds and c2 in conds:
                ex.append(cx.dd_contrast(ds, c1, c2))
        for c1, c2 in [("C", "AF"), ("B", "AF"), ("AC", "AF"), ("AP", "AF"), ("H2", "H1")]:
            if c1 in conds and c2 in conds:  # what the extra channels are worth to HANDz itself
                ex.append(cx.contrast(ds, (c1, "HANDz"), (c2, "HANDz")))
                ex.append(cx.contrast(ds, (c1, PRIM[0]), (c2, PRIM[0])))
    S["extra"] = ex
    # ---- scores table
    import pandas as pd
    rows = []
    for ds, c, a in analyze.fit_jobs():
        C = cx.conf(ds, c, a); kb = kappa_from_conf(cx.boot_conf(ds, c, a)); f1 = f1_from_conf(C.sum(0))
        rows.append(dict(ds=ds, cond=c, arm=a, kappa=cx.point(ds, c, a), ci_lo=float(np.percentile(kb, 2.5)),
                         ci_hi=float(np.percentile(kb, 97.5)), balacc=float(balacc_from_conf(C.sum(0))),
                         **{f"f1_{s}": float(f1[i]) for i, s in enumerate(STAGES)}))
    pd.DataFrame(rows).to_csv(f"{res}/scores.csv", index=False)
    pn = []
    for ds in dsets:
        for c in analyze.COND_DS[ds]:
            for a in (PRIM[0], PRIM[1], "PERMz-b+HANDz"):
                if a in analyze.arms_for(ds, c):
                    for u, kv in zip(cx.meta[ds]["units"], cx.per_night_kappa(ds, c, a)):
                        pn.append(dict(ds=ds, night=str(u), cond=c, arm=a, kappa=float(kv)))
    pd.DataFrame(pn).to_csv(f"{res}/per_night_kappa.csv", index=False)
    # ---- mechanical verdict
    nulls_ok = all(S["null"].get(ds, {}).get("p", 1.0) < 0.05 for ds in prim_ds)
    big = all(prim[ds]["delta"] >= MIN_EFFECT for ds in prim_ds)
    passed = bool(prim_ds) and all(prim[ds]["pass"] for ds in prim_ds) and nulls_ok and big
    if not passed:
        verdict = "NULL"
    elif any(fired.values()):
        verdict = "KILLED"
    else:
        s1 = all(c["ci"][0] > 0 for c in S["secondary"] if c["name"].startswith("S1"))
        verdict = "STRONG" if (all(prim[ds]["delta"] >= 0.020 for ds in prim_ds) and s1) else "WEAK"
    S["mechanical"] = dict(primary_passed_both=all(prim[ds]["pass"] for ds in prim_ds), nulls_ok=nulls_ok,
                           min_effect_ok=big, kills_fired=fired, verdict=verdict)
    json.dump(S, open(f"{res}/summary.json", "w"), indent=1)
    json.dump(list(prim.values()) + S["secondary"] + ex, open(f"{res}/all_contrasts.json", "w"), indent=1)
    print(json.dumps(S["mechanical"], indent=1))
    return S
