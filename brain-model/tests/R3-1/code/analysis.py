"""Stage 3: pre-registered analyses. Ridge from per-site sufficient statistics (equal site weights)."""
import os, sys, json, numpy as np, pandas as pd
from sklearn.metrics import roc_auc_score, balanced_accuracy_score
from sklearn.linear_model import LogisticRegression
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
os.chdir(os.environ.get("R31ROOT", "DATA_DIR/r31"))
sys.path.insert(0, "code")
from extract import HAND_NAMES
ALPHA = 1.0
RNG = np.random.default_rng(0)
sel = pd.read_parquet("work/sel/clips.parquet")
sel["clip_id"] = np.arange(len(sel))
SITES = sel[sel.country != "moreton"].groupby("cfg").first()[["ctry", "cls"]]
HD = SITES[SITES.cls.isin(["H", "D"])]
CTRY = sorted(HD.ctry.unique())

def load_arm(arm):
    """returns dict site -> (clip_ids array, feats (n_clips, n_win, d))"""
    out = {}
    if arm == "hand":
        for s, g in sel.groupby("cfg"):
            out[s] = (g.clip_id.values, g[HAND_NAMES].values.astype(float)[:, None, :])
        return out
    for s, g in sel.groupby("cfg"):
        f = f"work/emb/{arm}/{s}.npy"
        if not os.path.exists(f): continue
        F = np.load(f).astype(np.float64); order = np.load(f"work/emb/{arm}/{s}.order.npy")
        out[s] = (sel.loc[order, "clip_id"].values, F)
    return out

def stats(data, mask=None):
    st = {}
    for s, (ids, F) in data.items():
        if mask is not None:
            F = F[mask[ids]]
        if len(F) == 0: continue
        X = F.reshape(-1, F.shape[-1])
        st[s] = (len(X), X.mean(0), X.T @ X / len(X))
    return st

def fit(st, train_sites, y):
    S = len(train_sites)
    mu_s = np.stack([st[s][1] for s in train_sites]); M = np.mean([st[s][2] for s in train_sites], 0)
    mu = mu_s.mean(0); C = M - np.outer(mu, mu)
    sd = np.sqrt(np.clip(np.diag(C), 1e-12, None))
    Cz = C / np.outer(sd, sd)
    A = np.linalg.inv(S * Cz + ALPHA * np.eye(len(mu)))
    return dict(mu=mu, sd=sd, A=A, mu_s=mu_s, S=S)

def coef(m, yv):
    ybar = yv.mean()
    czy = (((yv - ybar)[:, None]) * ((m["mu_s"] - m["mu"]) / m["sd"])).mean(0)
    return m["A"] @ (m["S"] * czy), ybar

def score_mean(m, beta, ybar, mean_vec):
    return ((mean_vec - m["mu"]) / m["sd"]) @ beta + ybar

def yof(sites, labels=None):
    lab = labels if labels is not None else HD.cls
    return np.array([1.0 if lab[s] == "H" else -1.0 for s in sites])

def auc(sites, scores, labels=None):
    y = yof(sites, labels)
    if len(set(y)) < 2: return np.nan
    return roc_auc_score(y > 0, scores)

def loco(st, labels=None, score_sites=None):
    """returns dict site -> held-out site score (H/D sites, plus extra score_sites of that country)."""
    res, models = {}, {}
    for c in CTRY:
        tr = [s for s in HD.index if HD.ctry[s] != c and s in st]
        te = [s for s in SITES.index if SITES.ctry[s] == c and s in st and (SITES.cls[s] in "HD" or (score_sites and s in score_sites))]
        m = fit(st, tr, None); b, yb = coef(m, yof(tr, labels))
        models[c] = (m, b, yb)
        for s in te: res[s] = score_mean(m, b, yb, st[s][1])
    return res, models

def pooled_auc(res, labels=None):
    s = [x for x in HD.index if x in res]
    return auc(s, np.array([res[x] for x in s]), labels)

def perm_null(st, reps=200, seed=1):
    rng = np.random.default_rng(seed)
    # precompute folds once; permute labels within country
    folds = {}
    for c in CTRY:
        tr = [s for s in HD.index if HD.ctry[s] != c and s in st]
        folds[c] = (tr, fit(st, tr, None))
    out = []
    for r in range(reps):
        lab = HD.cls.copy()
        for c in CTRY:
            idx = HD.index[HD.ctry == c]; lab[idx] = rng.permutation(lab[idx].values)
        res = {}
        for c in CTRY:
            tr, m = folds[c]; b, yb = coef(m, yof(tr, lab))
            for s in HD.index[HD.ctry == c]:
                if s in st: res[s] = score_mean(m, b, yb, st[s][1])
        out.append(pooled_auc(res, lab))
    return np.array(out)

def boot_delta(resA, resB, n=2000, seed=2):
    rng = np.random.default_rng(seed)
    s = [x for x in HD.index if x in resA and x in resB]
    H = [x for x in s if HD.cls[x] == "H"]; D = [x for x in s if HD.cls[x] == "D"]
    out = []
    for _ in range(n):
        b = list(rng.choice(H, len(H))) + list(rng.choice(D, len(D)))
        y = yof(b)
        a1 = roc_auc_score(y > 0, [resA[x] for x in b]); a2 = roc_auc_score(y > 0, [resB[x] for x in b])
        out.append(a1 - a2)
    return np.array(out)

def clip_scores(data, models, mask=None):
    """per clip held-out score using the LOCO model of its country."""
    rows = []
    for s, (ids, F) in data.items():
        if s not in SITES.index: continue
        c = SITES.ctry[s]
        if c not in models: continue
        m, b, yb = models[c]
        sc = (((F - m["mu"]) / m["sd"]) @ b + yb).mean(1)
        for i, v in zip(ids, sc):
            if mask is None or mask[i]: rows.append((i, s, v))
    return pd.DataFrame(rows, columns=["clip_id", "site", "score"])

def site_id(data, arm):
    rows = []
    for c in CTRY:
        sites = [s for s in HD.index if HD.ctry[s] == c and s in data]
        X, y, sh = [], [], []
        for s in sites:
            ids, F = data[s]
            X.append(F.mean(1)); y += [s] * len(ids); sh += list(sel.loc[ids, "shard"].values)
        X = np.concatenate(X); y = np.array(y); sh = np.array(sh)
        shards = sorted(set(sh), key=lambda t: int(t.split("-")[1]))
        a = np.array([t.split("-")[1] == "00000" for t in sh])
        accs = []
        for tr_mask in (a, ~a):
            te_mask = ~tr_mask
            if len(set(y[tr_mask])) < len(sites) or te_mask.sum() == 0: continue
            steps = [StandardScaler()] + ([PCA(50, random_state=0)] if X.shape[1] > 50 else []) + [LogisticRegression(max_iter=2000, C=1.0)]
            clf = make_pipeline(*steps).fit(X[tr_mask], y[tr_mask])
            accs.append(balanced_accuracy_score(y[te_mask], clf.predict(X[te_mask])))
        ch = 1 / len(sites)
        bacc = np.mean(accs) if accs else np.nan
        rows.append(dict(arm=arm, country=c, n_sites=len(sites), bacc=bacc, chance=ch, above_chance_norm=(bacc - ch) / (1 - ch)))
    return pd.DataFrame(rows)

if __name__ == "__main__":
    arms = ["ubm", "hand", "perm", "routeA"]
    D = {a: load_arm(a) for a in arms}
    ST = {a: stats(D[a]) for a in arms}
    R_SITES = [s for s in SITES.index if SITES.cls[s] == "R"]
    out = {}; site_rows = []; LO = {}
    for a in arms:
        res, models = loco(ST[a], score_sites=R_SITES); LO[a] = (res, models)
        out[a] = dict(pooled_auc=pooled_auc(res))
        pc = {}
        for c in CTRY:
            s = [x for x in HD.index if HD.ctry[x] == c and x in res]
            pc[c] = auc(s, np.array([res[x] for x in s]))
        out[a]["per_country"] = pc; out[a]["mean_country_auc"] = float(np.nanmean(list(pc.values())))
        for s, v in res.items(): site_rows.append(dict(arm=a, site=s, country=SITES.ctry[s], cls=SITES.cls[s], loco_score=v))
    pd.DataFrame(site_rows).to_csv("results/site_scores_loco.csv", index=False)
    pcrows = [dict(arm=a, country=c, auc=out[a]["per_country"][c], n_H=int(((HD.ctry == c) & (HD.cls == "H")).sum()), n_D=int(((HD.ctry == c) & (HD.cls == "D")).sum())) for a in arms for c in CTRY]
    pcrows += [dict(arm=a, country="POOLED", auc=out[a]["pooled_auc"], n_H=int((HD.cls == "H").sum()), n_D=int((HD.cls == "D").sum())) for a in arms]
    pd.DataFrame(pcrows).to_csv("results/loco_auc.csv", index=False)
    # bootstrap + null
    bd = boot_delta(LO["ubm"][0], LO["hand"][0])
    bp = boot_delta(LO["ubm"][0], LO["perm"][0])
    nullU = perm_null(ST["ubm"]); nullH = perm_null(ST["hand"])
    pU = (1 + (nullU >= out["ubm"]["pooled_auc"]).sum()) / (1 + len(nullU))
    pH = (1 + (nullH >= out["hand"]["pooled_auc"]).sum()) / (1 + len(nullH))
    pd.DataFrame(dict(null_ubm=nullU, null_hand=nullH)).to_csv("results/perm_null.csv", index=False)
    p1 = dict(delta_ubm_hand=float(out["ubm"]["pooled_auc"] - out["hand"]["pooled_auc"]),
              delta_ci=[float(np.percentile(bd, 2.5)), float(np.percentile(bd, 97.5))],
              delta_ubm_perm=float(out["ubm"]["pooled_auc"] - out["perm"]["pooled_auc"]),
              delta_perm_ci=[float(np.percentile(bp, 2.5)), float(np.percentile(bp, 97.5))],
              p_perm_ubm=float(pU), p_perm_hand=float(pH),
              null_ubm_95=float(np.percentile(nullU, 95)), null_ubm_99=float(np.percentile(nullU, 99)))
    p1["pass_a"] = p1["delta_ubm_hand"] >= 0.05 and p1["delta_ci"][0] > 0
    p1["pass_b"] = p1["p_perm_ubm"] < 0.01
    p1["pass"] = p1["pass_a"] and p1["pass_b"]
    # K4: drop each country
    k4 = []
    for c in CTRY:
        rU = {s: v for s, v in LO["ubm"][0].items() if SITES.ctry[s] != c}
        rH = {s: v for s, v in LO["hand"][0].items() if SITES.ctry[s] != c}
        k4.append(dict(dropped=c, auc_ubm=pooled_auc(rU), auc_hand=pooled_auc(rH), delta=pooled_auc(rU) - pooled_auc(rH)))
    k4 = pd.DataFrame(k4); k4.to_csv("results/k4_drop_country.csv", index=False)
    # P2 Moreton
    mor_rows = []; p2 = {}
    tr = [s for s in HD.index if s in ST["ubm"]]
    mor_sites = [s for s in sel[sel.country == "moreton"].cfg.unique()]
    mlab = sel[sel.country == "moreton"].groupby("cfg").cls.first()
    for a in arms:
        m = fit(ST[a], tr, None); b, yb = coef(m, yof(tr))
        sc = {s: score_mean(m, b, yb, ST[a][s][1]) for s in mor_sites if s in ST[a]}
        y = np.array([mlab[s] == "H" for s in sc]); v = np.array(list(sc.values()))
        p2[a] = float(roc_auc_score(y, v))
        for s in sc: mor_rows.append(dict(arm=a, file=s, cls=mlab[s], score=sc[s]))
    pd.DataFrame(mor_rows).to_csv("results/moreton_scores.csv", index=False)
    p2["pass"] = p2["ubm"] > 0.65 and p2["ubm"] > p2["hand"]
    # P3 restored
    p3rows = []
    for a in arms:
        res = LO[a][0]
        for c in sorted(SITES[SITES.cls == "R"].ctry.unique()):
            g = {k: [res[s] for s in SITES.index if SITES.ctry[s] == c and SITES.cls[s] == k and s in res] for k in "HDR"}
            mh, md, mr = (np.mean(g[k]) if g[k] else np.nan for k in "HDR")
            p3rows.append(dict(arm=a, country=c, mean_H=mh, mean_D=md, mean_R=mr, n_R=len(g["R"]),
                               between=bool(min(mh, md) < mr < max(mh, md))))
    p3 = pd.DataFrame(p3rows); p3.to_csv("results/restored_placement.csv", index=False)
    # Sensitivity: boat noise
    lr = sel["logrms_50_200"].values
    thr = sel.groupby("cfg")["logrms_50_200"].transform(lambda v: np.percentile(v, 95)).values
    boat_mask = lr <= thr
    sens = []
    for a in arms:
        r, _ = loco(stats(D[a], boat_mask)); sens.append(dict(arm=a, analysis="boat_excluded", pooled_auc=pooled_auc(r)))
    # Sensitivity: date covariate
    for a in arms:
        cs = clip_scores(D[a], LO[a][1])
        cs = cs.merge(sel[["clip_id", "date", "ctry"]], on="clip_id")
        doy = pd.to_datetime(cs.date, errors="coerce").dt.dayofyear.fillna(1).values
        cs["s1"] = np.sin(2 * np.pi * doy / 365.25); cs["c1"] = np.cos(2 * np.pi * doy / 365.25)
        resid = cs.score.values.copy()
        for c, g in cs.groupby("ctry"):
            Xd = np.c_[np.ones(len(g)), g.s1, g.c1]
            bcoef, *_ = np.linalg.lstsq(Xd, g.score.values, rcond=None)
            resid[g.index] = g.score.values - Xd[:, 1:] @ bcoef[1:]
        cs["resid"] = resid
        sm = cs.groupby("site").resid.mean().to_dict()
        sens.append(dict(arm=a, analysis="date_residualised", pooled_auc=pooled_auc(sm)))
        n_dates = cs.groupby("site").date.nunique()
        cs.to_csv(f"results/clip_scores_{a}.csv", index=False)
    sens = pd.DataFrame(sens); sens.to_csv("results/sensitivity.csv", index=False)
    # site-ID (K3)
    sid = pd.concat([site_id(D[a], a) for a in ["ubm", "hand", "perm"]]); sid.to_csv("results/site_id_decoding.csv", index=False)
    sidm = sid.groupby("arm").above_chance_norm.mean().to_dict()
    kills = dict(
        K1=bool(out["hand"]["pooled_auc"] >= out["ubm"]["pooled_auc"]),
        K2=bool(p2["ubm"] < 0.6),
        K3=bool(sidm.get("ubm", 0) > 1.5 * max(sidm.get("hand", 0), 1e-9) and not p1["pass_a"]),
        K4=bool((k4.delta < 0.02).any()) and p1["delta_ubm_hand"] >= 0.02,
        K5=bool(np.sign(out["routeA"]["pooled_auc"] - 0.5) != np.sign(out["ubm"]["pooled_auc"] - 0.5)))
    summary = dict(loco=out, P1=p1, P2=p2, P3_ubm_between=int(p3[p3.arm == "ubm"].between.sum()),
                   P3_pass=bool(p3[p3.arm == "ubm"].between.sum() >= 3), kills=kills, site_id_mean=sidm,
                   sensitivity=sens.to_dict("records"),
                   n_clips={s: int(len(D["ubm"][s][0])) for s in D["ubm"]})
    json.dump(summary, open("results/summary.json", "w"), indent=1, default=float)
    print(json.dumps({k: summary[k] for k in ["loco", "P1", "P2", "P3_ubm_between", "kills", "site_id_mean"]}, indent=1, default=float))
