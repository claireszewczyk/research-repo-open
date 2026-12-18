"""analyze.py [--dry]: W5 light fine-tuning sleep, exactly as pre-registered (docs/preregistration.md).
Reads results/runs/*.npz, builds stacks on validation predictions, computes per-lab kappas, random-effects
(DerSimonian-Laird + HKSJ) meta across labs, Holm, kill tests K1-K5, secondaries S1-S4 -> results/summary.json"""
import glob
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import data as Dm  # noqa: E402

DRY = "--dry" in sys.argv
RUNS = f"{Dm.RES}/runs" + ("_dry" if DRY else "")
OUT = f"{Dm.RES}/summary{'_dry' if DRY else ''}.json"
LABS = Dm.LABS
STAGES = ["W", "N1", "N2", "N3", "REM"]
NBOOT = 300 if DRY else 2000
SEEDS = [0, 1, 2]


def kappa_cm(cm):
    n = cm.sum()
    if n == 0:
        return np.nan
    po = np.trace(cm) / n; pe = (cm.sum(0) * cm.sum(1)).sum() / n ** 2
    return (po - pe) / (1 - pe)


def cm_rows(y, p, codes, nn):
    c = np.zeros((nn, 25), np.int64)
    np.add.at(c, (codes, y * 5 + p), 1)
    return c.reshape(nn, 5, 5)


W_GRID = np.round(np.linspace(0, 1, 11), 2)


def stack(pg_va, pn_va, y_va, pg_te, pn_te):
    """Pre-registered stack: weighted log-linear pool  w*log p_net + (1-w)*log p_GBM, w in {0,0.1,...,1}
    chosen by kappa on the validation nights (w=0 is GBM alone). Returns test scores (argmax-able)."""
    lg = lambda p: np.log(np.clip(p, 1e-4, 1))
    kv = [kappa_cm(np.bincount(y_va * 5 + (w * lg(pn_va) + (1 - w) * lg(pg_va)).argmax(1), minlength=25).reshape(5, 5))
          for w in W_GRID]
    w = W_GRID[int(np.argmax(kv))]  # ties -> smallest w (closest to GBM alone)
    s = w * lg(pn_te) + (1 - w) * lg(pg_te)
    e = np.exp(s - s.max(1, keepdims=True))
    STACK_W.append(float(w))
    return e / e.sum(1, keepdims=True)


STACK_W = []
STACK_LOG = []  # D1: descriptive record of the chosen stack weight per split/arm/seed


def load_runs(d, size="tiny"):
    """Returns preds[setting][fold][arm][seed] = (te_rows, probs)."""
    y = d["y"].astype(int)
    P = {}
    for s in Dm.splits(d):
        st, fo = s["setting"], s["fold"]
        for seed in SEEDS:
            g = f"{RUNS}/{st}_{fo}_gbm_s{seed}.npz"
            if not os.path.exists(g):
                continue
            G = np.load(g)
            ent = P.setdefault(st, {}).setdefault(fo, {})
            ent.setdefault("GBM", {})[seed] = (G["te"], G["p_te"])
            nets = {"FT": f"{st}_{fo}_ft_{size}_s{seed}", "PERM-FT": f"{st}_{fo}_pft_{size}_s{seed}",
                    "CNN": f"{st}_{fo}_cnn_{size}_s{seed}"}
            fz = f"{RUNS}/{st}_{fo}_frozen-{size}_s{seed}.npz"
            if os.path.exists(fz):
                nets["FROZEN"] = os.path.basename(fz)[:-4]
            for arm, rid in nets.items():
                f = f"{RUNS}/{rid}.npz"
                if not os.path.exists(f):
                    continue
                Z = np.load(f)
                assert (Z["te"] == G["te"]).all() and (Z["va"] == G["va"]).all()
                ent.setdefault(arm, {})[seed] = (Z["te"], Z["p_te"])
                ps = stack(G["p_va"], Z["p_va"], y[G["va"]], G["p_te"], Z["p_te"])
                ent.setdefault(arm + "+GBM", {})[seed] = (Z["te"], ps)
                STACK_LOG.append(dict(size=size, setting=st, fold=fo, arm=arm, seed=seed, w=STACK_W[-1]))
    return P


def per_lab_contrast(d, P, setting, armA, armB, labs=LABS, rng=None, night_mask=None):
    """Seed-averaged Δκ per lab with night-cluster bootstrap variance. Returns {lab: dict}."""
    y = d["y"].astype(int)
    out = {}
    for L_ in labs:
        folds = [f for f in P.get(setting, {}) if f.startswith(L_)]
        cmA, cmB = {}, {}
        rows_all = None
        for seed in SEEDS:
            pa, pb = [], []
            for fo in folds:
                ent = P[setting][fo]
                if seed not in ent.get(armA, {}) or seed not in ent.get(armB, {}):
                    break
                pa.append(ent[armA][seed]); pb.append(ent[armB][seed])
            else:
                if not pa:
                    continue
                te = np.concatenate([r for r, _ in pa])
                if night_mask is not None:
                    keep = night_mask[te]
                else:
                    keep = np.ones(len(te), bool)
                te = te[keep]
                pA = np.concatenate([p for _, p in pa])[keep].argmax(1)
                pB = np.concatenate([p for _, p in pb])[keep].argmax(1)
                nights, codes = np.unique(d["night"][te], return_inverse=True)
                cmA[seed] = cm_rows(y[te], pA, codes, len(nights)); cmB[seed] = cm_rows(y[te], pB, codes, len(nights))
                rows_all = (te, nights)
        if not cmA:
            continue
        seeds = sorted(cmA)
        per_seed = {s: kappa_cm(cmA[s].sum(0)) - kappa_cm(cmB[s].sum(0)) for s in seeds}
        kA = {s: kappa_cm(cmA[s].sum(0)) for s in seeds}; kB = {s: kappa_cm(cmB[s].sum(0)) for s in seeds}
        nn = len(rows_all[1])
        bs = np.empty(NBOOT)
        for b in range(NBOOT):
            w = np.bincount(rng.integers(0, nn, nn), minlength=nn).astype(float)
            bs[b] = np.mean([kappa_cm(np.tensordot(w, cmA[s], 1)) - kappa_cm(np.tensordot(w, cmB[s], 1)) for s in seeds])
        out[L_] = dict(delta=float(np.mean(list(per_seed.values()))), var=float(bs.var(ddof=1)),
                       ci95=[float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))],
                       per_seed=per_seed, kA_mean=float(np.mean(list(kA.values()))), kB_mean=float(np.mean(list(kB.values()))),
                       kA_sd=float(np.std(list(kA.values()), ddof=1)) if len(kA) > 1 else 0.0,
                       n_nights=nn, n_seeds=len(seeds))
    return out


def re_meta(per_lab, key="delta"):
    from scipy import stats
    labs = [l for l in per_lab]
    yv = np.array([per_lab[l][key] for l in labs]); v = np.array([max(per_lab[l]["var"], 1e-8) for l in labs])
    k = len(yv)
    if k < 2:
        return dict(k=k, est=float(yv.mean()) if k else np.nan)
    w = 1 / v; mu_f = (w * yv).sum() / w.sum(); Q = (w * (yv - mu_f) ** 2).sum()
    tau2 = max(0.0, (Q - (k - 1)) / (w.sum() - (w ** 2).sum() / w.sum()))
    ws = 1 / (v + tau2); mu = (ws * yv).sum() / ws.sum()
    q = (ws * (yv - mu) ** 2).sum() / (k - 1)
    se = np.sqrt(max(q, 1e-12) / ws.sum())  # HKSJ (untruncated)
    t = mu / se; df = k - 1
    tc = stats.t.ppf(0.975, df)
    I2 = max(0.0, (Q - (k - 1)) / Q) if Q > 0 else 0.0
    se_dl = np.sqrt(1 / ws.sum())
    return dict(k=k, est=float(mu), ci95_hksj=[float(mu - tc * se), float(mu + tc * se)],
                p_one_sided=float(1 - stats.t.cdf(t, df)), tau2=float(tau2), I2=float(I2), Q=float(Q),
                ci95_dl_z=[float(mu - 1.96 * se_dl), float(mu + 1.96 * se_dl)], labs=labs,
                per_lab={l: per_lab[l]["delta"] for l in labs})


def holm(p):
    p = np.asarray(p, float); o = np.argsort(p); adj = np.empty_like(p); run = 0
    for r, i in enumerate(o):
        run = max(run, (len(p) - r) * p[i]); adj[i] = min(1, run)
    return adj


def per_lab_contrast_single_seed(d, P, setting, A, B, seed, rng):
    global SEEDS
    keep = SEEDS
    SEEDS = [seed]
    try:
        return per_lab_contrast(d, P, setting, A, B, rng=rng)
    finally:
        SEEDS = keep


def arm_scores(d, P, setting):
    from sklearn.metrics import f1_score
    y = d["y"].astype(int)
    out = {}
    arms = sorted({a for fo in P.get(setting, {}).values() for a in fo})
    for arm in arms:
        rec = {}
        for seed in SEEDS:
            te, pr = [], []
            for fo, ent in P[setting].items():
                if seed in ent.get(arm, {}):
                    te.append(ent[arm][seed][0]); pr.append(ent[arm][seed][1])
            if not te:
                continue
            te = np.concatenate(te); p = np.concatenate(pr).argmax(1)
            kc = kappa_cm
            rec[seed] = dict(kappa_pooled=float(kc(np.bincount(y[te] * 5 + p, minlength=25).reshape(5, 5))),
                             kappa_by_lab={L_: float(kc(np.bincount(y[te][d["lab"][te] == L_] * 5 + p[d["lab"][te] == L_],
                                                                    minlength=25).reshape(5, 5))) for L_ in LABS
                                           if (d["lab"][te] == L_).any()},
                             macro_f1=float(f1_score(y[te], p, average="macro")),
                             f1_by_stage=dict(zip(STAGES, np.round(f1_score(y[te], p, labels=range(5), average=None), 4).tolist())))
        if rec:
            ks = [r["kappa_pooled"] for r in rec.values()]
            out[arm] = dict(per_seed=rec, kappa_mean=float(np.mean(ks)), kappa_sd=float(np.std(ks, ddof=1)) if len(ks) > 1 else 0.0,
                            kappa_by_lab_mean={L_: float(np.mean([r["kappa_by_lab"][L_] for r in rec.values() if L_ in r["kappa_by_lab"]]))
                                               for L_ in LABS if any(L_ in r["kappa_by_lab"] for r in rec.values())})
    return out


def stage_f1_contrast(d, P, setting, A, B, rng):
    from sklearn.metrics import f1_score
    y = d["y"].astype(int)
    res = {}
    te_s, pa_s, pb_s = {}, {}, {}
    for seed in SEEDS:
        te, pa, pb = [], [], []
        for fo, ent in P[setting].items():
            if seed in ent.get(A, {}) and seed in ent.get(B, {}):
                te.append(ent[A][seed][0]); pa.append(ent[A][seed][1]); pb.append(ent[B][seed][1])
        if te:
            te_s[seed] = np.concatenate(te); pa_s[seed] = np.concatenate(pa).argmax(1); pb_s[seed] = np.concatenate(pb).argmax(1)
    seeds = sorted(te_s)
    te0 = te_s[seeds[0]]
    nights, codes = np.unique(d["night"][te0], return_inverse=True)
    rows_of = [np.where(codes == i)[0] for i in range(len(nights))]
    lab_n = np.array([n.split("/")[0] for n in nights])
    groups = [np.where(lab_n == l)[0] for l in LABS if (lab_n == l).any()]
    f = lambda rr: np.mean([f1_score(y[te_s[s]][rr], pa_s[s][rr], labels=range(5), average=None) -
                            f1_score(y[te_s[s]][rr], pb_s[s][rr], labels=range(5), average=None) for s in seeds], 0)
    for s in seeds:
        assert (te_s[s] == te0).all()
    est = f(np.arange(len(te0)))
    nb = 200 if DRY else 1000
    bs = np.empty((nb, 5))
    for b in range(nb):
        pick = np.concatenate([rng.choice(g, len(g)) for g in groups])
        bs[b] = f(np.concatenate([rows_of[i] for i in pick]))
    for i, st in enumerate(STAGES):
        p2 = float(2 * min((bs[:, i] <= 0).mean(), (bs[:, i] >= 0).mean()))
        res[st] = dict(diff=float(est[i]), ci95=[float(np.percentile(bs[:, i], 2.5)), float(np.percentile(bs[:, i], 97.5))], p_two_sided=max(p2, 1 / nb))
    hp = holm([res["N1"]["p_two_sided"], res["REM"]["p_two_sided"]])
    res["N1"]["p_holm"], res["REM"]["p_holm"] = float(hp[0]), float(hp[1])
    return res


def lab_id(d, size="tiny"):
    """S3: lab identification from fine-tuned tail features (seed-0 setting-B models applied to all epochs)."""
    import torch
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import balanced_accuracy_score
    from sklearn.model_selection import GroupKFold
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    sys.path.insert(0, HERE)
    import train as T
    rng = np.random.default_rng(5)
    idx = []
    for n in np.unique(d["night"]):
        ii = np.where(d["night"] == n)[0]
        idx.append(np.sort(rng.choice(ii, min(40, len(ii)), replace=False)))
    idx = np.concatenate(idx)
    yl, g = d["lab"][idx], d["night"][idx]

    def probe(X):
        pred = np.empty(len(idx), dtype=object)
        for tr, te in GroupKFold(5).split(X, yl, g):
            m = make_pipeline(StandardScaler(), LogisticRegression(C=1.0, class_weight="balanced", max_iter=3000)).fit(X[tr], yl[tr])
            pred[te] = m.predict(X[te])
        return float(balanced_accuracy_score(yl, pred.astype(str)))

    out = {"HAND": probe(d["hand"][idx])}
    for tag in (size, f"{size}_perm"):
        f = f"{Dm.CACHE}/{tag}_frozen.npy"
        if os.path.exists(f):
            out[f"frozen-{tag}"] = probe(np.load(f)[idx])
    for arm in ("ft", "pft", "cnn"):
        accs = []
        X = None
        for L_ in LABS:
            ck = f"{T.CKPT}/B_{L_}_{arm}_{size}_s0.pt"
            if not os.path.exists(ck):
                continue
            c = torch.load(ck, weights_only=False)
            model, _ = T.build_model(arm, size)
            model.load_state_dict(c["state"]["best_state"]); model.eval()
            if X is None:
                X = (Dm.load_windows()[0] if arm == "cnn" else
                     np.load(f"{Dm.CACHE}/{size}{'_perm' if arm == 'pft' else ''}_hid.npy", mmap_mode="r"))
            feats = []
            with torch.no_grad():
                for i in range(0, len(idx), 128):
                    r = idx[i:i + 128]
                    feats.append(sum(model.features(torch.from_numpy(np.asarray(X[r, w], np.float32))) for w in (0, 1)).numpy() / 2)
            accs.append(probe(np.concatenate(feats)))
        if accs:
            out[{"ft": "FT", "pft": "PERM-FT", "cnn": "CNN"}[arm]] = dict(mean=float(np.mean(accs)), per_fold_model=accs)
    return out


def jsonable(o):
    if isinstance(o, dict):
        return {str(k): jsonable(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [jsonable(v) for v in o]
    if isinstance(o, np.ndarray):
        return o.tolist()
    if isinstance(o, (np.floating, np.integer)):
        return o.item()
    return o


def family(d, P, setting, rng):
    C = {"H1_FT+GBM_vs_GBM": ("FT+GBM", "GBM"), "H2_FT_vs_PERM-FT": ("FT", "PERM-FT"), "H3_FT_vs_CNN": ("FT", "CNN")}
    pl = {k: per_lab_contrast(d, P, setting, a, b, rng=rng) for k, (a, b) in C.items()}
    M = {k: re_meta(v) for k, v in pl.items()}
    adj = holm([M[k].get("p_one_sided", 1.0) for k in M])
    for k, a in zip(M, adj):
        M[k]["p_holm"] = float(a)
    extra = {}
    for k, (a, b) in {"PERM-FT+GBM_vs_GBM": ("PERM-FT+GBM", "GBM"), "CNN+GBM_vs_GBM": ("CNN+GBM", "GBM"),
                      "FROZEN+GBM_vs_GBM": ("FROZEN+GBM", "GBM"), "FT_vs_GBM": ("FT", "GBM"),
                      "FT_vs_FROZEN": ("FT", "FROZEN"), "FT+GBM_vs_FROZEN+GBM": ("FT+GBM", "FROZEN+GBM")}.items():
        pk = per_lab_contrast(d, P, setting, a, b, rng=rng)
        if pk:
            pl[k] = pk; extra[k] = re_meta(pk)
    return M, extra, pl


def main():
    rng = np.random.default_rng(2026)
    d = synth_meta() if DRY else Dm.load_meta()
    if DRY:
        Dm.load_meta = lambda: d
    S = dict(n_epochs=int(len(d["y"])), n_nights={L_: int(len(np.unique(d["night"][d["lab"] == L_]))) for L_ in LABS},
             class_counts={L_: np.bincount(d["y"][d["lab"] == L_], minlength=5).tolist() for L_ in LABS})
    P = load_runs(d, "tiny")
    S["scores_B"] = arm_scores(d, P, "B")
    M, extra, pl = family(d, P, "B", rng)
    S["primary"] = M; S["other_contrasts_B"] = extra; S["per_lab_B"] = pl
    h1 = M["H1_FT+GBM_vs_GBM"]
    sig = h1.get("p_holm", 1) < 0.05 and h1["est"] > 0
    # kill tests
    K = {}
    pg = extra.get("PERM-FT+GBM_vs_GBM", {}).get("est", np.nan); cg = extra.get("CNN+GBM_vs_GBM", {}).get("est", np.nan)
    K["K1_PERM"] = dict(H2_p_holm=M["H2_FT_vs_PERM-FT"].get("p_holm"), permft_gbm_gain=pg, half_H1=0.5 * h1["est"],
                        fires=bool(M["H2_FT_vs_PERM-FT"].get("p_holm", 1) >= 0.05 or (np.isfinite(pg) and pg >= 0.5 * h1["est"])))
    K["K2_CNN"] = dict(H3_p_holm=M["H3_FT_vs_CNN"].get("p_holm"), cnn_gbm_gain=cg, half_H1=0.5 * h1["est"],
                       fires=bool(M["H3_FT_vs_CNN"].get("p_holm", 1) >= 0.05 or (np.isfinite(cg) and cg >= 0.5 * h1["est"])))
    loo = {}
    for L_ in pl["H1_FT+GBM_vs_GBM"]:
        sub = {k: v for k, v in pl["H1_FT+GBM_vs_GBM"].items() if k != L_}
        loo[L_] = re_meta(sub)["est"]
    K["K3_one_lab"] = dict(drop_one_lab_estimate=loo, fires=bool(min(loo.values()) <= 0.005) if loo else None)
    hmc_mask = {g: (d["hmc_lp"] == g) for g in ("35", "128")}
    sub = {g: per_lab_contrast(d, P, "B", "FT+GBM", "GBM", labs=["HMC"], rng=rng, night_mask=m).get("HMC") for g, m in hmc_mask.items()}
    hmc_d = pl["H1_FT+GBM_vs_GBM"].get("HMC", {}).get("delta", np.nan)
    k4 = bool(hmc_d > 0 and sub["35"] and sub["128"] and sub["35"]["delta"] <= 0 < sub["128"]["delta"] and loo.get("HMC", 1) <= 0.005)
    K["K4_HMC128"] = dict(HMC_delta=hmc_d, lp35=sub["35"], lp128=sub["128"], fires=k4)
    ps = {}
    for s in SEEDS:
        pls = per_lab_contrast_single_seed(d, P, "B", "FT+GBM", "GBM", s, rng)
        if len(pls) >= 2:
            ps[s] = re_meta(pls)["est"]
    K["K5_seeds"] = dict(per_seed_estimate=ps, fires=bool(min(ps.values()) <= 0) if ps else None)
    S["kill_tests"] = K
    pos = [l for l, v in pl["H1_FT+GBM_vs_GBM"].items() if v["delta"] > 0]
    nlabs = len(pl["H1_FT+GBM_vs_GBM"]); nseeds = min((v["n_seeds"] for v in pl["H1_FT+GBM_vs_GBM"].values()), default=0)
    killed = [k for k, v in K.items() if v.get("fires")]
    if nlabs < 3 or nseeds < 2:
        v = "BLOCKED"
    elif not sig:
        v = "NULL"
    elif killed:
        v = "KILLED"
    elif h1["est"] >= 0.02 and len(pos) >= 3:
        v = "STRONG"
    else:
        v = "WEAK"
    S["verdict_by_rule"] = dict(verdict=v, H1_significant=sig, kills_fired=killed, labs_positive=pos)
    # secondaries
    sec = {}
    if "A" in P:
        S["scores_A"] = arm_scores(d, P, "A")
        MA, exA, plA = family(d, P, "A", rng)
        sec["S1_setting_A"] = dict(family=MA, other=exA, per_lab=plA)
    sec["S2_stage_F1_B"] = stage_f1_contrast(d, P, "B", "FT+GBM", "GBM", rng)
    for size in ("xtiny", "small"):
        Px = load_runs(d, size)
        if any("FT" in fo for fo in Px.get("B", {}).values()):
            sc = arm_scores(d, Px, "B")
            e = {}
            for k, (a, b) in {"H1": ("FT+GBM", "GBM"), "H2": ("FT", "PERM-FT"), "H3": ("FT", "CNN")}.items():
                pk = per_lab_contrast(d, Px, "B", a, b, rng=rng)
                if pk:
                    e[k] = re_meta(pk)
            sec[f"S4_{size}_B"] = dict(scores={a: dict(kappa_mean=v["kappa_mean"], kappa_sd=v["kappa_sd"],
                                                       kappa_by_lab_mean=v["kappa_by_lab_mean"]) for a, v in sc.items()}, contrasts=e)
            if "A" in Px and any("FT" in fo for fo in Px["A"].values()):
                e = {}
                for k, (a, b) in {"H1": ("FT+GBM", "GBM"), "H2": ("FT", "PERM-FT"), "H3": ("FT", "CNN")}.items():
                    pk = per_lab_contrast(d, Px, "A", a, b, rng=rng)
                    if pk:
                        e[k] = re_meta(pk)
                sec[f"S4_{size}_A"] = dict(contrasts=e)
    if not DRY:
        sec["S3_lab_id"] = lab_id(d)
    S["secondary"] = sec
    S["stack_weights"] = STACK_LOG
    json.dump(jsonable(S), open(OUT, "w"), indent=1)
    print(json.dumps(jsonable(dict(verdict=S["verdict_by_rule"], primary={k: {kk: v.get(kk) for kk in ("est", "ci95_hksj", "p_one_sided", "p_holm", "per_lab")} for k, v in M.items()}, kills={k: v.get("fires") for k, v in K.items()})), indent=1))


# ------------------------------------------------------------------ dry run (synthetic, plumbing only)
def synth_meta(seed=0):
    rng = np.random.default_rng(seed)
    nights = {"BOAS": 30, "HMC": 32, "ZAN": 30, "SURREY": 20}
    y, lab, night, lp = [], [], [], []
    for L_, nn in nights.items():
        for i in range(nn):
            yy = np.repeat(np.arange(5), 12)
            y.append(yy); lab += [L_] * len(yy); night += [f"{L_}/n{i:02d}"] * len(yy)
            lp += [("35" if i % 2 else "128") if L_ == "HMC" else "na"] * len(yy)
    y = np.concatenate(y)
    return dict(y=y, lab=np.array(lab), night=np.array(night), hmc_lp=np.array(lp), hand=np.zeros((len(y), 2)), t_frac=np.zeros(len(y)))


def make_synth_runs(d, gain=0.0):
    """Synthetic predictions: GBM correct 70%; FT carries independent information; stacking should add `gain`-ish."""
    os.makedirs(RUNS, exist_ok=True)
    rng = np.random.default_rng(1)
    y = d["y"]
    for s in Dm.splits(d):
        for seed in SEEDS:
            def noisy(acc, base=None):
                p = rng.dirichlet(np.ones(5) * 0.5, len(y))
                hit = rng.random(len(y)) < acc
                p[hit, y[hit]] += 2.0
                return p / p.sum(1, keepdims=True)
            G = noisy(0.70)
            np.savez(f"{RUNS}/{s['setting']}_{s['fold']}_gbm_s{seed}.npz", va=s["va"], te=s["te"], p_va=G[s["va"]], p_te=G[s["te"]])
            for arm, acc in (("ft", 0.6 + gain), ("pft", 0.5), ("cnn", 0.55)):
                Z = noisy(acc)
                np.savez(f"{RUNS}/{s['setting']}_{s['fold']}_{arm}_tiny_s{seed}.npz", va=s["va"], te=s["te"], p_va=Z[s["va"]], p_te=Z[s["te"]])
            Z = noisy(0.45)
            np.savez(f"{RUNS}/{s['setting']}_{s['fold']}_frozen-tiny_s{seed}.npz", va=s["va"], te=s["te"], p_va=Z[s["va"]], p_te=Z[s["te"]])


if __name__ == "__main__":
    if DRY:
        d = synth_meta()
        Dm.load_meta = lambda: d
        make_synth_runs(d)
    main()
