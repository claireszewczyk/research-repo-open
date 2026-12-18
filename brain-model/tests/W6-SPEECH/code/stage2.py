"""Stage 2: arm selection on validation, primary stats, nulls, kill tests, secondary arms.
usage: stage2.py select            -> results/selection.json
       stage2.py kills A sub-001    -> results/kills_A_sub-001.json (per subject; fresh process)
       stage2.py cross A            -> results/cross_A.json
       stage2.py report             -> results/summary.json + results/*.csv"""
import sys, os, json, glob, numpy as np
from scipy import stats
sys.path.insert(0, os.path.dirname(__file__)); import lib, analyze as A

RES = A.RES; MARGIN = 0.03


def load_stage1(ds):
    subs = A.SUBS_A if ds == "A" else A.SUBS_B
    return {s: json.load(open(f"{RES}/stage1_{ds}_{s}.json")) for s in subs if os.path.exists(f"{RES}/stage1_{ds}_{s}.json")}


def parse(name):
    p = name.split("_")
    return ("hand", p[1]) if p[0] == "hand" else (f"{p[0]}_{p[1]}", p[2], p[3])


def select():
    out = {}
    for ds in ("A", "B"):
        S1 = load_stage1(ds); arms = list(next(iter(S1.values()))["arms"])
        val = {a: float(np.mean([S1[s]["arms"][a]["val"] for s in S1])) for a in arms}
        ubm = [a for a in arms if a.startswith("ubm_")]; hand = [a for a in arms if a.startswith("hand_")]
        bu = max(ubm, key=lambda a: val[a]); bh = max(hand, key=lambda a: val[a])
        out[ds] = dict(best_ubm=bu, best_hand=bh, perm_match=bu.replace("ubm_", "perm_"), val_means=val, n_subjects=len(S1))
    lib.atomic_json(f"{RES}/selection.json", out); print(json.dumps({k: {kk: v[kk] for kk in ("best_ubm", "best_hand", "perm_match", "n_subjects")} for k, v in out.items()}, indent=1))


def kills(ds, sub):
    p = f"{RES}/kills_{ds}_{sub}.json"
    if os.path.exists(p): return
    sel = json.load(open(f"{RES}/selection.json"))[ds]
    bu, bh = parse(sel["best_ubm"]), parse(sel["best_hand"])
    recs, sp = A.load(ds, sub); out = {}
    def run(key, arm, **kw):
        r = A.fit_eval(recs, sp, arm, **kw); r.pop("_score")
        out[key] = r; print(ds, sub, key, round(r["test50"], 3), flush=True)
    for t in ("mel", "env"):
        run(f"ubm_{t}", bu, tkind=t); run(f"hand_{t}", bh, tkind=t)
    run("proxy", ("proxy", "raw")); run("proxy_z", ("proxy", "z"))
    run("ubm_resid", bu, residual_on=("proxy", "z"))
    run("hand_resid", bh, residual_on=("proxy", "z"))
    run("ubm_plus_hand", ("concat", bu, bh))
    run("handfull", ("handfull", bh[1]))
    lib.atomic_json(p, out)


def cross(ds, nfold=5, step=2):
    """Secondary: leave-subjects-out (5 folds), train on other subjects' train(+val) segments (2-s stride)."""
    sel = json.load(open(f"{RES}/selection.json"))[ds]
    subs = A.SUBS_A if ds == "A" else A.SUBS_B
    arms = {k: parse(sel[k]) for k in ("best_ubm", "best_hand", "perm_match")}
    data = {}
    for s in subs:
        recs, sp = A.load(ds, s)
        thin = lambda L: [(i, t[::step]) for i, t in L]
        data[s] = (recs, {"train": thin(sp["train"]), "val": sp["val"], "valtrain": thin(sp["valtrain"]), "test": sp["test"]})
    folds = [subs[i::nfold] for i in range(nfold)]
    part = f"{RES}/cross_{ds}.partial.json"
    res = json.load(open(part)) if os.path.exists(part) else {k: {} for k in arms}
    for k, arm in arms.items():
        for f in folds:
            if all(s in res[k] for s in f): continue
            tr = [s for s in subs if s not in f]
            X = lambda split, ss: np.concatenate([A.feats(data[s][0], data[s][1][split], arm) for s in ss])
            Y = lambda split, ss: np.concatenate([A.target(data[s][0], data[s][1][split], "w2v") for s in ss])
            Xtr, Ytr, Xva, Yva = X("train", tr), Y("train", tr), X("val", tr), Y("val", tr)
            tg = A.Target().fit(Ytr); m = A.Ridge().fit(Xtr, tg(Ytr))
            vs = []
            for a in A.ALPHAS:
                W = m.W(a); sc = []
                for s in tr:  # validation score per training subject, then averaged
                    sc.append(A.topk(A.sim(m.predict(A.feats(data[s][0], data[s][1]["val"], arm), W), tg(A.target(data[s][0], data[s][1]["val"], "w2v")))))
                vs.append(np.mean(sc))
            a = A.ALPHAS[int(np.max(np.flatnonzero(np.array(vs) == max(vs))))]
            X2 = np.concatenate([Xtr, X("valtrain", tr)]); Y2 = np.concatenate([Ytr, Y("valtrain", tr)])
            tg2 = A.Target().fit(Y2); m2 = A.Ridge().fit(X2, tg2(Y2)); W = m2.W(a)
            for s in f:
                S = A.sim(m2.predict(A.feats(data[s][0], data[s][1]["test"], arm), W), tg2(A.target(data[s][0], data[s][1]["test"], "w2v")))
                res[k][s] = A.topk(S)
            print(ds, "cross", k, f, round(float(np.mean([res[k][s] for s in f])), 3), "alpha", a, flush=True)
            lib.atomic_json(part, res); del Xtr, Ytr, Xva, Yva, m, m2, X2, Y2
    lib.atomic_json(f"{RES}/cross_{ds}.json", res)


def ttest_greater(x):
    t = stats.ttest_1samp(x, 0.0, alternative="greater"); return float(t.pvalue)


def signflip(x, reps=200, seed=11):
    rng = np.random.default_rng(seed); obs = x.mean()
    null = np.array([(x * rng.choice([-1, 1], len(x))).mean() for _ in range(reps)])
    return float((1 + (null >= obs).sum()) / (reps + 1))


def holm(ps):
    order = np.argsort(ps); m = len(ps); adj = np.empty(m); run = 0
    for r, i in enumerate(order):
        run = max(run, min(1.0, (m - r) * ps[i])); adj[i] = run
    return adj


def report():
    sel = json.load(open(f"{RES}/selection.json")); summ = {"selection": {d: {k: sel[d][k] for k in ("best_ubm", "best_hand", "perm_match", "n_subjects")} for d in sel}}
    rows = []; prim = {}
    for ds in ("A", "B"):
        S1 = load_stage1(ds); subs = list(S1); s = sel[ds]
        g = lambda arm, key="test50": np.array([S1[x]["arms"][arm][key] for x in subs])
        u, h, pm = g(s["best_ubm"]), g(s["best_hand"]), g(s["perm_match"])
        d_uh, d_up = u - h, u - pm
        # all arms table
        arms = {}
        for a in S1[subs[0]]["arms"]:
            nm = np.mean([S1[x]["arms"][a]["null50"] for x in subs], axis=0)
            obs = g(a).mean()
            arms[a] = dict(val=float(g(a, "val").mean()), test50=float(obs), test50_sd=float(g(a).std(ddof=1)), testfull=float(g(a, "testfull").mean()),
                           test13_top20pct=float(g(a, "test13").mean()), null50_mean=float(nm.mean()), null_p=float((1 + (nm >= obs).sum()) / (len(nm) + 1)),
                           alpha_median=float(np.median(g(a, "alpha"))))
            for x in subs:
                r = S1[x]["arms"][a]; rows.append(dict(ds=ds, subject=x, arm=a, val=r["val"], test50=r["test50"], testfull=r["testfull"], test13=r["test13"], alpha=r["alpha"], n_test=r["n_test"]))
        info = {x: S1[x]["info"] for x in subs}
        P = dict(n=len(subs), best_ubm=float(u.mean()), best_hand=float(h.mean()), perm=float(pm.mean()),
                 diff_ubm_hand=float(d_uh.mean()), diff_ubm_hand_ci95=[float(d_uh.mean() - 1.96 * d_uh.std(ddof=1) / np.sqrt(len(u))), float(d_uh.mean() + 1.96 * d_uh.std(ddof=1) / np.sqrt(len(u)))],
                 diff_ubm_perm=float(d_up.mean()),
                 p_H1=ttest_greater(d_uh - MARGIN), p_H2=ttest_greater(d_up),
                 p_H1_wilcoxon=float(stats.wilcoxon(d_uh - MARGIN, alternative="greater").pvalue), p_H2_wilcoxon=float(stats.wilcoxon(d_up, alternative="greater").pvalue),
                 p_ubm_gt_hand_nomargin=ttest_greater(d_uh), p_signflip_ubm_hand=signflip(d_uh), p_signflip_ubm_perm=signflip(d_up),
                 null_p_best_ubm=arms[s["best_ubm"]]["null_p"], null_p_best_hand=arms[s["best_hand"]]["null_p"],
                 n_pos_ubm_hand=int((d_uh > 0).sum()))
        # kills
        K = {}
        kfiles = {x: f"{RES}/kills_{ds}_{x}.json" for x in subs}
        if all(os.path.exists(f) for f in kfiles.values()):
            KK = {x: json.load(open(kfiles[x])) for x in subs}
            k = lambda key: np.array([KK[x][key]["test50"] for x in subs])
            K["K1_perm"] = dict(diff=float(d_up.mean()), fires=bool(ds == "B" and d_up.mean() < 0.01))
            m_w, m_mel = d_uh.mean(), (k("ubm_mel") - k("hand_mel")).mean()
            K["K2_mel"] = dict(margin_w2v=float(m_w), margin_mel=float(m_mel), ubm_mel=float(k("ubm_mel").mean()), hand_mel=float(k("hand_mel").mean()),
                               ubm_env=float(k("ubm_env").mean()), hand_env=float(k("hand_env").mean()), ubm_w2v=float(u.mean()),
                               fires=bool(m_mel >= m_w and k("ubm_mel").mean() >= u.mean()))
            d13 = g(s["best_ubm"], "test13") - g(s["best_hand"], "test13")
            K["K3_gap10s"] = dict(diff13=float(d13.mean()), main=float(m_w), fires=bool(not (d13.mean() > 0 and d13.mean() >= 0.5 * m_w)))
            keep = np.argsort(d_uh)[:-3]
            K["K4_fewsubj"] = dict(mean_drop_top3=float(d_uh[keep].mean()), frac_pos=float((d_uh > 0).mean()), fires=bool(not (d_uh[keep].mean() > 0 and (d_uh > 0).mean() >= 0.6)))
            pb = np.maximum(k("proxy"), k("proxy_z"))
            gain_res = (k("ubm_resid") - h).mean()
            K["K5_artifact"] = dict(proxy=float(k("proxy").mean()), proxy_z=float(k("proxy_z").mean()), ubm_resid=float(k("ubm_resid").mean()), hand_resid=float(k("hand_resid").mean()),
                                    gain_resid=float(gain_res), fires_a=bool((pb.mean() - 0.2) >= 0.7 * (u.mean() - 0.2)), fires_b=bool(not (gain_res >= 0.5 * m_w)) if m_w > 0 else None)
            P["secondary"] = dict(ubm_plus_hand=float(k("ubm_plus_hand").mean()), handfull=float(k("handfull").mean()),
                                  ubm_plus_hand_minus_hand=float((k("ubm_plus_hand") - h).mean()), p_ubm_plus_hand_gt_hand=ttest_greater(k("ubm_plus_hand") - h),
                                  ubm_minus_handfull=float((u - k("handfull")).mean()))
        if os.path.exists(f"{RES}/cross_{ds}.json"):
            C = json.load(open(f"{RES}/cross_{ds}.json"))
            cu, ch, cp = (np.array([C[k][x] for x in subs]) for k in ("best_ubm", "best_hand", "perm_match"))
            P["cross_subject"] = dict(ubm=float(cu.mean()), hand=float(ch.mean()), perm=float(cp.mean()), diff_ubm_hand=float((cu - ch).mean()),
                                      p_ubm_gt_hand=ttest_greater(cu - ch), p_ubm_gt_perm=ttest_greater(cu - cp))
        prim[ds] = P; summ[ds] = dict(primary=P, kills=K, arms=arms, info=info)
    ps = np.array([prim["A"]["p_H1"], prim["A"]["p_H2"], prim["B"]["p_H1"], prim["B"]["p_H2"]]); adj = holm(ps)
    summ["holm"] = dict(zip(["H1A", "H2A", "H1B", "H2B"], adj.tolist()))
    ok = lambda d: summ["holm"][f"H1{d}"] < 0.05 and summ["holm"][f"H2{d}"] < 0.05 and prim[d]["null_p_best_ubm"] < 0.05
    nomargin = lambda d: prim[d]["p_ubm_gt_hand_nomargin"] < 0.05 and summ["holm"][f"H2{d}"] < 0.05
    anykill = any(v.get("fires") or v.get("fires_a") or v.get("fires_b") for d in ("A", "B") for v in summ[d]["kills"].values())
    if ok("A") and ok("B"): v = "STRONG"
    elif ok("B") or (nomargin("A") and nomargin("B")): v = "WEAK"
    else: v = "NULL"
    if v != "NULL" and anykill: v = "KILLED"
    summ["verdict_mechanical"] = v
    lib.atomic_json(f"{RES}/summary.json", summ)
    import csv
    with open(f"{RES}/per_subject_arms.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    print(json.dumps({"holm": summ["holm"], "A": prim["A"], "B": prim["B"], "verdict": v}, indent=1, default=float))


if __name__ == "__main__":
    c = sys.argv[1]
    if c == "select": select()
    elif c == "kills": kills(sys.argv[2], sys.argv[3])
    elif c == "cross": cross(sys.argv[2], step=int(sys.argv[3]) if len(sys.argv) > 3 else 2)
    elif c == "report": report()
