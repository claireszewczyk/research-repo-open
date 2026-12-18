"""W2-1 analysis: every pre-registered test. Usage: python analysis.py [NNULL=1000] [--synthetic]
Reads work/feat, work/emb, work/surf, work/clips_selected_flagged.csv. Writes results/*.csv, results/summary.json."""
import os, sys, json, glob, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stats_core import *
import feat as F

NNULL = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 1000
SYN = "--synthetic" in sys.argv
RES = "results_synth" if SYN else "results"
os.makedirs(RES, exist_ok=True)
rng = np.random.default_rng(2026)


# ---------------------------------------------------------------- data assembly
def load_all():
    meta, eco, mx = [], [], []
    for f in sorted(glob.glob("work/feat/*.npz")):
        if f.endswith(".tmp.npz"): continue
        d = np.load(f)
        m = json.loads(str(d["meta"]))
        meta += m; eco.append(d["eco"]); mx.append(d["maxx"])
    clips = pd.DataFrame(meta)
    clips["eco_i"] = np.arange(len(clips))
    E, M = np.vstack(eco), np.vstack(mx)
    emb = {}
    for arm in ["ubm", "perm", "pr", "routeA"]:
        zs = {}
        for f in glob.glob(f"work/emb/{arm}/*.npz"):
            d = np.load(f)
            for fn, z in zip(d["filename"], d["z"]): zs[str(fn)] = z
        emb[arm] = zs
    surf = {}
    for f in glob.glob("work/surf/*.npz"):
        d = np.load(f)
        for fn, z in zip(d["filename"], d["emb"]): surf[str(fn)] = z
    emb["surf"] = surf
    return clips, E, M, emb


def synth():
    """Synthetic stand-in with the real structure (31 H/D + 8 R sites, 19 Moreton files)."""
    cfg = pd.read_csv("work/selected_shards.csv")[["country", "site"]].drop_duplicates()
    rows = []
    for r in cfg.itertuples():
        for k in range(120 if r.site[0] != "R" else 60):
            h = int(rng.integers(0, 24))
            rows.append(dict(filename=f"{r.country}_{r.site}_{k}", country=r.country, site=r.site,
                             date="20230101", time=f"{h:02d}0000", shard=f"s{k % 2}"))
    for lab, n in [("healthy", 11), ("degraded", 8)]:
        for i in range(n):
            for k in range(4):
                rows.append(dict(filename=f"mor_{lab}_{i}_m{k}", country="moreton", site=f"{lab}_{i}", label=lab,
                                 date="", time="", shard=""))
    clips = pd.DataFrame(rows); clips["eco_i"] = np.arange(len(clips))
    n = len(clips)
    soff = {s: rng.standard_normal(200) for s in set(zip(clips.country, clips.site))}
    base = np.array([soff[(c, s)] for c, s in zip(clips.country, clips.site)])
    hlab = np.array([1.0 if s.startswith("H") or s.startswith("healthy") else 0.0 for s in clips.site])
    night = np.array([1.0 if t and (int(t[:2]) >= 22 or int(t[:2]) < 4) else 0.0 for t in clips.time])
    X = base + rng.standard_normal((n, 200))
    X[:, 0] += 1.5 * hlab; X[:, 1] += 3 * night
    E, M = X[:, :13], X[:, 13:108]
    emb = {a: {fn: X[i, :100] + 0.1 * rng.standard_normal(100) for i, fn in enumerate(clips.filename)}
           for a in ["ubm", "perm", "pr", "routeA", "surf"]}
    clips["set"] = "primary"
    return clips, E, M, emb


if SYN:
    clips, E, M, emb = synth()
    clips["in_primary"] = clips.country != "moreton"; clips["in_hour"] = clips.in_primary
    clips["shard"] = clips["shard"]
else:
    clips, E, M, emb = load_all()
    sel = pd.read_csv("work/clips_selected_flagged.csv")
    prim = set(sel[sel.primary].filename); hour = set(sel[sel.set == "hour_only"].filename)
    shard_of = dict(zip(sel.filename, sel.shard))
    clips["in_primary"] = clips.filename.isin(prim)
    clips["in_hour"] = clips.filename.isin(hour)
    clips["shard"] = clips.filename.map(shard_of)
    # K-int at analysis time: site column / filename prefix vs tag (config)
    mar = clips[clips.country != "moreton"]
    cfg_site = mar.tag.str.split("__").str[0].str.split("_").str[2]
    assert (mar.site.values == cfg_site.values).all(), "K-int: site/config mismatch"
    assert (mar.filename.str.split("_").str[1].values == cfg_site.values).all(), "K-int: prefix mismatch"
    assert not mar.filename.duplicated().any(), "K-int: duplicated filename"
    clips["country"] = np.where(clips.country == "moreton", "moreton",
                                clips.tag.str.split("__").str[0].str.split("_").str[1])

clips["hour"] = [int(t[:2]) if isinstance(t, str) and len(t) >= 2 else -1 for t in clips.time.astype(str).str.zfill(6)]
clips.loc[clips.country == "moreton", "hour"] = -1
clips["skey"] = clips.country + "_" + clips.site
clips["cls"] = [s[0] if c != "moreton" else ("H" if l == "healthy" else "D")
                for c, s, l in zip(clips.country, clips.site, clips.get("label", pd.Series([""] * len(clips))).fillna(""))]

ARMS = {
    "UBM": lambda i: np.stack([emb["ubm"][f] for f in clips.filename.values[i]]),
    "PERM": lambda i: np.stack([emb["perm"][f] for f in clips.filename.values[i]]),
    "UBM_PR": lambda i: np.stack([emb["pr"][f] for f in clips.filename.values[i]]),
    "ROUTE_A": lambda i: np.stack([emb["routeA"][f] for f in clips.filename.values[i]]),
    "HAND_ECO": lambda i: E[clips.eco_i.values[i]],
    "HAND_MAX": lambda i: np.hstack([E[clips.eco_i.values[i]], M[clips.eco_i.values[i]]]),
    "UBM+HAND_MAX": lambda i: np.hstack([np.stack([emb["ubm"][f] for f in clips.filename.values[i]]),
                                         E[clips.eco_i.values[i]], M[clips.eco_i.values[i]]]),
    "LEVEL": lambda i: E[clips.eco_i.values[i]][:, 7:13],
    "SURF": lambda i: np.stack([emb["surf"][f] for f in clips.filename.values[i]]),
}
MAIN = ["UBM", "PERM", "HAND_ECO", "HAND_MAX", "UBM+HAND_MAX", "LEVEL", "SURF", "ROUTE_A", "UBM_PR"]


def available(arm, idx):
    key = {"UBM": "ubm", "PERM": "perm", "UBM_PR": "pr", "ROUTE_A": "routeA", "SURF": "surf", "UBM+HAND_MAX": "ubm"}.get(arm)
    if key is None: return np.ones(len(idx), bool)
    return np.array([f in emb[key] for f in clips.filename.values[idx]])


def design(arm, mask):
    """Rows = clips in mask with this arm available; returns X, site_idx, site table."""
    idx = np.where(mask)[0]
    ok = available(arm, idx)
    idx = idx[ok]
    X = ARMS[arm](idx).astype(np.float64)
    good = np.isfinite(X).all(1)
    idx, X = idx[good], X[good]
    sk = clips.skey.values[idx]
    sites = sorted(set(sk))
    smap = {s: j for j, s in enumerate(sites)}
    site_idx = np.array([smap[s] for s in sk])
    st = clips.iloc[idx].groupby("skey").agg(country=("country", "first"), cls=("cls", "first"))
    st = st.loc[sites]
    lab = np.array([1 if c == "H" else 0 if c == "D" else -1 for c in st.cls])
    return X, site_idx, np.array(sites), st.country.values, lab, idx, len(idx) - ok.sum() + ok.sum() - good.sum()


def per_country_auc(score, lab, ctry):
    out = {}
    for c in np.unique(ctry[lab >= 0]):
        m = (ctry == c) & (lab >= 0)
        out[c] = auc(score[m], lab[m])
    return out


def run_arm(arm, mask, nnull=NNULL, keep_null=False, seed=None):
    import zlib
    prng = np.random.default_rng(zlib.crc32(f'{arm}|{seed}'.encode()))
    X, si, sites, ctry, lab, idx, dropped = design(arm, mask)
    R = np.where(lab == -1)[0]
    L = LOCO(X, si, ctry, lab, extra_test_sites=R)
    out, alphas, v = L.run()
    score = np.array([out.get(j, np.nan) for j in range(len(sites))])
    labd = lab >= 0
    pooled = auc(score[labd], lab[labd])
    nulls = np.array([L.run(permute_within_country(lab, ctry, L.lab, prng))[2] for _ in range(nnull)]) if nnull else np.array([])
    res = dict(arm=arm, n_clips=len(idx), n_sites=int(labd.sum()), wc_auc=v, pooled_auc=pooled,
               p_null=(1 + (nulls >= v - 1e-12).sum()) / (1 + len(nulls)) if nnull else np.nan,
               null_mean=nulls.mean() if nnull else np.nan, null_95=np.percentile(nulls, 95) if nnull else np.nan,
               null_99=np.percentile(nulls, 99) if nnull else np.nan,
               alphas=json.dumps({k: float(a) for k, a in alphas.items()}))
    res.update({f"auc_{c}": a for c, a in per_country_auc(score, lab, ctry).items()})
    sitedf = pd.DataFrame(dict(arm=arm, site=sites, country=ctry, label=lab, score=score))
    return res, sitedf, (nulls if keep_null else None), (X, si, sites, ctry, lab, L)


summary = {}
primary = clips.in_primary.values

# ---------------------------------------------------------------- main arms
from concurrent.futures import ProcessPoolExecutor
import multiprocessing as mp
NPROC = int(os.environ.get("NPROC", "3"))
def _main_job(arm):
    r, s_, nl, _ = run_arm(arm, primary, keep_null=True, seed="main")
    return arm, r, s_, nl
rows, sitedfs, nulldist = [], [], {}
with ProcessPoolExecutor(NPROC, mp_context=mp.get_context("fork")) as ex:
    for arm, r, s_, nl in ex.map(_main_job, MAIN):
        rows.append(r); sitedfs.append(s_); nulldist[arm] = nl
        print(arm, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items() if k != "alphas"}, flush=True)
main = pd.DataFrame(rows); main.to_csv(f"{RES}/arms_main.csv", index=False)
sites = pd.concat(sitedfs); sites.to_csv(f"{RES}/site_scores.csv", index=False)
pd.DataFrame({k: v for k, v in nulldist.items()}).to_csv(f"{RES}/null_dist.csv", index=False)


def scores_for(arm):
    s = sites[(sites.arm == arm) & (sites.label >= 0)].set_index("site").sort_index()
    return s


def delta(a, b, n=2000):
    A, B = scores_for(a), scores_for(b)
    common = A.index.intersection(B.index)
    A, B = A.loc[common], B.loc[common]
    d, ci, p = boot_delta(A.score.values, B.score.values, A.label.values, A.country.values, n=n)
    return dict(A=a, B=b, delta=d, ci_lo=ci[0], ci_hi=ci[1], p_one_sided=p, n_sites=len(common))


fam = [delta("UBM", "HAND_MAX"), delta("UBM+HAND_MAX", "HAND_MAX"), delta("UBM", "PERM")]
thr = [0.05, 0.03, 0.05]
order = np.argsort([f["p_one_sided"] for f in fam]); m = len(fam); prev = 0
for rank, i in enumerate(order):
    adj = min(1.0, max(prev, (m - rank) * fam[i]["p_one_sided"])); prev = adj
    fam[i]["p_holm"] = adj
for f, t, name in zip(fam, thr, ["P1", "P1b", "P1c"]):
    f["test"] = name; f["threshold"] = t; f["pass"] = bool(f["delta"] >= t and f["p_holm"] < 0.05)
extra = [delta("UBM", "HAND_ECO"), delta("SURF", "HAND_MAX"), delta("SURF", "UBM"), delta("UBM", "LEVEL"),
         delta("UBM", "UBM_PR"), delta("HAND_MAX", "HAND_ECO")]
for f in extra: f["test"] = "secondary"
deltas = pd.DataFrame(fam + extra); deltas.to_csv(f"{RES}/deltas.csv", index=False)
print(deltas.to_string(), flush=True)

# ---------------------------------------------------------------- P2 Moreton transfer
mor_rows = []
mmask = (clips.country == "moreton").values
for arm in ["UBM", "PERM", "HAND_ECO", "HAND_MAX", "UBM+HAND_MAX", "LEVEL", "ROUTE_A", "UBM_PR"]:
    both = primary | mmask
    X, si, st, ctry, lab, idx, _ = design(arm, both)
    is_mor = ctry == "moreton"
    labm = np.array([1 if c == "H" else 0 for c in clips.iloc[idx].groupby("skey").cls.first().loc[st]])
    tr = np.where((~is_mor) & (lab >= 0))[0]; te = np.where(is_mor)[0]
    # alpha: maximise MARRS LOCO WC-AUC at fixed alpha over the grid (outer folds only)
    mar = ~is_mor
    Xm, sim = X[np.isin(si, np.where(mar)[0])], si[np.isin(si, np.where(mar)[0])]
    remap = {old: new for new, old in enumerate(np.where(mar)[0])}
    sim = np.array([remap[s] for s in sim])
    Lm = LOCO(Xm, sim, ctry[mar], lab[mar])
    best, besta = -1, None
    for a in A_GRID[::-1]:
        sc = np.concatenate([Lm.outer[c].site_scores(lab[mar][Lm.outer[c].train_sites], a) for c in Lm.countries])
        tl = np.concatenate([lab[mar][Lm.outer[c].test_sites] for c in Lm.countries])
        tc = np.concatenate([ctry[mar][Lm.outer[c].test_sites] for c in Lm.countries])
        keep = tl >= 0
        v = wc_auc(sc[keep], tl[keep], tc[keep])[0]
        if v > best + 1e-12: best, besta = v, a
    f = Fold(X, si, tr, te)
    sc = f.site_scores(lab[tr], besta)
    yl = labm[te]
    a_obs = auc(sc, yl)
    perm = np.array([auc(sc, rng.permutation(yl)) for _ in range(10000)])
    mor_rows.append(dict(arm=arm, alpha=besta, auc_file=a_obs, p_perm=(1 + (perm >= a_obs).sum()) / 10001,
                         n_files=len(te), n_healthy=int(yl.sum())))
    print("Moreton", arm, round(a_obs, 3), flush=True)
mor = pd.DataFrame(mor_rows); mor.to_csv(f"{RES}/moreton_transfer.csv", index=False)

# ---------------------------------------------------------------- P3 restored placement
rest = []
for arm in ["UBM", "PERM", "HAND_MAX", "HAND_ECO", "SURF", "UBM+HAND_MAX"]:
    s = sites[sites.arm == arm]
    for c, g in s.groupby("country"):
        R = g[g.label == -1]
        if not len(R): continue
        mh, md = g[g.label == 1].score.mean(), g[g.label == 0].score.mean()
        lo, hi = min(mh, md), max(mh, md)
        between_sites = ((R.score > lo) & (R.score < hi)).mean()
        rest.append(dict(arm=arm, country=c, H_mean=mh, D_mean=md, R_mean=R.score.mean(), n_R=len(R),
                         R_mean_between=bool(lo < R.score.mean() < hi), frac_R_sites_between=between_sites,
                         R_side="H" if abs(R.score.mean() - mh) < abs(R.score.mean() - md) else "D",
                         H_above_D=bool(mh > md)))
rest = pd.DataFrame(rest); rest.to_csv(f"{RES}/restored_placement.csv", index=False)
print(rest.to_string(), flush=True)

# ---------------------------------------------------------------- K0 positive control (day vs night)
k0 = []
for arm in ["UBM", "PERM", "HAND_MAX", "HAND_ECO", "SURF", "ROUTE_A", "UBM_PR"]:
    hr = clips.hour.values
    day = (hr >= 10) & (hr <= 15); night = (hr >= 22) | (hr <= 3)
    mask = primary & (day | night)
    idx = np.where(mask)[0]; idx = idx[available(arm, idx)]
    X = ARMS[arm](idx).astype(np.float64)
    # unit = (site, day/night); label day=1
    unit = [f"{s}|{'d' if day[i] else 'n'}" for s, i in zip(clips.skey.values[idx], idx)]
    units = sorted(set(unit)); um = {u: j for j, u in enumerate(units)}
    ui = np.array([um[u] for u in unit])
    uc = np.array([clips.country.values[idx][ui == j][0] for j in range(len(units))])
    ul = np.array([1 if u.endswith("|d") else 0 for u in units])
    aucs = []
    for c in np.unique(uc):
        f = Fold(X, ui, np.where(uc != c)[0], np.where(uc == c)[0])
        cs = np.concatenate([f.clip_scores(ul[f.train_sites], 1.0, j) for j in f.test_sites])
        cl = np.concatenate([np.full((ui == j).sum(), ul[j]) for j in f.test_sites])
        aucs.append(auc(cs, cl))
    k0.append(dict(arm=arm, day_night_auc_mean=float(np.nanmean(aucs)), **{f"auc_{c}": a for c, a in zip(np.unique(uc), aucs)}))
k0 = pd.DataFrame(k0); k0.to_csv(f"{RES}/k0_positive_control.csv", index=False)
print(k0.to_string(), flush=True)

# ---------------------------------------------------------------- K3 site-ID decodability
from sklearn.decomposition import PCA
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import balanced_accuracy_score
k3 = []
for arm in ["UBM", "PERM", "HAND_MAX", "HAND_ECO", "SURF"]:
    accs = []
    for c in sorted(set(clips.country[primary]) - {"moreton"}):
        mask = primary & (clips.country.values == c) & np.isin(clips.cls.values, ["H", "D"])
        idx = np.where(mask)[0]; idx = idx[available(arm, idx)]
        X = ARMS[arm](idx).astype(np.float64); y = clips.skey.values[idx]; sh = clips.shard.values[idx]
        # split by shard rank within site: first selected shard -> train, second -> test
        rank = np.array([sorted(set(sh[y == s])).index(v) if len(set(sh[y == s])) > 1 else -1 for s, v in zip(y, sh)])
        tr, te = rank == 0, rank == 1
        if len(set(y[tr])) < 2 or te.sum() == 0: continue
        sc = StandardScaler().fit(X[tr]); Xt, Xe = sc.transform(X[tr]), sc.transform(X[te])
        if X.shape[1] > 50:
            p = PCA(50, random_state=0).fit(Xt); Xt, Xe = p.transform(Xt), p.transform(Xe)
        clf = LogisticRegression(max_iter=2000, C=1.0).fit(Xt, y[tr])
        k = len(set(y)); ba = balanced_accuracy_score(y[te], clf.predict(Xe))
        accs.append((c, (ba - 1 / k) / (1 - 1 / k)))
    k3.append(dict(arm=arm, site_id_norm_mean=np.mean([a for _, a in accs]), **{f"sid_{c}": a for c, a in accs}))
k3 = pd.DataFrame(k3); k3.to_csv(f"{RES}/k3_site_id.csv", index=False)
print(k3.to_string(), flush=True)

# ---------------------------------------------------------------- K4 drop-one-country
def _k4_job(ca):
    c, arm = ca
    return c, arm, run_arm(arm, primary & (clips.country.values != c), nnull=0)[0]["wc_auc"]
K4C = sorted(set(clips.country[primary]) - {"moreton"}); K4A = ["UBM", "HAND_MAX", "PERM", "UBM+HAND_MAX", "SURF"]
with ProcessPoolExecutor(NPROC, mp_context=mp.get_context("fork")) as ex:
    res4 = list(ex.map(_k4_job, [(c, a) for c in K4C for a in K4A]))
k4 = []
for c in K4C:
    rr = {a: v for cc, a, v in res4 if cc == c}
    k4.append(dict(dropped=c, **{f"wc_{k}": v for k, v in rr.items()}, ubm_minus_handmax=rr["UBM"] - rr["HAND_MAX"]))
k4 = pd.DataFrame(k4); k4.to_csv(f"{RES}/k4_drop_country.csv", index=False)
print(k4.to_string(), flush=True)

# ---------------------------------------------------------------- K4b hour-only, T6 boat noise
logb = E[clips.eco_i.values, 7]
p95 = clips.assign(lb=logb).groupby("skey").lb.transform(lambda x: np.percentile(x, 95)).values
quiet = logb <= p95
JOBS = [("K4b_hour_only_all_countries", a) for a in ["UBM", "HAND_MAX", "HAND_ECO", "SURF"]] + \
       [("T6_boat_noise_dropped", a) for a in ["UBM", "HAND_MAX", "PERM", "SURF"]]
def _sens_job(j):
    name, arm = j
    mask = clips.in_hour.values if name.startswith("K4b") else (primary & quiet)
    r = run_arm(arm, mask, nnull=200, seed=name)[0]
    return dict(analysis=name, **{k: r[k] for k in ["arm", "n_clips", "wc_auc", "pooled_auc", "p_null", "null_99"]})
with ProcessPoolExecutor(NPROC, mp_context=mp.get_context("fork")) as ex:
    sens = list(ex.map(_sens_job, JOBS))
sens = pd.DataFrame(sens); sens.to_csv(f"{RES}/sensitivity.csv", index=False)
print(sens.to_string(), flush=True)

# ---------------------------------------------------------------- verdict inputs
M_ = main.set_index("arm")
summary = dict(
    n_null=NNULL,
    UBM_wc=M_.loc["UBM", "wc_auc"], UBM_p=M_.loc["UBM", "p_null"], null_99=M_.loc["UBM", "null_99"],
    P0_pass=bool(M_.loc["UBM", "p_null"] < 0.01),
    P1=fam[0], P1b=fam[1], P1c=fam[2],
    P2_pass=bool(mor.set_index("arm").loc["UBM", "auc_file"] > 0.65 and
                 mor.set_index("arm").loc["UBM", "auc_file"] > mor.set_index("arm").loc["HAND_MAX", "auc_file"]),
    P3_pass=bool(rest[rest.arm == "UBM"].R_mean_between.all() and len(rest[rest.arm == "UBM"]) == 3),
    K0_UBM=float(k0.set_index("arm").loc["UBM", "day_night_auc_mean"]),
    K1_fires=bool(M_.loc["HAND_MAX", "wc_auc"] >= M_.loc["UBM", "wc_auc"]),
    K2_fires=bool(mor.set_index("arm").loc["UBM", "auc_file"] < 0.6 or
                  mor.set_index("arm").loc["UBM", "auc_file"] < mor.set_index("arm").loc["HAND_MAX", "auc_file"]),
    K3_ratio=float(k3.set_index("arm").loc["UBM", "site_id_norm_mean"] / max(1e-9, k3.set_index("arm").loc["HAND_MAX", "site_id_norm_mean"])),
    K5_signs=[float(M_.loc["UBM", "wc_auc"]), float(M_.loc["ROUTE_A", "wc_auc"])],
    K6_ubm_minus_pr=float(M_.loc["UBM", "wc_auc"] - M_.loc["UBM_PR", "wc_auc"]),
    T1_level_ge_ubm=bool(M_.loc["LEVEL", "wc_auc"] >= M_.loc["UBM", "wc_auc"]),
)
json.dump(summary, open(f"{RES}/summary.json", "w"), indent=1, default=float)
print(json.dumps(summary, indent=1, default=float))
