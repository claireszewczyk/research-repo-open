"""Hierarchical bootstrap (test persons x training draws), tests, Holm, kill tests, verdict inputs, plot."""
import glob, json, os
import numpy as np
import analyze as A

B_BOOT = 200 if A.DRY else 2000
CONTRASTS = {  # name: (arm A, arm B)
    "H1_UBMb+HANDz_vs_HANDz": ("UBM-b+HANDz", "HANDz"),
    "H5_UBMb+HANDz_vs_PERMb+HANDz": ("UBM-b+HANDz", "PERM-b+HANDz"),
    "H6_UBMb+HANDz_vs_RF-HANDz": ("UBM-b+HANDz", "RF-HANDz"),
    "K1_PERMb+HANDz_vs_HANDz": ("PERM-b+HANDz", "HANDz"),
    "K2_RF-HANDz_vs_HANDz": ("RF-HANDz", "HANDz"),
    "S3_UBMs+HANDz_vs_HANDz": ("UBM-s+HANDz", "HANDz"),
    "S3_PERMs+HANDz_vs_HANDz": ("PERM-s+HANDz", "HANDz"),
    "S3_UBMs+HANDz_vs_PERMs+HANDz": ("UBM-s+HANDz", "PERM-s+HANDz"),
    "S4_UBMb_vs_PERMb": ("UBM-b", "PERM-b"),
    "S4_UBMs_vs_PERMs": ("UBM-s", "PERM-s"),
    "S4_UBMb_vs_HANDz": ("UBM-b", "HANDz"),
    "S4_HANDz_vs_HAND": ("HANDz", "HAND"),
    "X_HAND+UBMb_vs_HAND": ("HAND+UBM-b", "HAND"),
    "X_UBMzb+HANDz_vs_HANDz": ("UBMz-b+HANDz", "HANDz"),
    "D4_PERMzb+HANDz_vs_HANDz": ("PERMz-b+HANDz", "HANDz"),
    "D4_UBMzb+HANDz_vs_PERMzb+HANDz": ("UBMz-b+HANDz", "PERMz-b+HANDz"),
    "D4_UBMzb_vs_PERMzb": ("UBMz-b", "PERMz-b"),
    "D4_UBMzb_vs_UBMb": ("UBMz-b", "UBM-b"),
}


def holm(p):
    p = np.asarray(p, float); o = np.argsort(p); adj = np.empty_like(p); run = 0
    for r, i in enumerate(o):
        run = max(run, (len(p) - r) * p[i]); adj[i] = min(1.0, run)
    return adj


def weighted_auc(y, s, W):
    """y (n,), s (n,), W (B, n) nonneg weights -> (B,) AUC (ties broken by order; scores are continuous)."""
    o = np.argsort(s, kind="mergesort")
    ys, Wo = y[o], W[:, o]
    neg = Wo * (ys == 0); pos = Wo * (ys == 1)
    cumneg = np.cumsum(neg, 1) - neg
    return (pos * cumneg).sum(1) / (pos.sum(1) * neg.sum(1))


def task_boot(task, rng):
    Bk, y, g, units, test, pool, draws = A.task_data(task)
    te = np.isin(g, test)
    gte, yte = g[te], y[te]
    pidx = np.searchsorted(test, gte)
    Wp = np.stack([np.bincount(rng.integers(0, len(test), len(test)), minlength=len(test)) for _ in range(B_BOOT)]).astype(np.float64)
    didx = {str(N): rng.integers(0, A.NDRAW[N], (B_BOOT, A.NDRAW[N])) for N in A.NS}
    out = {}
    for f in sorted(glob.glob(f"{A.RES}/fits/{task}__*.npz")):
        arm, C = os.path.basename(f)[:-4].split("__")[1:]
        d = np.load(f)
        res = {}
        for N in A.NS:
            P = d[str(N)]
            if task == "sleep":
                pt = A.kappa_from_conf(P.sum(1)); ba = A.balacc_from_conf(P.sum(1))
                flat = P.reshape(len(P), len(test), -1).astype(np.float64)
                M = np.stack([A.kappa_from_conf((Wp @ flat[k]).reshape(B_BOOT, 5, 5)) for k in range(len(P))], 1)
            else:
                pt = np.array([A.auc(yte, p) for p in P]); ba = None
                Ww = Wp[:, pidx]
                M = np.stack([weighted_auc(yte, p, Ww) for p in P], 1)
            boot = np.take_along_axis(M, didx[str(N)], 1).mean(1)
            res[str(N)] = dict(per_draw=pt.tolist(), mean=float(pt.mean()), sd=float(pt.std(ddof=1)) if len(pt) > 1 else 0.0,
                               boot=boot, balacc=None if ba is None else float(ba.mean()))
        out[(arm, C)] = res
    return out


def main(RES, DRY):
    rng = np.random.default_rng(12345)
    allb = {t: task_boot(t, rng) for t in A.TASKS}
    C0 = f"C{A.C0}"
    rows, aul = [], {}
    for t in A.TASKS:
        for (arm, C), res in allb[t].items():
            for N in A.NS:
                r = res[str(N)]
                lo, hi = np.percentile(r["boot"], [2.5, 97.5])
                rows.append(dict(task=t, arm=arm, C=C, N=str(N), n_draws=len(r["per_draw"]), mean=r["mean"], sd_draws=r["sd"],
                                 ci_lo=lo, ci_hi=hi, sleep_balacc=r["balacc"]))
            pt = A.aulc(res["1"]["mean"], res["2"]["mean"], res["4"]["mean"])
            bt = A.aulc(res["1"]["boot"], res["2"]["boot"], res["4"]["boot"])
            aul[(t, arm, C)] = (pt, bt, res["all"]["mean"], res["all"]["boot"])
    import pandas as pd
    pd.DataFrame(rows).to_csv(f"{RES}/curves.csv", index=False)
    with open(f"{RES}/per_draw_scores.csv", "w") as fh:
        fh.write("task,arm,C,N,draw,score\n")
        for t in A.TASKS:
            for (arm, C), res in allb[t].items():
                for N in A.NS:
                    for i, s in enumerate(res[str(N)]["per_draw"]):
                        fh.write(f"{t},{arm},{C},{N},{i},{s:.6f}\n")
    ar = []
    for (t, arm, C), (pt, bt, pa, ba) in aul.items():
        lo, hi = np.percentile(bt, [2.5, 97.5])
        ar.append(dict(task=t, arm=arm, C=C, aulc_small=pt, ci_lo=lo, ci_hi=hi, score_all=pa))
    pd.DataFrame(ar).to_csv(f"{RES}/aulc.csv", index=False)

    def contrast(a, b, C=C0, tasks=A.TASKS, which="small"):
        k = 0 if which == "small" else 2
        per = {t: (aul[(t, a, C)][k] - aul[(t, b, C)][k], aul[(t, a, C)][k + 1] - aul[(t, b, C)][k + 1]) for t in tasks}
        pooled_pt = float(np.mean([per[t][0] for t in tasks])); pooled_bt = np.mean([per[t][1] for t in tasks], 0)
        def summ(pt, bt):
            lo, hi = np.percentile(bt, [2.5, 97.5])
            return dict(delta=float(pt), ci95=[float(lo), float(hi)], p_one_sided=float((1 + (bt <= 0).sum()) / (len(bt) + 1)))
        return dict(pooled=summ(pooled_pt, pooled_bt), **{t: summ(*per[t]) for t in tasks}), pooled_bt, per

    tests = {}
    for name, (a, b) in CONTRASTS.items():
        tests[name] = contrast(a, b)[0]
        tests[name]["at_N_all"] = contrast(a, b, which="all")[0]
    # confirmatory family
    fam = [("H1", tests["H1_UBMb+HANDz_vs_HANDz"]["pooled"]["p_one_sided"]),
           ("H2_sleep", tests["H1_UBMb+HANDz_vs_HANDz"]["sleep"]["p_one_sided"]),
           ("H3_eoec", tests["H1_UBMb+HANDz_vs_HANDz"]["eoec"]["p_one_sided"]),
           ("H4_mi", tests["H1_UBMb+HANDz_vs_HANDz"]["mi"]["p_one_sided"]),
           ("H5", tests["H5_UBMb+HANDz_vs_PERMb+HANDz"]["pooled"]["p_one_sided"]),
           ("H6", tests["H6_UBMb+HANDz_vs_RF-HANDz"]["pooled"]["p_one_sided"])]
    adj = holm([p for _, p in fam])
    family = {n: dict(p=p, p_holm=float(q)) for (n, p), q in zip(fam, adj)}
    # S1 shape
    _, bt_small, per_small = contrast("UBM-b+HANDz", "HANDz")
    _, bt_all, per_all = contrast("UBM-b+HANDz", "HANDz", which="all")
    d_small = tests["H1_UBMb+HANDz_vs_HANDz"]["pooled"]["delta"]; d_all = tests["H1_UBMb+HANDz_vs_HANDz"]["at_N_all"]["pooled"]["delta"]
    s1 = dict(delta_small_minus_all=d_small - d_all, ci95=[float(x) for x in np.percentile(bt_small - bt_all, [2.5, 97.5])],
              p_one_sided=float((1 + ((bt_small - bt_all) <= 0).sum()) / (B_BOOT + 1)))
    # S2 catch-up N
    catch = {}
    for t in A.TASKS:
        dN = {N: allb[t][("UBM-b+HANDz", C0)][str(N)]["mean"] - allb[t][("HANDz", C0)][str(N)]["mean"] for N in A.NS}
        cu = "> all"
        for i, N in enumerate(A.NS):
            if all(dN[M] <= 0.005 for M in A.NS[i:]):
                cu = str(N); break
        catch[t] = dict(catch_up_N=cu, delta_by_N={str(k): float(v) for k, v in dN.items()})
    # kills
    h1 = d_small
    k1 = tests["K1_PERMb+HANDz_vs_HANDz"]["pooled"]["delta"]; k2 = tests["K2_RF-HANDz_vs_HANDz"]["pooled"]["delta"]
    loto = {f"drop_{t}": float(np.mean([per_small[u][0] for u in A.TASKS if u != t])) for t in A.TASKS}
    kills = dict(
        K1=dict(perm_gain=k1, share_of_H1=k1 / h1 if h1 else None, H5_p_holm=family["H5"]["p_holm"],
                fires=bool((h1 > 0 and k1 >= 0.5 * h1) or family["H5"]["p_holm"] >= 0.05)),
        K2=dict(rf_gain=k2, share_of_H1=k2 / h1 if h1 else None, H6_p_holm=family["H6"]["p_holm"],
                fires=bool((h1 > 0 and k2 >= 0.5 * h1) or family["H6"]["p_holm"] >= 0.05)),
        K3=dict(leave_one_task_out=loto, fires=bool(min(loto.values()) <= 0)))
    # C sensitivity
    sens = {}
    for C in A.SENS_C:
        cc = f"C{C}"
        sens[cc] = {nm: contrast(a, b, C=cc)[0]["pooled"] for nm, (a, b) in
                    [("UBMb+HANDz_vs_HANDz", ("UBM-b+HANDz", "HANDz")), ("PERMb+HANDz_vs_HANDz", ("PERM-b+HANDz", "HANDz")),
                     ("RF-HANDz_vs_HANDz", ("RF-HANDz", "HANDz"))]}
    # null
    nl = {}
    for f in glob.glob(f"{RES}/null/*_rep*.json"):
        j = json.load(open(f)); nl.setdefault(j["rep"], {})[j["task"]] = j["delta"]
    nulls = [dict(pooled=float(np.mean([v[t] for t in A.TASKS])), **v) for r, v in sorted(nl.items()) if len(v) == len(A.TASKS)]
    null = None
    if nulls:
        obs20 = {}
        for t in A.TASKS:
            a = {}
            for arm in ("HANDz", "UBM-b+HANDz"):
                r = allb[t][(arm, C0)]
                a[arm] = A.aulc(*[np.mean(r[str(N)]["per_draw"][:20]) for N in (1, 2, 4)])
            obs20[t] = a["UBM-b+HANDz"] - a["HANDz"]
        o = float(np.mean(list(obs20.values())))
        nv = np.array([n["pooled"] for n in nulls])
        null = dict(n=len(nv), observed_pooled_first20=o, observed_by_task=obs20, null_mean=float(nv.mean()),
                    null_p95=float(np.percentile(nv, 95)), p=float((1 + (nv >= o).sum()) / (len(nv) + 1)))
    # verdict (mechanical)
    h1p = family["H1"]["p_holm"]
    null_ok = null is not None and null["p"] < 0.05
    if h1p >= 0.05 or not null_ok or h1 < 0.010:
        verdict = "NULL"
    elif kills["K1"]["fires"] or kills["K2"]["fires"] or kills["K3"]["fires"]:
        verdict = "KILLED"
    else:
        n_task = sum(family[k]["p_holm"] < 0.05 for k in ("H2_sleep", "H3_eoec", "H4_mi"))
        sign_ok = all(np.sign(sens[c]["UBMb+HANDz_vs_HANDz"]["delta"]) == np.sign(h1) for c in sens)
        strong = h1 >= 0.020 and n_task >= 2 and s1["ci95"][0] > 0 and sign_ok
        verdict = "STRONG" if strong else "WEAK"
    summary = dict(dry=DRY, n_persons={t: len(A.task_data(t)[3]) for t in A.TASKS},
                   n_test={t: len(A.task_data(t)[4]) for t in A.TASKS}, n_pool={t: len(A.task_data(t)[5]) for t in A.TASKS},
                   n_windows={t: int(len(A.task_data(t)[1])) for t in A.TASKS},
                   family=family, primary=tests["H1_UBMb+HANDz_vs_HANDz"], S1_shape=s1, S2_catch_up=catch, kills=kills,
                   C_sensitivity=sens, shuffled_label_null=null, mechanical_verdict=verdict)
    json.dump(summary, open(f"{RES}/summary.json", "w"), indent=1)
    json.dump(tests, open(f"{RES}/all_contrasts.json", "w"), indent=1)
    plot(allb, RES)
    print(json.dumps(dict(verdict=verdict, family=family, S1=s1, kills=kills, null=null), indent=1))


def plot(allb, RES):
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    C0 = f"C{A.C0}"
    show = [("HANDz", "#257de0", "-"), ("UBM-b+HANDz (primary)", "#f47230", "-"), ("PERM-b+HANDz", "#00b894", "--"),
            ("RF-HANDz", "#f2a600", ":"), ("UBMz-b+HANDz (exploratory)", "#ee7fac", "-."), ("PERMz-b+HANDz (post hoc)", "#008a17", "-.")]
    names = dict(sleep="Sleep staging (kappa)", eoec="Eyes open vs closed (AUC)", mi="Motor imagery L/R (AUC)")
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.6))
    for ax, t in zip(axes, A.TASKS):
        npool = len(A.task_data(t)[5])
        xs = [1, 2, 4, 8, 16, npool]
        for arm, col, ls in show:
            r = allb[t].get((arm.split(" (")[0], C0))
            if r is None:
                continue
            m = [r[str(N)]["mean"] for N in A.NS]
            lo = [np.percentile(r[str(N)]["boot"], 2.5) for N in A.NS]; hi = [np.percentile(r[str(N)]["boot"], 97.5) for N in A.NS]
            ax.plot(xs, m, ls, color=col, marker="o", ms=5.5, lw=2, label=arm)
            ax.fill_between(xs, lo, hi, color=col, alpha=0.12, lw=0)
        ax.set_xscale("log", base=2); ax.set_xticks(xs); ax.set_xticklabels([str(x) for x in xs[:-1]] + [f"all\n({npool})"])
        ax.axvspan(0.9, 4.4, color="#edf2f7", zorder=0)
        ax.set_title(names[t], fontsize=11); ax.set_xlabel("labelled training people (N)"); ax.grid(alpha=0.25, lw=0.6); [sp.set_visible(False) for k, sp in ax.spines.items() if k in ("top", "right")]
    axes[0].set_ylabel("held-out score (mean over draws, 95% CI)")
    axes[0].legend(fontsize=8, loc="lower right")
    fig.suptitle("W4 label efficiency: learning curves on fixed held-out people (shaded band = N ≤ 4, the primary area)", fontsize=11)
    fig.tight_layout(); fig.savefig(f"{RES}/learning_curves.png", dpi=200); plt.close(fig)
