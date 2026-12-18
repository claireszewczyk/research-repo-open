"""W6 statistics: arm selection, primary contrasts, Holm, PERM, null, kill tests.
python summarize.py select          -> results/selection.json (uses odd ds004362 subjects only)
python summarize.py primary         -> results/primary.json + tables
"""
import glob
import json
import re
import sys

import numpy as np
import pandas as pd

W6 = "DATA_DIR/w6"
PRIMARY_K = [2, 5, 10]
CONF = ["ds004362", "ds007221", "ds006593"]
HAND = {"mi": ["csp", "fbcsp", "ts", "mdm", "cspz", "fbcspz", "tsz", "mdmz"], "erp": ["xdts", "wm", "xdtsz", "wmz"]}


def kind(ds):
    return "erp" if ds == "ds006593" else "mi"


def subnum(s):
    return int(re.sub(r"\D", "", s))


def load(mode, ds, tag=""):
    fs = glob.glob(f"{W6}/results/raw/{mode}{tag}/{ds}/*.csv")
    if mode == "main" and not tag:
        fs += glob.glob(f"{W6}/results/raw/main_combo/{ds}/*.csv")
    return pd.concat([pd.read_csv(f) for f in fs]) if fs else pd.DataFrame()


def conf_subset(df, ds):
    if ds == "ds004362":
        return df[df["sub"].map(subnum) % 2 == 0]
    return df


def per_sub_k(df):
    return df.groupby(["sub", "arm", "k"]).bacc.mean().unstack(["arm", "k"])


def signflip(g, n=10000, seed=0):
    g = np.asarray(g, float)
    rng = np.random.default_rng(seed)
    s = rng.choice([-1, 1], size=(n, len(g)))
    null = (s * g).mean(1)
    return float((np.sum(null >= g.mean()) + 1) / (n + 1))


def holm(ps):
    ps = np.asarray(ps)
    o = np.argsort(ps)
    adj = np.empty_like(ps)
    run = 0
    for i, j in enumerate(o):
        run = max(run, (len(ps) - i) * ps[j])
        adj[j] = min(1.0, run)
    return adj


def select():
    df = load("main", "ds004362")
    df = df[df["sub"].map(subnum) % 2 == 1]
    ubm = df[df.arm.str.match(r"^(small|base)_")]
    sc = ubm[ubm.k.isin(PRIMARY_K)].groupby(["arm", "sub"]).bacc.mean().groupby("arm").mean().sort_values()
    best = sc.index[-1]
    hand_feat = df[df.arm.isin(HAND["mi"])]
    hs = hand_feat[hand_feat.k.isin(PRIMARY_K)].groupby(["arm", "sub"]).bacc.mean().groupby("arm").mean()
    out = {"selected_ubm_arm": best, "ubm_scores_odd": sc.round(4).to_dict(), "hand_scores_odd": hs.round(4).to_dict(),
           "n_odd_subjects": int(df["sub"].nunique())}
    json.dump(out, open(f"{W6}/results/selection.json", "w"), indent=1)
    print(json.dumps(out, indent=1))


def gains(P, arm, best_hand, ks=PRIMARY_K):
    cols = [(arm, k) for k in ks]
    hc = [(best_hand[k], k) for k in ks]
    a = P[cols].values.astype(float)
    h = P[hc].values.astype(float)
    ok = ~np.isnan(a).any(1) & ~np.isnan(h).any(1)
    return pd.Series((a - h)[ok].mean(1), index=P.index[ok])


def primary():
    sel = json.load(open(f"{W6}/results/selection.json"))["selected_ubm_arm"]
    res = {"selected": sel, "datasets": {}}
    tests = []
    for ds in CONF:
        df = conf_subset(load("main", ds), ds)
        if df.empty:
            continue
        P = per_sub_k(df)
        means = df.groupby(["arm", "k"]).bacc.mean().unstack()
        ks = sorted(df.k.unique())
        best_hand = {int(k): means.loc[HAND[kind(ds)], k].idxmax() for k in ks}
        r = {"n_sub": int(P.shape[0]), "best_hand_per_k": best_hand,
             "mean_bacc": {a: {int(k): v for k, v in d.items()} for a, d in means.round(4).to_dict(orient="index").items()}}
        for name, arm in (("A", sel), ("B", "combo:" + sel)):
            if (arm, 2) not in P.columns or ("perm:" + arm, 2) not in P.columns:
                continue
            g = gains(P, arm, best_hand)
            permarm = "perm:" + arm
            gp = (P[[(arm, k) for k in PRIMARY_K]].values.mean(1) - P[[(permarm, k) for k in PRIMARY_K]].values.mean(1))
            gp = gp[~np.isnan(gp)]
            top3 = g.sort_values().iloc[:-3]
            r[name] = {"arm": arm, "gain": float(g.mean()), "gain_ci95": [float(np.percentile(
                [np.random.default_rng(i).choice(g.values, len(g)).mean() for i in range(2000)], q)) for q in (2.5, 97.5)],
                "p_one_sided": signflip(g.values), "frac_pos": float((g > 0).mean()),
                "vs_perm": float(gp.mean()), "vs_perm_p": signflip(gp),
                "drop_top3_gain": float(top3.mean()), "per_k_gain": {int(k): float(gains(P, arm, best_hand, [k]).mean())
                                                                    for k in ks},
                "per_sub_gain": g.round(4).to_dict()}
            tests.append((ds, name, r[name]["p_one_sided"]))
        res["datasets"][ds] = r
    adj = holm([t[2] for t in tests])
    for (ds, name, p), pa in zip(tests, adj):
        r = res["datasets"][ds][name]
        r["p_holm"] = float(pa)
        r["pass"] = bool(r["gain"] >= 0.03 and pa < 0.05 and r["vs_perm"] > 0 and r["vs_perm_p"] < 0.05)
    json.dump(res, open(f"{W6}/results/primary.json", "w"), indent=1, default=str)
    for ds, r in res["datasets"].items():
        for name in ("A", "B"):
            if name not in r:
                continue
            x = r[name]
            print(ds, name, x["arm"], "gain %.4f [%.4f,%.4f] p=%.4g holm=%.4g frac+=%.2f vsPERM %.4f p=%.3g drop3 %.4f pass=%s"
                  % (x["gain"], *x["gain_ci95"], x["p_one_sided"], x["p_holm"], x["frac_pos"], x["vs_perm"],
                     x["vs_perm_p"], x["drop_top3_gain"], x["pass"]))
    return res


def _bh(df, ds, ks):
    m = df.groupby(["arm", "k"]).bacc.mean().unstack()
    hands = [a for a in HAND[kind(ds)] if a in m.index]
    return {int(k): m.loc[hands, k].idxmax() for k in ks if k in m.columns}


def extras():
    """Secondary / kill / null / twin / warm summaries -> results/extras.json"""
    sel = json.load(open(f"{W6}/results/selection.json"))["selected_ubm_arm"]
    out = {}
    for ds in CONF:
        r = {}
        main = conf_subset(load("main", ds), ds)
        if main.empty:
            continue
        P = per_sub_k(main)
        ks_all = sorted(main.k.unique())
        bh = _bh(main, ds, ks_all)
        g_obs = gains(P, sel, bh)
        # null: shuffled labels, >=200 reps; distribution of the subject-mean primary score
        nul = conf_subset(load("null", ds), ds)
        if not nul.empty:
            nr = {}
            pk = nul[nul.k.isin(PRIMARY_K)]
            per_rep = pk.groupby(["arm", "draw", "sub"]).bacc.mean().groupby(["arm", "draw"]).mean()
            for arm in per_rep.index.get_level_values(0).unique():
                dist = per_rep.loc[arm].values
                obs = main[(main.arm == arm) & main.k.isin(PRIMARY_K)].groupby("sub").bacc.mean().mean()
                nr[arm] = {"obs": float(obs), "null_mean": float(dist.mean()), "null_95": float(np.percentile(dist, 95)),
                           "p": float((np.sum(dist >= obs) + 1) / (len(dist) + 1)), "reps": int(len(dist))}
            # null of the gain: selected arm minus best HAND (per-k choice made inside each null rep)
            gd = []
            for rep, d in pk.groupby("draw"):
                b = _bh(d, ds, PRIMARY_K)
                if len(b) < len(PRIMARY_K):
                    continue
                Pn = per_sub_k(d)
                try:
                    gd.append(float(gains(Pn, sel, b).mean()))
                except KeyError:
                    pass
            if gd:
                nr["gain_null"] = {"obs": float(g_obs.mean()), "null_95": float(np.percentile(gd, 95)),
                                   "p": float((np.sum(np.array(gd) >= g_obs.mean()) + 1) / (len(gd) + 1)), "reps": len(gd)}
            r["null"] = nr
        # kill: frontal/temporal channels removed
        kl = conf_subset(load("kill", ds), ds)
        if not kl.empty:
            Pk = per_sub_k(kl)
            bk = _bh(kl, ds, PRIMARY_K)
            gk = gains(Pk, sel, bk)
            r["kill"] = {"gain_full": float(g_obs.mean()), "gain_kill": float(gk.mean()), "p_kill": signflip(gk.values),
                         "best_hand_kill": bk,
                         "mean_bacc": {a: float(kl[(kl.arm == a) & kl.k.isin(PRIMARY_K)].groupby("sub").bacc.mean().mean())
                                       for a in kl.arm.unique()}}
            if "combo:" + sel in kl.arm.unique():
                r["kill"]["gain_kill_B"] = float(gains(Pk, "combo:" + sel, bk).mean())
        # random (interleaved) split vs early->late: drift
        rd = conf_subset(load("random", ds), ds)
        if not rd.empty:
            Pr = per_sub_k(rd)
            kr = sorted(rd.k.unique())
            br = _bh(rd, ds, kr)
            gr = gains(Pr, sel, br, kr)
            ge = gains(P, sel, bh, kr)
            r["random_split"] = {"k": [int(k) for k in kr], "gain_random": float(gr.mean()), "gain_early_same_k": float(ge.mean()),
                                 "mean_bacc_random": {a: float(rd[rd.arm == a].bacc.mean()) for a in rd.arm.unique()},
                                 "mean_bacc_early": {a: float(main[(main.arm == a) & main.k.isin(kr)].bacc.mean())
                                                     for a in rd.arm.unique() if a in main.arm.unique()}}
        # k=20 and performers
        if 20 in ks_all:
            g20 = gains(P, sel, bh, [20])
            r["k20"] = {"gain_A": float(g20.mean()), "p": signflip(g20.values), "best_hand": bh[20],
                        "best_hand_bacc": float(P[(bh[20], 20)].mean()), "ubm_bacc": float(P[(sel, 20)].mean())}
        hk = max(k for k in ks_all if k <= 10)
        perf = P[(bh[hk], hk)] >= 0.6
        gp = g_obs[g_obs.index.isin(P.index[perf])]
        r["performers"] = {"criterion": f"best HAND at k={hk} >= 0.60", "n": int(perf.sum()),
                           "gain_A": float(gp.mean()) if len(gp) else None,
                           "p": signflip(gp.values) if len(gp) > 1 else None}
        # sanity gates (premortem)
        if ds == "ds007221":
            r["sanity_gate"] = {"best_hand_k20": float(P[(bh[20], 20)].mean()), "threshold": 0.65}
        if ds == "ds006593" and ("xdts", 20) in P.columns:
            r["sanity_gate"] = {"xdts_k20": float(P[("xdts", 20)].mean()), "threshold": 0.70}
        # boring twin (ds007221 EOG/EMG)
        tw = load("twin", ds)
        if not tw.empty:
            tb = tw.groupby(["k"]).bacc.mean()
            r["twin"] = {"eog_emg_bacc": {int(k): float(v) for k, v in tb.items()}}
            t20 = tw[tw.k == tw.k.max()].groupby("sub").bacc.mean()
            j = pd.concat([t20, g_obs], axis=1, join="inner")
            if len(j) > 3:
                r["twin"]["corr_twinBA_vs_ubm_gain"] = float(np.corrcoef(j.iloc[:, 0], j.iloc[:, 1])[0, 1])
        # warm start
        wf = f"{W6}/results/raw/warm/{ds}.csv"
        import os
        if os.path.exists(wf):
            w = pd.read_csv(wf)
            w = conf_subset(w, ds)
            wm = w.groupby(["arm", "k"]).bacc.mean().unstack()
            Pw = w.groupby(["sub", "arm", "k"]).bacc.mean().unstack(["arm", "k"])
            wk = [k for k in PRIMARY_K if k in wm.columns]
            gw = (Pw[[(sel, k) for k in wk]].values.mean(1) - Pw[[("hand", k) for k in wk]].values.mean(1))
            r["warm"] = {"mean_bacc": {a: {int(k): float(v) for k, v in d.items()} for a, d in wm.round(4).to_dict(orient="index").items()},
                         "gain_vs_hand_primary_k": float(np.nanmean(gw)), "p": signflip(gw[~np.isnan(gw)]),
                         "n_sub": int(Pw.shape[0])}
            if ("combo:" + sel, 2) in Pw.columns:
                gb = (Pw[[("combo:" + sel, k) for k in wk]].values.mean(1) - Pw[[("hand", k) for k in wk]].values.mean(1))
                r["warm"]["gain_B_vs_hand"] = float(np.nanmean(gb)); r["warm"]["p_B"] = signflip(gb[~np.isnan(gb)])
        out[ds] = r
    json.dump(out, open(f"{W6}/results/extras.json", "w"), indent=1, default=str)
    print(json.dumps(out, indent=1, default=str)[:6000])


if __name__ == "__main__":
    {"select": select, "primary": primary, "extras": extras}[sys.argv[1]]()
