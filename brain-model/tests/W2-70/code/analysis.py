"""All pre-registered tests for W2 #70. usage: analysis.py [--dry] [--nnull N]
Reads work/{ds003029,ds004100}_feats.npz and work/synth_feats.npz; writes results/*.json, *.tsv."""
import argparse
import json
import os
import sys
import time

import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from scipy import stats
from sklearn.linear_model import RidgeCV
from sklearn.model_selection import GroupKFold
from sklearn.neighbors import NearestNeighbors
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--dry", action="store_true")
ap.add_argument("--nnull", type=int, default=200)
ap.add_argument("--only", default="")
A = ap.parse_args()
RES = f"{lib.W2}/results{'/dry' if A.dry else ''}"
os.makedirs(RES, exist_ok=True)
GRID = (1e-3, 1e-2, 1e-1, 1, 10, 100)
CHAOS = ["lorenz", "rossler", "logistic"]
OTHER = ["pi", "prng", "pink"]
PRED_UBM = ["lorenz", "rossler", "logistic", "pink", "prng", "pi"]
PRED_HAND = ["rossler", "lorenz", "pink", "logistic", "prng", "pi"]
MODELS = ["ubm", "perm0", "perm1", "perm2", "hand", "ubm+hand"]


def jdump(obj, name):
    tmp = f"{RES}/{name}.tmp"
    json.dump(obj, open(tmp, "w"), indent=1, default=lambda o: o.tolist() if hasattr(o, "tolist") else float(o))
    os.replace(tmp, f"{RES}/{name}")


def feats(d, model, variant="orig"):
    if model == "ubm+hand":
        return np.hstack([d[f"{variant}_ubm"], d[f"{variant}_hand"]])
    return d[f"{variant}_{model}"]


def logit(p):
    p = np.clip(p, 1e-6, 1 - 1e-6)
    return np.log(p / (1 - p))


def choose_C(X, y, g):
    def one(C):
        s = np.zeros(len(y))
        for tr, te in GroupKFold(min(5, len(np.unique(g)))).split(X, y, g):
            s[te] = lib.make_probe(C).fit(X[tr], y[tr]).decision_function(X[te])
        return lib.auc(y, s)
    a = Parallel(n_jobs=4)(delayed(one)(C) for C in GRID)
    return GRID[int(np.argmax(a))]


def window_scores(p, win):
    """Mean P(seizure) over a window's channels -> (unique windows, score)."""
    df = pd.DataFrame({"w": win, "p": p})
    s = df.groupby("w", sort=False)["p"].mean()
    return s.index.values, s.values


def lopo(d, model, extra_variants=("iaaft", "ft")):
    """5-fold GroupKFold over patients with nested C. Returns out-of-fold P for orig and for seizure surrogates."""
    X, y, g = feats(d, model), d["y"].astype(int), d["patient"]
    p = np.zeros(len(y))
    sz = d["sz_idx"]
    pos_in_sz = {i: k for k, i in enumerate(sz)}
    surr = {v: np.zeros(len(sz)) for v in extra_variants}
    Cs = []
    for tr, te in GroupKFold(5).split(X, y, g):
        C = choose_C(X[tr], y[tr], g[tr])
        Cs.append(C)
        m = lib.make_probe(C).fit(X[tr], y[tr])
        p[te] = m.predict_proba(X[te])[:, 1]
        te_sz = [i for i in te if i in pos_in_sz]
        k = [pos_in_sz[i] for i in te_sz]
        for v in extra_variants:
            if k:
                surr[v][k] = m.predict_proba(feats(d, model, v)[k])[:, 1]
    return p, surr, Cs


def real_block(d, tag):
    """S1/H1/H2 on one dataset."""
    out = {"n_channel_windows": int(len(d["y"])), "n_seizure_channel_windows": int(d["y"].sum()),
           "n_patients": int(len(np.unique(d["patient"]))), "models": {}}
    wins, y_w, g_w = None, None, None
    scores, surr_scores = {}, {}
    for m in MODELS:
        t = time.time()
        p, surr, Cs = lopo(d, m)
        w, s = window_scores(p, d["win"])
        if wins is None:
            wins = w
            first = pd.Series(np.arange(len(d["win"]))).groupby(d["win"], sort=False).first().loc[w].values
            y_w, g_w, c_w = d["y"][first].astype(int), d["patient"][first], d["centre"][first]
        scores[m] = s
        sz = d["sz_idx"]
        # window-level surrogate scores for seizure windows
        sw = {}
        for v, ps in surr.items():
            ww, ss = window_scores(ps, d["win"][sz])
            sw[v] = (ww, ss)
        surr_scores[m] = sw
        # H2 per channel-window logit difference, then patient means
        dl = logit(p[sz]) - logit(surr["iaaft"])
        pm = pd.Series(dl).groupby(d["patient"][sz]).mean()
        neg = s[y_w == 0]
        a_orig = lib.auc(y_w, s)
        a_surr = lib.auc(np.r_[np.ones(len(sw["iaaft"][1])), np.zeros(len(neg))], np.r_[sw["iaaft"][1], neg])
        a_ft = lib.auc(np.r_[np.ones(len(sw["ft"][1])), np.zeros(len(neg))], np.r_[sw["ft"][1], neg])
        a_os = lib.auc(np.r_[np.ones(len(sz)), np.zeros(len(sz))], np.r_[p[sz], surr["iaaft"]])
        per_pat = {}
        for gg in np.unique(g_w):
            mm = g_w == gg
            if len(np.unique(y_w[mm])) == 2:
                per_pat[gg] = lib.auc(y_w[mm], s[mm])
        out["models"][m] = dict(
            S1_auc=a_orig, C_per_fold=Cs, per_patient_auc=per_pat,
            per_patient_auc_median=float(np.median(list(per_pat.values()))) if per_pat else None,
            H2_mean_logit_orig_minus_iaaft_patient_mean=float(pm.mean()),
            H2_wilcoxon_p_one_sided=float(stats.wilcoxon(pm.values, alternative="greater").pvalue),
            H2_frac_patients_positive=float((pm > 0).mean()),
            auc_orig_ictal_vs_own_iaaft=a_os,
            auc_iaaft_ictal_vs_nonseizure=a_surr, retention_iaaft=a_surr / a_orig,
            auc_ft_ictal_vs_nonseizure=a_ft, retention_ft=a_ft / a_orig)
        print(f"[{tag}] {m}: S1 {a_orig:.3f} retention {a_surr / a_orig:.3f} H2 dlogit {pm.mean():.3f} ({time.time() - t:.0f}s)", flush=True)
    perm_mean = np.mean([scores[k] for k in ["perm0", "perm1", "perm2"]], 0)
    out["H1_ubm_vs_hand"] = lib.cluster_bootstrap_diff(y_w, scores["ubm"], scores["hand"], g_w)
    out["H1b_ubmhand_vs_hand"] = lib.cluster_bootstrap_diff(y_w, scores["ubm+hand"], scores["hand"], g_w)
    out["ubm_vs_permmean"] = lib.cluster_bootstrap_diff(y_w, scores["ubm"], perm_mean, g_w)
    out["permmean_S1_auc"] = lib.auc(y_w, perm_mean)
    out["n_windows"] = int(len(y_w))
    out["n_seizure_windows"] = int(y_w.sum())
    np.savez(f"{RES}/{tag}_window_scores.npz", win=wins, y=y_w, g=g_w, c=c_w, **{k.replace("+", "_"): v for k, v in scores.items()})
    return out


def centre_holdout(d):
    res = {}
    for m in ["ubm", "hand", "perm0"]:
        X, y, c = feats(d, m), d["y"].astype(int), d["centre"]
        res[m] = {}
        for cc in np.unique(c):
            tr, te = c != cc, c == cc
            C = choose_C(X[tr], y[tr], d["patient"][tr])
            p = lib.make_probe(C).fit(X[tr], y[tr]).predict_proba(X[te])[:, 1]
            w, s = window_scores(p, d["win"][te])
            first = pd.Series(np.arange(te.sum())).groupby(d["win"][te], sort=False).first().loc[w].values
            res[m][cc] = dict(auc=lib.auc(y[te][first], s), n_windows=int(len(w)), n_patients=int(len(np.unique(d["patient"][te]))))
    return res


def rec_table(S, model, variant, probe=None, values=None):
    """Recording-level mean logit (sig, level, seed)."""
    if values is None:
        values = probe.decision_function(feats(S, model, variant))
    df = pd.DataFrame({"sig": S["sig"], "level": S["level"], "seed": S["seed"], "v": values})
    return df.groupby(["sig", "level", "seed"])["v"].mean()


def synth_block(S, d, tag):
    """Fit full-data probes on real dataset d; score synthetic sets."""
    out = {"probes": {}}
    probes, recs = {}, {}
    for m in MODELS:
        X, y, g = feats(d, m), d["y"].astype(int), d["patient"]
        C = choose_C(X, y, g)
        probes[m] = lib.make_probe(C).fit(X, y)
        out["probes"][m] = {"C": C}
        recs[m] = {v: rec_table(S, m, v, probes[m]) for v in ["orig", "iaaft", "ft", "shuf", "slopenoise", "rev"]}
    # Cz check (UBM)
    recs["ubm"]["origcz"] = rec_table(S, None, None, values=probes["ubm"].decision_function(S["origcz_ubm"]))
    recs["ubm"]["iaaftcz"] = rec_table(S, None, None, values=probes["ubm"].decision_function(S["iaaftcz_ubm"]))
    rows = []
    for m in MODELS:
        for v, ser in recs[m].items():
            for (sg, lv, sd), val in ser.items():
                rows.append((tag, m, v, sg, lv, sd, val))
    pd.DataFrame(rows, columns=["probe_data", "model", "variant", "sig", "level", "seed", "mean_logit"]).to_csv(
        f"{RES}/{tag}_synthetic_recording_logits.tsv", sep="\t", index=False)

    def chaos_delta(m, a="orig", b="iaaft", sigs=CHAOS, level=None):
        o, s = recs[m][a], recs[m][b]
        dd = (o - s).reset_index()
        dd = dd[dd.sig.isin(sigs)]
        if level is not None:
            dd = dd[dd.level == level]
        return dd["v"].values

    res = {}
    for m in MODELS:
        dl = chaos_delta(m)
        r = dict(mean_delta_iaaft=float(dl.mean()), wilcoxon_p=float(stats.wilcoxon(dl, alternative="greater").pvalue),
                 frac_positive=float((dl > 0).mean()),
                 per_signal={sg: dict(mean=float(chaos_delta(m, sigs=[sg]).mean()),
                                      p=float(stats.wilcoxon(chaos_delta(m, sigs=[sg]), alternative="greater").pvalue))
                             for sg in CHAOS + OTHER},
                 per_level={int(lv): dict(mean=float(chaos_delta(m, level=lv).mean()),
                                          p=float(stats.wilcoxon(chaos_delta(m, level=lv), alternative="greater").pvalue))
                            for lv in [1, 2, 3, 4]},
                 ft=dict(mean=float(chaos_delta(m, b="ft").mean()), p=float(stats.wilcoxon(chaos_delta(m, b="ft"), alternative="greater").pvalue)),
                 shuf=dict(mean=float(chaos_delta(m, b="shuf").mean())),
                 slopenoise=dict(mean=float(chaos_delta(m, b="slopenoise").mean()),
                                 p=float(stats.wilcoxon(chaos_delta(m, b="slopenoise"), alternative="greater").pvalue)),
                 time_reversal_orig_minus_rev=dict(mean=float(chaos_delta(m, b="rev").mean()),
                                                   p_two_sided=float(stats.wilcoxon(chaos_delta(m, b="rev")).pvalue)))
        # rank ordering (originals)
        o = recs[m]["orig"].reset_index()
        means = o.groupby("sig")["v"].mean()
        order = means.loc[CHAOS + OTHER].sort_values(ascending=False).index.tolist()
        pred = PRED_UBM if m in ("ubm", "ubm+hand") else PRED_HAND
        tau = stats.kendalltau([pred.index(s) for s in order], range(len(order))).statistic
        r["rank_order"] = order
        r["mean_logit_by_signal"] = means.to_dict()
        r["kendall_tau_vs_predicted"] = float(tau)
        a, b = o[o.sig.isin(CHAOS)]["v"], o[o.sig.isin(OTHER)]["v"]
        r["H4_chaos_minus_other"] = float(a.mean() - b.mean())
        r["H4_mannwhitney_p"] = float(stats.mannwhitneyu(a, b, alternative="greater").pvalue)
        pi_, pr_ = o[o.sig == "pi"]["v"], o[o.sig == "prng"]["v"]
        r["K5_pi_minus_prng"] = float(pi_.mean() - pr_.mean())
        r["K5_mannwhitney_p_two_sided"] = float(stats.mannwhitneyu(pi_, pr_).pvalue)
        r["periodic_mean_logit"] = float(o[o.sig == "periodic"]["v"].mean())
        # mean logits for surrogates (all signals)
        r["mean_logit_iaaft_by_signal"] = recs[m]["iaaft"].reset_index().groupby("sig")["v"].mean().to_dict()
        res[m] = r
        print(f"[{tag}] synth {m}: Δ {r['mean_delta_iaaft']:.3f} p {r['wilcoxon_p']:.3g} order {order}", flush=True)
    res["ubm"]["cz_delta"] = float(((recs["ubm"]["origcz"] - recs["ubm"]["iaaftcz"]).reset_index().query("sig in @CHAOS")["v"]).mean())
    res["ubm"]["cz_rank_order"] = recs["ubm"]["origcz"].reset_index().groupby("sig")["v"].mean().loc[CHAOS + OTHER].sort_values(ascending=False).index.tolist()
    # H3b UBM vs PERM mean
    du = chaos_delta("ubm")
    dp = np.mean([chaos_delta(k) for k in ["perm0", "perm1", "perm2"]], 0)
    out["H3b_ubm_minus_permmean"] = dict(mean=float((du - dp).mean()), p=float(stats.wilcoxon(du - dp, alternative="greater").pvalue),
                                         perm_deltas=[float(chaos_delta(k).mean()) for k in ["perm0", "perm1", "perm2"]])
    # H5: HAND -> UBM logit ridge, out-of-fold grouped by seed, over all synthetic windows of all variants
    Vs = ["orig", "iaaft", "ft", "shuf", "slopenoise"]
    H = np.vstack([S[f"{v}_hand"] for v in Vs])
    Z = np.concatenate([probes["ubm"].decision_function(S[f"{v}_ubm"]) for v in Vs])
    grp = np.tile(S["seed"], len(Vs))
    pred = np.zeros(len(Z))
    for tr, te in GroupKFold(min(5, len(np.unique(grp)))).split(H, Z, grp):
        rm = make_pipeline(StandardScaler(), RidgeCV(alphas=np.logspace(-3, 4, 15))).fit(H[tr], Z[tr])
        pred[te] = rm.predict(H[te])
    resid = Z - pred
    n = len(S["sig"])
    ro = rec_table(S, None, None, values=resid[:n])
    ri = rec_table(S, None, None, values=resid[n:2 * n])
    dr = (ro - ri).reset_index()
    dr = dr[dr.sig.isin(CHAOS)]["v"].values
    out["H5_residual"] = dict(r2_hand_to_ubm_logit=float(1 - resid.var() / Z.var()), mean_resid_delta=float(dr.mean()),
                              p=float(stats.wilcoxon(dr, alternative="greater").pvalue), frac_positive=float((dr > 0).mean()))
    # secondary H5: ridge fit on real windows
    rm = make_pipeline(StandardScaler(), RidgeCV(alphas=np.logspace(-3, 4, 15))).fit(d["orig_hand"], probes["ubm"].decision_function(d["orig_ubm"]))
    r_o = rec_table(S, None, None, values=probes["ubm"].decision_function(S["orig_ubm"]) - rm.predict(S["orig_hand"]))
    r_i = rec_table(S, None, None, values=probes["ubm"].decision_function(S["iaaft_ubm"]) - rm.predict(S["iaaft_hand"]))
    drr = (r_o - r_i).reset_index()
    drr = drr[drr.sig.isin(CHAOS)]["v"].values
    out["H5_secondary_realfit"] = dict(mean_resid_delta=float(drr.mean()), p=float(stats.wilcoxon(drr, alternative="greater").pvalue))
    # kNN nearest-seizure fraction (UBM, PERM0, HAND)
    knn = {}
    for m in ["ubm", "perm0", "hand"]:
        sc = StandardScaler().fit(feats(d, m))
        nn = NearestNeighbors(n_neighbors=25, metric="cosine").fit(sc.transform(feats(d, m)))
        knn[m] = {}
        for v in ["orig", "iaaft"]:
            idx = nn.kneighbors(sc.transform(feats(S, m, v)), return_distance=False)
            frac = d["y"][idx].mean(1)
            knn[m][v] = pd.Series(frac).groupby(S["sig"]).mean().to_dict()
    out["knn_seizure_fraction"] = knn
    out["synth"] = res
    return out, probes


def null_block(S, d, C, nnull):
    """Shuffled-label null: labels permuted within patient; UBM probe with fixed C."""
    X, y, g = feats(d, "ubm"), d["y"].astype(int), d["patient"]
    Xs = {v: S[f"{v}_ubm"] for v in ["orig", "iaaft"]}
    keys = pd.DataFrame({"sig": S["sig"], "level": S["level"], "seed": S["seed"]})
    chaos = keys.sig.isin(CHAOS).values
    other = keys.sig.isin(OTHER).values
    idx_by_g = {gg: np.where(g == gg)[0] for gg in np.unique(g)}
    win_first = None

    def one(rep):
        rng = np.random.default_rng(10_000 + rep)
        ys = y.copy()
        for ii in idx_by_g.values():
            ys[ii] = y[rng.permutation(ii)]
        m = lib.make_probe(C).fit(X, ys)
        lo, li = m.decision_function(Xs["orig"]), m.decision_function(Xs["iaaft"])
        dlt = pd.Series(lo - li)[chaos].groupby([keys.sig[chaos], keys.level[chaos], keys.seed[chaos]]).mean().mean()
        rec = pd.Series(lo).groupby([keys.sig, keys.level, keys.seed]).mean().reset_index()
        gap = rec[rec.sig.isin(CHAOS)][0].mean() - rec[rec.sig.isin(OTHER)][0].mean()
        # S1 null: one 5-fold grouped pass
        p = np.zeros(len(ys))
        for tr, te in GroupKFold(5).split(X, ys, g):
            p[te] = lib.make_probe(C).fit(X[tr], ys[tr]).predict_proba(X[te])[:, 1]
        w, s = window_scores(p, d["win"])
        first = pd.Series(np.arange(len(d["win"]))).groupby(d["win"], sort=False).first().loc[w].values
        return float(dlt), float(gap), lib.auc(ys[first], s)
    t = time.time()
    r = Parallel(n_jobs=4)(delayed(one)(k) for k in range(nnull))
    print(f"null {nnull} reps {time.time() - t:.0f}s", flush=True)
    return np.array(r)


def load(ds):
    p = f"{lib.WORK}/{ds}_feats.npz"
    if A.dry:
        return fake_real()
    return dict(np.load(p, allow_pickle=True))


def fake_real():
    """Dry-run data: random embeddings with a planted seizure direction."""
    rng = np.random.default_rng(0)
    n = 3000
    d = {"y": (rng.random(n) < 0.4).astype(np.int8), "patient": np.repeat([f"p{i}" for i in range(15)], n // 15),
         "centre": np.repeat(["A", "B", "C"], n // 3), "win": np.array([f"w{i // 3}" for i in range(n)])}
    d["y"] = np.repeat(d["y"][::3], 3)[:n]
    d["sz_idx"] = np.where(d["y"] == 1)[0]
    for m, dim in [("ubm", 384), ("perm0", 384), ("perm1", 384), ("perm2", 384), ("hand", 32)]:
        for v in ["orig"]:
            d[f"{v}_{m}"] = rng.standard_normal((n, dim)) + 0.5 * d["y"][:, None]
        for v in ["iaaft", "ft"]:
            d[f"{v}_{m}"] = rng.standard_normal((len(d["sz_idx"]), dim)) + 0.3
    return d


def main():
    summary = {}
    d1 = load("ds003029")
    summary["ds003029_real"] = real_block(d1, "ds003029")
    jdump(summary, "summary_partial.json")
    summary["ds003029_centre_holdout_K6"] = centre_holdout(d1)
    jdump(summary, "summary_partial.json")
    sp = f"{lib.WORK}/synth{'dry' if A.dry else ''}_feats.npz"
    while not os.path.exists(sp):
        time.sleep(30)
    S = dict(np.load(sp, allow_pickle=True))
    syn1, probes1 = synth_block(S, d1, "ds003029")
    summary["ds003029_synth"] = syn1
    jdump(summary, "summary_partial.json")
    nul = null_block(S, d1, syn1["probes"]["ubm"]["C"], A.nnull)
    np.save(f"{RES}/null_ds003029.npy", nul)
    obs_d = syn1["synth"]["ubm"]["mean_delta_iaaft"]
    obs_gap = syn1["synth"]["ubm"]["H4_chaos_minus_other"]
    summary["null"] = dict(n=int(len(nul)), H3_null_p=float((np.sum(nul[:, 0] >= obs_d) + 1) / (len(nul) + 1)),
                           H3_null_mean=float(nul[:, 0].mean()), H3_null_95=float(np.percentile(nul[:, 0], 95)),
                           H4_gap_null_p=float((np.sum(nul[:, 1] >= obs_gap) + 1) / (len(nul) + 1)),
                           H4_gap_null_mean=float(nul[:, 1].mean()),
                           S1_null_mean=float(nul[:, 2].mean()), S1_null_95=float(np.percentile(nul[:, 2], 95)),
                           S1_null_p=float((np.sum(nul[:, 2] >= summary["ds003029_real"]["models"]["ubm"]["S1_auc"]) + 1) / (len(nul) + 1)))
    jdump(summary, "summary_partial.json")
    # ---- primary family + Holm
    R, Y = summary["ds003029_real"], summary["ds003029_synth"]
    h3p = max(Y["synth"]["ubm"]["wilcoxon_p"], summary["null"]["H3_null_p"])
    fam = {"H1_ubm_beats_hand": R["H1_ubm_vs_hand"]["p_one_sided"],
           "H2_real_ictal_orig_gt_iaaft": R["models"]["ubm"]["H2_wilcoxon_p_one_sided"],
           "H3_chaos_gt_iaaft": h3p, "H3b_ubm_gt_perm": Y["H3b_ubm_minus_permmean"]["p"],
           "H5_beyond_hand": Y["H5_residual"]["p"]}
    adj = lib.holm(list(fam.values()))
    summary["primary_family"] = {k: dict(p=v, p_holm=float(a), passes=bool(a < 0.05)) for (k, v), a in zip(fam.items(), adj)}
    summary["S1_gate_pass"] = bool(R["models"]["ubm"]["S1_auc"] >= 0.70)
    jdump(summary, "summary_partial.json")
    # ---- second dataset
    if A.dry:
        d2 = fake_real()
    else:
        while not os.path.exists(f"{lib.WORK}/ds004100_feats.npz"):
            time.sleep(30)
        d2 = load("ds004100")
    zs = {}
    for m in MODELS:
        p = probes1[m].predict_proba(feats(d2, m))[:, 1]
        w, s = window_scores(p, d2["win"])
        first = pd.Series(np.arange(len(d2["win"]))).groupby(d2["win"], sort=False).first().loc[w].values
        zs[m] = lib.auc(d2["y"][first].astype(int), s)
    summary["ds004100_zeroshot_from_ds003029"] = zs
    summary["ds004100_real"] = real_block(d2, "ds004100")
    syn2, _ = synth_block(S, d2, "ds004100")
    summary["ds004100_synth"] = syn2
    summary["replication"] = {
        "S1prime_zeroshot_ubm": zs["ubm"],
        "H1prime_p": summary["ds004100_real"]["H1_ubm_vs_hand"]["p_one_sided"],
        "H2prime_p": summary["ds004100_real"]["models"]["ubm"]["H2_wilcoxon_p_one_sided"],
        "H3prime_p": syn2["synth"]["ubm"]["wilcoxon_p"], "H3prime_delta": syn2["synth"]["ubm"]["mean_delta_iaaft"]}
    jdump(summary, "summary.json")
    print(json.dumps(summary["primary_family"], indent=1), json.dumps(summary["replication"], indent=1))


if __name__ == "__main__":
    main()
