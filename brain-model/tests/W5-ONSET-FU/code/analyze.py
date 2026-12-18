"""W5 sleep onset follow-up (W4 analysis code; changes marked W5): all models, tests and kill tests (see docs/preregistration.md).
usage: analyze.py cv DS [ARM ...]   -> results/arms/DS_ARM.npz  (out-of-fold scores, chosen C per fold)
       analyze.py null DS FAM START END -> results/null/DS_FAM_REP.json (shuffled-label null reps; FAM = A logistic, B GBM)
       analyze.py report            -> results/all_results.json, results/*.csv, results/tables.md"""
import sys, os, glob, json, time, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import roc_auc_score, balanced_accuracy_score
from sklearn.model_selection import GroupKFold

DRY = os.environ.get("DRY") == "1"  # dry run: stages shuffled within night, outputs to scratch
R = os.environ.get("DRY_OUT", "/tmp/w4dry") if DRY else f"{C.ROOT}/results"; os.makedirs(f"{R}/arms", exist_ok=True); os.makedirs(f"{R}/null", exist_ok=True)
CGRID = [float(c) for c in np.logspace(-4, 3, 15)]  # W5: wide grid fixed in the preregistration
DSETS = os.environ.get("DSETS", "ds005207,ds007181,hmc").split(",")
PRIMARY = ["ds005207", "ds007181"]  # W5: Holm families over these two; HMC = replication
GBM_GRID = [(lr, nl) for lr in (0.05, 0.1) for nl in (15, 31)]  # W5 co-primary baseline grid
NPC = 32
_D = {}

def load(ds):
    if ds in _D: return _D[ds]
    files = sorted(glob.glob(f"{C.CACHE}/{ds}/*.npz"))
    if DRY: files = files[:int(os.environ.get("DRY_N", "7"))]
    P = [np.load(f, allow_pickle=False) for f in files]
    d = {"subj": np.concatenate([np.repeat(os.path.basename(f)[:-4], len(p["stage"])) for f, p in zip(files, P)])}
    for k in ("stage", "onset", "idx", "hours", "tnight", "sel5", "w5", "in_trans", "hand", "handz", "periphz", "alphaz",
              "emb_small", "emb_base", "emb_perm", "mask_noeye"):
        d[k] = np.concatenate([p[k] for p in P])
    # noeye embeddings only exist where mask_noeye (all W/N1 and transition epochs): fill the rest with nan
    ne = np.full((len(d["stage"]), 768), np.nan, np.float32); ne[d["mask_noeye"]] = np.concatenate([p["emb_noeye"] for p in P]); d["emb_noeye"] = ne
    if "mask_shared" in P[0].files:  # W5: not built
        sh = np.full((len(d["stage"]), 768), np.nan, np.float32); m = np.concatenate([p["mask_shared"] for p in P])
        sh[m] = np.concatenate([p["emb_shared"] for p in P]); d["emb_shared"] = sh
    if DRY:
        rng = np.random.default_rng(123)
        for n in np.unique(d["subj"]):
            i = np.where(d["subj"] == n)[0]; d["stage"][i] = d["stage"][rng.permutation(i)]
    d["hand_names"] = list(P[0]["hand_names"]); d["periph_names"] = list(P[0]["periph_names"]); d["alpha_names"] = list(P[0]["alpha_names"])
    d["files"] = files  # compact tokens (attention arms) are loaded on demand: memory
    d["eeg_hand"] = list(P[0]["eeg_hand"]); d["nights"] = [os.path.basename(f)[:-4] for f in files]
    t = np.column_stack([d["hours"], d["tnight"]]); d["time"] = np.column_stack([t, t ** 2]).astype(np.float32)
    _D[ds] = d; return d

def hz_cols(d, pred):
    return [i for i, n in enumerate(d["hand_names"]) if pred(n)]

def features(d, arm):
    """Feature matrix for a linear arm (all selected epochs)."""
    hn = d["hand_names"]
    eog = hz_cols(d, lambda n: n.startswith("eog")); emg = hz_cols(d, lambda n: n.startswith("emg"))
    alph = hz_cols(d, lambda n: ("alpha" in n) or n.endswith("rel_alpha") or n.endswith("logpow_alpha") or n.endswith("_paf"))
    pe = [i for i, n in enumerate(d["periph_names"]) if n.startswith("eog")]; pm = [i for i, n in enumerate(d["periph_names"]) if n.startswith("emg")]
    blocks = {"hand": d["hand"], "handz": d["handz"], "small": d["emb_small"], "base": d["emb_base"], "perm": d["emb_perm"],
              "noeye": d["emb_noeye"], "periph": d["periphz"], "alpha": d["alphaz"], "time": d["time"],
              "eog": np.column_stack([d["handz"][:, eog], d["periphz"][:, pe]]),
              "emg": np.column_stack([d["handz"][:, emg], d["periphz"][:, pm]]),
              "alphaonly": np.column_stack([d["handz"][:, alph], d["alphaz"]]),
              "hh": np.column_stack([d["hand"], d["handz"]])}  # W5: GBM-HAND input (raw + per-night z)
    if "emb_shared" in d:  # D10 exploratory: HMC channel set inside ds007181
        h4 = [i for i, n in enumerate(hn) if n.split("_")[0] in ("F4", "C4", "C3", "O2") and not n.startswith("coh")]
        sb = [i for i, n in enumerate(hn) if n.split("_")[0] not in d["eeg_hand"] and not n.startswith("coh")]
        blocks["hand4z"] = d["handz"][:, h4 + sb]; blocks["shared"] = d["emb_shared"]
    return np.column_stack([blocks[b] for b in arm.split("+")]).astype(np.float64)

LIN_ARMS = ["hand", "handz", "small", "base", "perm", "noeye", "base+handz", "small+handz", "perm+handz", "noeye+handz",
            "handz+periph", "base+handz+periph", "handz+alpha", "base+handz+alpha", "eog", "emg", "eog+emg", "alphaonly",
            "time", "handz+time", "base+handz+time"]
ATTN_ARMS = ["attn_base", "attn_perm", "attn_base+handz", "attn_perm+handz"]

def folds_of(subj, k=5, seed=0):
    u = np.unique(subj); rng = np.random.default_rng(seed); perm = {s: i for i, s in enumerate(rng.permutation(u))}
    gi = np.array([perm[s] for s in subj]); return list(GroupKFold(k).split(np.zeros(len(subj)), groups=gi))

def fit_lr(X, y, Cv, multi=False):
    sc = StandardScaler().fit(X)
    m = LogisticRegression(C=Cv, class_weight="balanced", max_iter=3000).fit(sc.transform(X), y)
    if multi: return lambda Z: m.predict_proba(sc.transform(Z))
    return lambda Z: m.decision_function(sc.transform(Z))

def tune(X, y, g, multi=False):
    best, bc = -np.inf, CGRID[0]
    inner = list(GroupKFold(3).split(X, y, g))
    for Cv in CGRID:
        s = np.zeros((len(y), 5)) if multi else np.zeros(len(y))
        for tr, te in inner: s[te] = fit_lr(X[tr], y[tr], Cv, multi)(X[te])
        v = roc_auc_score(y, s, multi_class="ovr", average="macro", labels=np.arange(5)) if multi else roc_auc_score(y, s)
        if v > best: best, bc = v, Cv
    return bc

def wn_setup(d):
    wn = np.isin(d["stage"], ["W", "N1"]); y = (d["stage"] == "N1").astype(int); return wn, y

def cv_lin(ds, arm, Cs=None, y_override=None):
    """Wake-vs-N1: train on W/N1 of training nights, score every selected epoch of test nights."""
    d = load(ds); X = features(d, arm); wn, y = wn_setup(d)
    if y_override is not None: y = y_override
    ok = np.isfinite(X).all(1)
    F = folds_of(d["subj"]); out = np.full(len(y), np.nan); chosen = []
    for k, (tr, te) in enumerate(F):
        trw = tr[wn[tr] & ok[tr]]; te = te[ok[te]]
        Cv = Cs[k] if Cs is not None else tune(X[trw], y[trw], d["subj"][trw])
        chosen.append(Cv); out[te] = fit_lr(X[trw], y[trw], Cv)(X[te])
    return out, chosen

def cv_attn(ds, arm):
    import torch, torch.nn as nn
    d = load(ds); wn, y = wn_setup(d); key = "comp_base" if "base" in arm else "comp_perm"
    T = np.concatenate([np.load(f)[key] for f in d["files"]])
    H = d["handz"].astype(np.float32) if "+handz" in arm else None
    F = folds_of(d["subj"]); out = np.full(len(y), np.nan)
    torch.set_num_threads(int(os.environ.get("ATTN_THREADS", "1")))
    for tr, te in F:
        trw = tr[wn[tr]]; torch.manual_seed(0); rng = np.random.default_rng(0)
        D = T.shape[2]; heads = 4; hd = 0 if H is None else H.shape[1]
        hm, hs = (H[trw].mean(0), H[trw].std(0) + 1e-6) if H is not None else (0, 1)
        class Head(nn.Module):
            def __init__(s):
                super().__init__(); s.ln = nn.LayerNorm(D); s.q = nn.Parameter(torch.randn(heads, D) * D ** -0.5)
                s.drop = nn.Dropout(0.1); s.out = nn.Linear(heads * D + hd, 2)
            def forward(s, t, h=None):
                t = s.ln(t); a = torch.softmax(torch.einsum("ntd,hd->nht", t, s.q) * D ** -0.5, -1)
                z = torch.einsum("nht,ntd->nhd", a, t).reshape(len(t), -1)
                if h is not None: z = torch.cat([z, h], 1)
                return s.out(s.drop(z))
        net = Head(); opt = torch.optim.AdamW(net.parameters(), lr=1e-3, weight_decay=1e-2)
        cnt = np.bincount(y[trw], minlength=2).astype(float); w = len(trw) / (2 * cnt)
        lossf = nn.CrossEntropyLoss(weight=torch.tensor(w, dtype=torch.float32))
        Xtr = torch.from_numpy(np.asarray(T[trw], np.float32)); ytr = torch.from_numpy(y[trw].astype(np.int64))
        Htr = torch.from_numpy((H[trw] - hm) / hs) if H is not None else None
        net.train()
        for ep in range(30):
            order = rng.permutation(len(trw))
            for i in range(0, len(order), 256):
                b = order[i:i + 256]; opt.zero_grad()
                loss = lossf(net(Xtr[b], None if Htr is None else Htr[b]), ytr[b]); loss.backward(); opt.step()
        net.eval()
        with torch.no_grad():
            for i in range(0, len(te), 1024):
                ii = te[i:i + 1024]; L = torch.log_softmax(net(torch.from_numpy(np.asarray(T[ii], np.float32)),
                                                              None if H is None else torch.from_numpy((H[ii] - hm) / hs)), -1).numpy()
                out[ii] = L[:, 1] - L[:, 0]
    return out, []

def cv_stage5(ds, arm):
    d = load(ds); X = features(d, arm); s5 = d["sel5"]; ymap = {s: i for i, s in enumerate(C.STAGES)}
    y = np.array([ymap[s] for s in d["stage"]]); F = folds_of(d["subj"]); out = np.full((len(y), 5), np.nan); chosen = []
    for tr, te in F:
        trs = tr[s5[tr]]; Cv = tune(X[trs], y[trs], d["subj"][trs], multi=True); chosen.append(Cv)
        out[te] = fit_lr(X[trs], y[trs], Cv, multi=True)(X[te])
    return out, chosen

def cv_hgb(ds, arm):
    """D8 exploratory: HistGradientBoosting (fixed settings) on a linear arm's features."""
    from sklearn.ensemble import HistGradientBoostingClassifier
    d = load(ds); X = features(d, arm); wn, y = wn_setup(d); ok = np.isfinite(X).all(1)
    out = np.full(len(y), np.nan)
    for tr, te in folds_of(d["subj"]):
        trw = tr[wn[tr] & ok[tr]]; te = te[ok[te]]
        m = HistGradientBoostingClassifier(max_iter=300, learning_rate=0.05, max_leaf_nodes=31, l2_regularization=1.0,
                                           early_stopping=True, validation_fraction=0.1, n_iter_no_change=20,
                                           class_weight="balanced", random_state=0).fit(X[trw], y[trw])
        out[te] = m.decision_function(X[te])
    return out, []

def _gbm(lr, nl):
    from sklearn.ensemble import HistGradientBoostingClassifier
    return HistGradientBoostingClassifier(max_iter=500, learning_rate=lr, max_leaf_nodes=nl, l2_regularization=1.0, min_samples_leaf=20,
                                          early_stopping=True, validation_fraction=0.1, n_iter_no_change=20,
                                          class_weight="balanced", random_state=0)

_PC = {}
def pcs_for_fold(d, ds, k, tr_wn, te):
    """W5: first NPC principal components of standardised UBM-base token means, fitted on training nights' W/N1 epochs."""
    from sklearn.decomposition import PCA
    key = (ds, k)
    if key not in _PC:
        E = d["emb_base"].astype(np.float64); sc = StandardScaler().fit(E[tr_wn]); pca = PCA(NPC, random_state=0).fit(sc.transform(E[tr_wn]))
        _PC[key] = pca.transform(sc.transform(E)).astype(np.float64)
    Z = _PC[key]; return Z

def gbm_X(d, ds, arm, k, trw, te):
    X = features(d, "hh")
    if arm.endswith("+pc32"): X = np.column_stack([X, pcs_for_fold(d, ds, k, trw, te)])
    return X

def cv_gbm(ds, arm, params=None, y_override=None):
    """W5 co-primary: tuned HistGradientBoosting on HAND+HANDz (gbm_hh) or HAND+HANDz+UBM-base PC32 (gbm_hh+pc32).
    Hyperparameters by inner 3-fold night-grouped CV (pooled AUC) over GBM_GRID; or fixed per fold (params) for the null."""
    d = load(ds); wn, y = wn_setup(d)
    if y_override is not None: y = y_override
    out = np.full(len(y), np.nan); chosen = []
    for k, (tr, te) in enumerate(folds_of(d["subj"])):
        trw = tr[wn[tr]]; X = gbm_X(d, ds, arm, k, trw, te)
        if params is not None: gi = int(params[k])
        else:
            inner = list(GroupKFold(3).split(X[trw], y[trw], d["subj"][trw])); best = -np.inf; gi = 0
            for j, (lr, nl) in enumerate(GBM_GRID):
                s_ = np.zeros(len(trw))
                for a, b in inner: s_[b] = _gbm(lr, nl).fit(X[trw][a], y[trw][a]).decision_function(X[trw][b])
                v = roc_auc_score(y[trw], s_)
                if v > best: best, gi = v, j
        chosen.append(gi); out[te] = _gbm(*GBM_GRID[gi]).fit(X[trw], y[trw]).decision_function(X[te])
    return out, chosen

def run_arm(ds, arm):
    p = f"{R}/arms/{ds}_{arm}.npz"
    if os.path.exists(p): return
    t0 = time.time()
    if arm.startswith("attn"): s, Cs = cv_attn(ds, arm)
    elif arm.startswith("stage5_"): s, Cs = cv_stage5(ds, arm[7:])
    elif arm.startswith("hgb_"): s, Cs = cv_hgb(ds, arm[4:])
    elif arm.startswith("gbm_"): s, Cs = cv_gbm(ds, arm)
    else: s, Cs = cv_lin(ds, arm)
    C.atomic_savez(p, score=s, C=np.array(Cs, float)); print(ds, arm, f"{time.time()-t0:.0f}s", flush=True)

# ---------------- statistics ----------------
def night_auc(d, s, mask=None):
    wn, y = wn_setup(d); m = wn & np.isfinite(s) if mask is None else (wn & np.isfinite(s) & mask)
    out = {}
    for n in d["nights"]:
        i = m & (d["subj"] == n)
        if (y[i] == 1).sum() >= 1 and (y[i] == 0).sum() >= 1: out[n] = roc_auc_score(y[i], s[i])
    return pd.Series(out)

def signflip(x, n=10000, seed=0):
    x = np.asarray(x); rng = np.random.default_rng(seed); obs = x.mean()
    null = (rng.choice([-1, 1], (n, len(x))) * x).mean(1); return float((1 + (null >= obs).sum()) / (n + 1))

def boot(x, n=5000, seed=0):
    x = np.asarray(x); rng = np.random.default_rng(seed); b = x[rng.integers(0, len(x), (n, len(x)))].mean(1)
    return [float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))]

def compare(a, b):
    j = a.index.intersection(b.index); dlt = (a[j] - b[j]).values
    return {"gain": float(dlt.mean()), "ci95": boot(dlt), "p_signflip_1s": signflip(dlt), "n": int(len(j)),
            "sd": float(dlt.std(ddof=1)), "per_night": dict(zip(j, dlt.round(5).tolist()))}

def holm(p):
    p = np.asarray(p, float); o = np.argsort(p); adj = np.empty_like(p); run = 0
    for r, i in enumerate(o): run = max(run, (len(p) - r) * p[i]); adj[i] = min(1, run)
    return adj.tolist()

def null_rep(ds, rep, CsA, CsB):
    d = load(ds); wn, y = wn_setup(d); rng = np.random.default_rng(1000 + rep); yp = y.copy()
    for n in d["nights"]:
        i = np.where(wn & (d["subj"] == n))[0]; yp[i] = y[rng.permutation(i)]
    sa, _ = cv_lin(ds, "base+handz", CsA, yp); sb, _ = cv_lin(ds, "handz", CsB, yp)
    def mauc(s):
        v = []
        for n in d["nights"]:
            i = wn & (d["subj"] == n); v.append(roc_auc_score(yp[i], s[i]))
        return np.array(v)
    return float((mauc(sa) - mauc(sb)).mean())

def null_rep_gbm(ds, rep, PA, PB):
    """W5 family B null: same within-night permutation scheme as family A (seed 1000+rep), both GBMs refitted with per-fold params."""
    d = load(ds); wn, y = wn_setup(d); rng = np.random.default_rng(1000 + rep); yp = y.copy()
    for n in d["nights"]:
        i = np.where(wn & (d["subj"] == n))[0]; yp[i] = y[rng.permutation(i)]
    sa, _ = cv_gbm(ds, "gbm_hh+pc32", PA, yp); sb, _ = cv_gbm(ds, "gbm_hh", PB, yp)
    v = []
    for n in d["nights"]:
        i = wn & (d["subj"] == n); v.append(roc_auc_score(yp[i], sa[i]) - roc_auc_score(yp[i], sb[i]))
    return float(np.mean(v))

def transitions(d, n):
    i = np.where(d["subj"] == n)[0]; ix = d["idx"][i]; st = dict(zip(ix, d["stage"][i])); pos = dict(zip(ix, i))
    tr = [e for e in ix if st[e] == "N1" and all(st.get(e - k) == "W" for k in range(1, 5))]
    return tr, pos

def onset_latency(d, s, thr):
    res = {}
    for n in d["nights"]:
        tr, pos = transitions(d, n); lat = []
        for e in tr:
            ks = [k for k in range(-10, 11) if (e + k) in pos and (e + k + 1) in pos]
            hit = [k for k in ks if s[pos[e + k]] > thr and s[pos[e + k + 1]] > thr]
            lat.append(hit[0] if hit else 11)
        if lat: res[n] = float(np.mean(lat))
    return pd.Series(res)

def weighted_f1_n1(d, P):
    out = {}; s5 = d["sel5"]; pred = np.argmax(np.nan_to_num(P, nan=-1), 1)
    for n in d["nights"]:
        i = s5 & (d["subj"] == n) & np.isfinite(P).all(1); w = d["w5"][i]; t = d["stage"][i] == "N1"; p = pred[i] == 1
        tp, fp, fn = (w * (t & p)).sum(), (w * (~t & p)).sum(), (w * (t & ~p)).sum()
        out[n] = 2 * tp / (2 * tp + fp + fn) if (2 * tp + fp + fn) > 0 else np.nan
    return pd.Series(out).dropna()

def time_matched_mask(d):
    m = np.zeros(len(d["stage"]), bool)
    for n in d["nights"]:
        i = np.where(d["subj"] == n)[0]; n1 = [j for j in i if d["stage"][j] == "N1"]; w = [j for j in i if d["stage"][j] == "W"]
        used = set()
        for j in n1:
            cand = [(abs(d["onset"][k] - d["onset"][j]), k) for k in w if k not in used and abs(d["onset"][k] - d["onset"][j]) <= 1800]
            if cand:
                k = min(cand)[1]; used.add(k); m[j] = m[k] = True
    return m

def c_edges(Cs):
    Cs = [float(c) for c in Cs]
    return {"at_min": int(sum(np.isclose(c, CGRID[0]) for c in Cs)), "at_max": int(sum(np.isclose(c, CGRID[-1]) for c in Cs))}

def add_null(res_f, ds, fam):
    nulls = [json.load(open(f))["gain"] for f in glob.glob(f"{R}/null/{ds}_{fam}_*.json")]
    if nulls and res_f:
        res_f["null_n"] = len(nulls); res_f["null_p"] = float((1 + np.sum(np.array(nulls) >= res_f["gain"])) / (len(nulls) + 1))
        res_f["null_q95"] = float(np.percentile(nulls, 95)); res_f["null_mean"] = float(np.mean(nulls))
    return nulls

def report():
    """W5 report: families A (logistic) and B (GBM), Holm over PRIMARY; secondaries Holm over 6; W4 kill tests; mechanical verdict."""
    A = {"generated": time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime()), "C_grid": CGRID, "gbm_grid": GBM_GRID}; rows = []; nullrows = []
    for ds in DSETS:
        if not glob.glob(f"{C.CACHE}/{ds}/*.npz"): continue
        d = load(ds); S = {}; arms = {}
        for f in glob.glob(f"{R}/arms/{ds}_*.npz"):
            arm = os.path.basename(f)[len(ds) + 1:-4]; arms[arm] = np.load(f)
        res = {"n_nights": len(d["nights"]), "n_W": int((d["stage"] == "W").sum()), "n_N1": int((d["stage"] == "N1").sum())}
        wn, y = wn_setup(d)
        for arm, z in arms.items():
            Ce = c_edges(z["C"]) if (not arm.startswith(("gbm_", "hgb_", "attn"))) and len(z["C"]) else {}
            if arm.startswith("stage5_"):
                rows.append({"dataset": ds, "arm": arm, "C_per_fold": " ".join(f"{c:g}" for c in z["C"]), **Ce}); continue
            S[arm] = night_auc(d, z["score"]); ok = wn & np.isfinite(z["score"])
            rows.append({"dataset": ds, "arm": arm, "within_night_auc": S[arm].mean(), "pooled_auc": roc_auc_score(y[ok], z["score"][ok]),
                         "n_nights": len(S[arm]), "C_per_fold": " ".join(f"{c:g}" for c in z["C"]) if not arm.startswith("gbm_") else "",
                         "gbm_params_per_fold": " ".join(str(GBM_GRID[int(c)]) for c in z["C"]) if arm.startswith("gbm_") else "", **Ce})
        res["auc"] = {k: float(v.mean()) for k, v in S.items()}
        g = lambda a, b: compare(S[a], S[b]) if a in S and b in S else None
        res["famA"] = g("base+handz", "handz"); res["primary"] = res["famA"]
        res["famB"] = g("gbm_hh+pc32", "gbm_hh")
        res["best_vs_best"] = g("base+handz", "gbm_hh")
        for fam, key in (("A", "famA"), ("B", "famB")):
            for v in add_null(res[key], ds, fam): nullrows.append({"dataset": ds, "family": fam, "gain": v})
        res["gains"] = {f"{a} vs {b}": g(a, b) for a, b in [
            ("small+handz", "handz"), ("perm+handz", "handz"), ("noeye+handz", "handz"), ("base+handz", "perm+handz"),
            ("base+handz", "small+handz"), ("base+handz+periph", "handz+periph"), ("base+handz+alpha", "handz+alpha"),
            ("base+handz+time", "handz+time"), ("handz", "hand"), ("base", "perm"), ("base", "small"),
            ("handz+periph", "handz"), ("handz+alpha", "handz"), ("handz", "alphaonly"), ("base", "alphaonly"),
            ("gbm_hh", "handz"), ("gbm_hh+pc32", "handz"), ("base+handz", "gbm_hh"), ("gbm_hh+pc32", "gbm_hh"),
            ("gbm_hh+pc32", "base+handz"), ("base", "gbm_hh"), ("base", "handz")] if a in S and b in S}
        K = {}; pg = res["famA"]
        if pg:
            pp = res["gains"].get("perm+handz vs handz"); bp = res["gains"].get("base+handz vs perm+handz")
            if pp and bp: K["K1_perm"] = {"perm_gain": pp["gain"], "base_gain": pg["gain"], "base_minus_perm": bp["gain"], "p": bp["p_signflip_1s"],
                                          "fires": bool(pp["gain"] >= 0.5 * pg["gain"] or bp["gain"] < 0.005 or bp["p_signflip_1s"] >= 0.05)}
            ne = res["gains"].get("noeye+handz vs handz")
            if ne: K["K2_eye"] = {"noeye_gain": ne["gain"], "full_gain": pg["gain"], "ratio": ne["gain"] / pg["gain"] if pg["gain"] else None,
                                  "fires": bool(ne["gain"] < 0.5 * pg["gain"])}
            for kk, key in (("K3_periph", "base+handz+periph vs handz+periph"), ("K4_alpha", "base+handz+alpha vs handz+alpha")):
                v = res["gains"].get(key)
                if v: K[kk] = {"gain": v["gain"], "ci95": v["ci95"], "ci_includes_0": bool(v["ci95"][0] <= 0)}
            tm = time_matched_mask(d)
            if "base+handz" in arms and "handz" in arms:
                a_, b_ = night_auc(d, arms["base+handz"]["score"], tm), night_auc(d, arms["handz"]["score"], tm); c = compare(a_, b_)
                tv = res["auc"].get("time"); tg = res["gains"].get("base+handz+time vs handz+time")
                K["K5_time"] = {"matched_gain": c["gain"], "matched_ci95": c["ci95"], "matched_n_epochs": int(tm.sum()), "time_only_auc": tv,
                                "gain_with_time": tg["gain"] if tg else None, "gain_with_time_ci95": tg["ci95"] if tg else None,
                                "fires": bool((c["ci95"][0] <= 0 < pg["ci95"][0]) or (tv is not None and tv >= 0.75 and tg and tg["ci95"][0] <= 0))}
            dl = pd.Series(pg["per_night"]).sort_values(ascending=False)
            K["K6_top5"] = {"gain_without_top5": float(dl.iloc[5:].mean()), "fires": bool(dl.iloc[5:].mean() <= 0)}
            K["eog_only_auc"], K["emg_only_auc"], K["eog_emg_auc"], K["alpha_only_auc"], K["time_only_auc"] = (res["auc"].get(k) for k in ("eog", "emg", "eog+emg", "alphaonly", "time"))
        res["kill"] = K
        if "base+handz" in arms and "handz" in arms:
            stable_w = (d["stage"] == "W") & ~d["in_trans"]; lat = {}
            for arm in ("handz", "base+handz"):
                s = arms[arm]["score"]; thr = np.percentile(s[stable_w & np.isfinite(s)], 90); lat[arm] = onset_latency(d, s, thr)
            j = lat["handz"].index.intersection(lat["base+handz"].index); dl = (lat["handz"][j] - lat["base+handz"][j])
            from scipy.stats import wilcoxon
            try: pw = float(wilcoxon(dl.values, alternative="greater").pvalue) if (dl != 0).any() else 1.0
            except ValueError: pw = 1.0
            res["S1_onset"] = {"n_nights": int(len(j)), "n_transitions": int(sum(len(transitions(d, n)[0]) for n in j)),
                               "latency_handz": float(lat["handz"][j].mean()), "latency_base_handz": float(lat["base+handz"][j].mean()),
                               "shift_epochs_base_earlier": float(dl.mean()), "ci95": boot(dl.values), "p_wilcoxon_1s": pw}
        if "stage5_base+handz" in arms and "stage5_handz" in arms:
            fa, fb = weighted_f1_n1(d, arms["stage5_base+handz"]["score"]), weighted_f1_n1(d, arms["stage5_handz"]["score"])
            c = compare(fa, fb); c.pop("per_night"); res["S2_N1_F1"] = {"f1_handz": float(fb.mean()), "f1_base_handz": float(fa.mean()), **c}
        s3 = res["gains"].get("base+handz vs small+handz")
        if s3: res["S3_base_vs_small"] = {k: v for k, v in s3.items() if k != "per_night"}
        A[ds] = res
    P = [ds for ds in PRIMARY if ds in A]
    for key in ("famA", "famB"):
        ph = holm([A[ds][key]["p_signflip_1s"] if A[ds].get(key) else 1.0 for ds in P])
        for ds, p_ in zip(P, ph):
            F = A[ds].get(key)
            if F: F["p_holm"] = p_; F["passes"] = bool(p_ < 0.05 and F["ci95"][0] > 0 and F["gain"] >= 0.010 and F.get("null_p", 1) < 0.05)
        for ds in [x for x in A if x in DSETS and x not in PRIMARY]:  # replication: unadjusted
            F = A[ds].get(key)
            if F: F["p_holm"] = None; F["passes_unadjusted"] = bool(F["p_signflip_1s"] < 0.05 and F["ci95"][0] > 0 and F["gain"] >= 0.010 and F.get("null_p", 1) < 0.05)
    sp, keys = [], []
    for ds in P:
        for s_, pk in (("S1_onset", "p_wilcoxon_1s"), ("S2_N1_F1", "p_signflip_1s"), ("S3_base_vs_small", "p_signflip_1s")):
            if s_ in A[ds]: sp.append(A[ds][s_][pk]); keys.append((ds, s_))
    for (ds, s_), p_ in zip(keys, holm(sp) if sp else []):
        A[ds][s_]["p_holm"] = p_; A[ds][s_]["passes"] = bool(p_ < 0.05)
    # mechanical verdict (preregistered rules)
    passA = [ds for ds in P if A[ds].get("famA", {}) and A[ds]["famA"].get("passes")]
    passB = [ds for ds in P if A[ds].get("famB", {}) and A[ds]["famB"].get("passes")]
    fired = []
    for ds in passA:
        K = A[ds]["kill"]
        for k in ("K1_perm", "K2_eye", "K5_time", "K6_top5"):
            if K.get(k, {}).get("fires"): fired.append(f"{ds}:{k}")
    for k in ("K3_periph", "K4_alpha"):
        if passA and all(A[ds]["kill"].get(k, {}).get("ci_includes_0") for ds in passA): fired.append(f"{'+'.join(passA)}:{k}")
    sec = any(A[ds].get(s_, {}).get("passes") for ds in P for s_ in ("S1_onset", "S2_N1_F1", "S3_base_vs_small"))
    if len(P) < 2: v = "INCOMPLETE"
    elif not passA: v = "NULL"
    elif fired: v = "KILLED"
    elif len(passA) == 2 and len(passB) == 2 and sec: v = "STRONG"
    else: v = "WEAK"
    A["verdict_mechanical"] = {"verdict": v, "famA_pass": passA, "famB_pass": passB, "kills_fired": fired, "any_secondary_pass": bool(sec)}
    pd.DataFrame(rows).sort_values(["dataset", "within_night_auc"], ascending=[True, False]).to_csv(f"{R}/arm_table.csv", index=False)
    pd.DataFrame(nullrows).to_csv(f"{R}/null_gains.csv", index=False)
    C.atomic_json(f"{R}/all_results.json", A)
    print(json.dumps({"verdict": A["verdict_mechanical"], **{ds: {k: {kk: vv for kk, vv in (A[ds].get(k) or {}).items() if kk != "per_night"} for k in ("famA", "famB", "best_vs_best")} for ds in DSETS if ds in A}}, indent=1, default=float))

W5_LIN = ["handz", "base+handz", "small+handz", "perm+handz", "noeye+handz", "handz+periph", "base+handz+periph", "handz+alpha",
          "base+handz+alpha", "time", "handz+time", "base+handz+time", "hand", "small", "base", "perm", "eog", "emg", "eog+emg", "alphaonly"]

if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "cv":
        ds = sys.argv[2]; arms = sys.argv[3:] or (W5_LIN + ["gbm_hh", "gbm_hh+pc32", "stage5_handz", "stage5_base+handz"])
        for a in arms: run_arm(ds, a)
    elif cmd == "null":
        ds, fam, a, b = sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5])
        if fam == "A":
            PA = list(np.load(f"{R}/arms/{ds}_base+handz.npz")["C"]); PB = list(np.load(f"{R}/arms/{ds}_handz.npz")["C"]); fn = null_rep
        else:
            PA = list(np.load(f"{R}/arms/{ds}_gbm_hh+pc32.npz")["C"]); PB = list(np.load(f"{R}/arms/{ds}_gbm_hh.npz")["C"]); fn = null_rep_gbm
        for rep in range(a, b):
            p = f"{R}/null/{ds}_{fam}_{rep:03d}.json"
            if os.path.exists(p): continue
            t0 = time.time(); C.atomic_json(p, {"rep": rep, "gain": fn(ds, rep, PA, PB)}); print(ds, fam, rep, f"{time.time()-t0:.0f}s", flush=True)
    elif cmd == "report":
        report()
