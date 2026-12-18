"""Group statistics and verdict per the pre-registration. usage: stats.py  -> results/summary.json, results/tables.md"""
import os, sys, json, glob
import numpy as np
from scipy import stats
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tcommon as T

RES = os.environ.get("THINGS_RES", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results"))
CH = 0.025
UBM_ARMS = [f"UBM-{s}-real:{v}" for s in ("small", "base") for v in ("tm", "pt", "reg")]


def load(tag="main"):
    d = {}
    for f in sorted(glob.glob(f"{RES}/per_subject/sub-*_{tag}.json")):
        d[os.path.basename(f)[4:6]] = json.load(open(f))
    return d


def holm(p):
    p = np.asarray(p, float); o = np.argsort(p); adj = np.empty_like(p); run = 0
    for r, i in enumerate(o):
        run = max(run, (len(p) - r) * p[i]); adj[i] = min(1, run)
    return adj


def col(d, subs, arm, key="avg_top5_N200"):
    return np.array([d[s][arm][key] for s in subs])


def select_arm(d):
    sc = {a: np.mean(col(d, T.HALF_A, a, "val_top5_N200")) for a in UBM_ARMS}
    best = max(sc.values())
    tied = [a for a in UBM_ARMS if sc[a] >= best - 0.002]
    nf = {a: d[T.HALF_A[0]][a]["n_feat"] for a in tied}
    tied.sort(key=lambda a: (0 if "base" in a else 1, nf[a]))
    return tied[0], sc


def main():
    d = load()
    out = {"subjects": sorted(d)}
    ustar, sel = select_arm(d)
    pstar = ustar.replace("-real", "-perm")
    out["selection_val_top5"] = sel; out["UBM*"] = ustar; out["PERM*"] = pstar
    arms = sorted({a for s in d for a in d[s]})
    keys = ["avg_top5_N200", "avg_top1_N200", "avg_top5_N50", "st_top5_N200", "st_top1_N200", "st_top5_N50",
            "shift-1_st_top5_N200", "shift+1_st_top5_N200", "shift-1_avg_top5_N200", "shift+1_avg_top5_N200", "val_top5_N200"]
    tab = {}
    for h, subs in (("A", T.HALF_A), ("B", T.HALF_B)):
        subs = [s for s in subs if s in d]
        tab[h] = {a: {k: float(np.mean(col(d, subs, a, k))) for k in keys if all(a in d[s] and k in d[s][a] for s in subs)}
                  for a in arms if all(a in d[s] for s in subs)}
    out["means"] = tab
    pv, names, prim = [], [], {}
    for h, subs in (("A", T.HALF_A), ("B", T.HALF_B)):
        subs = [s for s in subs if s in d]
        u, hd, pm = col(d, subs, ustar), col(d, subs, "HAND32"), col(d, subs, pstar)
        dlt = u - hd
        r = {"n": len(subs), "UBM*": u.mean(), "HAND32": hd.mean(), "PERM*": pm.mean(), "delta": dlt.mean(),
             "delta_sd": dlt.std(ddof=1), "n_ubm_gt_hand": int((dlt > 0).sum()), "ubm_minus_perm": (u - pm).mean()}
        p1 = stats.ttest_1samp(dlt, 0, alternative="greater").pvalue
        p2 = stats.ttest_rel(u, pm, alternative="greater").pvalue
        p4 = stats.ttest_1samp(u, CH, alternative="greater").pvalue
        if all("null_avg_top5_N200" in d[s][ustar] for s in subs):
            nm = np.mean([d[s][ustar]["null_avg_top5_N200"] for s in subs], 0)
            p3 = (1 + (nm >= u.mean()).sum()) / (1 + len(nm))
            r["null_mean"], r["null_95"] = float(nm.mean()), float(np.percentile(nm, 95))
            for a in ("HAND32", pstar):
                if all("null_avg_top5_N200" in d[s][a] for s in subs):
                    na = np.mean([d[s][a]["null_avg_top5_N200"] for s in subs], 0)
                    r[f"null_p_{a}"] = (1 + (na >= col(d, subs, a).mean()).sum()) / (1 + len(na))
        else:
            p3 = np.nan
        # K4 leave-two-out
        r["K4_delta_drop_top2"] = float(np.sort(dlt)[:-2].mean())
        r["hand_vs_chance_p"] = float(stats.ttest_1samp(hd, CH, alternative="greater").pvalue)
        r["per_subject_delta"] = dict(zip(subs, dlt.round(4).tolist()))
        prim[h] = {k: (float(v) if isinstance(v, (float, np.floating, int, np.integer)) else v) for k, v in r.items()}
        pv += [p1, p2, p3, p4]; names += [f"{h}:P1_UBM>HAND", f"{h}:P2_UBM>PERM", f"{h}:P3_UBM>null", f"{h}:P4_UBM>chance"]
    pv = np.array(pv, float)
    adj = holm(np.nan_to_num(pv, nan=1.0))
    out["primary"] = prim
    out["pvalues"] = {n: {"raw": float(p), "holm": float(a)} for n, p, a in zip(names, pv, adj)}
    passed = {n: out["pvalues"][n]["holm"] < 0.05 for n in names}
    margin = {h: prim[h]["delta"] >= 0.02 for h in ("A", "B")}
    p1h = {h: passed[f"{h}:P1_UBM>HAND"] and margin[h] for h in ("A", "B")}
    p1raw = {h: passed[f"{h}:P1_UBM>HAND"] for h in ("A", "B")}
    rest = all(passed[f"{h}:{t}"] for h in ("A", "B") for t in ("P2_UBM>PERM", "P3_UBM>null", "P4_UBM>chance"))
    if all(passed.values()) and all(margin.values()):
        mech = "STRONG"
    elif rest and (any(p1h.values()) or all(p1raw.values())):
        mech = "WEAK"
    else:
        mech = "NULL"
    out["mechanical_call_before_kills"] = mech
    # kills
    k = {}
    k["K1_perm_matches"] = any(prim[h]["ubm_minus_perm"] < 0.01 for h in ("A", "B"))
    k["K4_few_subjects"] = any(prim[h]["K4_delta_drop_top2"] <= 0 for h in ("A", "B"))
    k["K5_adjacency"] = any(tab[h][ustar].get("shift+1_avg_top5_N200", 0) >= tab[h][ustar]["avg_top5_N200"] or
                            tab[h][ustar].get("shift-1_avg_top5_N200", 0) >= tab[h][ustar]["avg_top5_N200"] for h in ("A", "B"))
    out["kills"] = k
    json.dump(out, open(f"{RES}/summary.json", "w"), indent=1, default=float)
    # markdown tables
    L = [f"# Results tables\n\nUBM* = {ustar}, PERM* = {pstar}. Primary metric: avg_top5_N200 (chance 0.025).\n"]
    for h in ("A", "B"):
        L.append(f"\n## Half {h} (n={prim[h]['n']}): group means\n\n| arm | avg top5 N200 | avg top1 N200 | avg top5 N50 | single-trial top5 N200 | shift-1 st | shift+1 st | shift-1 avg | shift+1 avg | inner-val top5 |\n|---|---|---|---|---|---|---|---|---|---|")
        for a, v in sorted(tab[h].items(), key=lambda x: -x[1].get("avg_top5_N200", 0)):
            g = lambda kk: f"{v[kk]:.4f}" if kk in v else "-"
            L.append(f"| {a} | {g('avg_top5_N200')} | {g('avg_top1_N200')} | {g('avg_top5_N50')} | {g('st_top5_N200')} | {g('shift-1_st_top5_N200')} | {g('shift+1_st_top5_N200')} | {g('shift-1_avg_top5_N200')} | {g('shift+1_avg_top5_N200')} | {g('val_top5_N200')} |")
    L.append("\n## Primary tests\n\n| test | raw p | Holm p |\n|---|---|---|")
    for n in names:
        L.append(f"| {n} | {out['pvalues'][n]['raw']:.4g} | {out['pvalues'][n]['holm']:.4g} |")
    L.append(f"\nMechanical call before kills: **{mech}**. Kill flags: {k}\n")
    L.append("\n## Arm selection (half A inner-validation top-5, mean)\n\n" + "\n".join(f"- {a}: {v:.4f}" for a, v in sel.items()))
    open(f"{RES}/tables.md", "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
