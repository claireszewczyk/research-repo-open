"""analyze.py [--dry] [--nnull N]: W3 cross-lab sleep analysis, exactly as pre-registered (docs/preregistration.md).
Stage 1 fit: LOLO predictions for every arm -> results/oof_<arm>.npz
Stage 2 stats: kappa tests, bootstrap, permutation, per-lab, per-stage F1, kill tests K1-K5 -> results/summary.json"""
import json
import os
import sys
import time
import warnings
from concurrent.futures import ProcessPoolExecutor

import numpy as np

warnings.filterwarnings("ignore")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
DRY = "--dry" in sys.argv
NNULL = int(sys.argv[sys.argv.index("--nnull") + 1]) if "--nnull" in sys.argv else (6 if DRY else 200)
NBOOT = 200 if DRY else 2000
RES = "DATA_DIR/w3/results" + ("/dry" if DRY else "")
WORK = "DATA_DIR/data/work_w3"
os.makedirs(RES, exist_ok=True)
LABS = ["BOAS", "HMC", "ZAN", "SURREY"]
STAGES = ["W", "N1", "N2", "N3", "REM"]
TUNE_PER_NIGHT, NULL_PER_NIGHT, K1_PER_NIGHT = 60, 100, 60
GRID = [("lin", 0.01), ("lin", 0.1), ("lin", 1.0), ("hgb", 15), ("hgb", 31)]
FEATS = ["hand", "hand_u", "ubm", "ubm_u", "ubmpc", "perm"]
PRIMARY = {"HAND": ["hand"], "UBM": ["ubm"], "PERM": ["perm"], "UBM+HAND": ["ubm", "hand"], "PERM+HAND": ["perm", "hand"]}
DERIVED = {  # arm: (features, parent arm whose per-fold choice is reused)
    "HAND+T": (["hand", "T"], "HAND"), "UBM+HAND+T": (["ubm", "hand", "T"], "UBM+HAND"),
    "HAND_u": (["hand_u"], "HAND"), "UBM_u+HAND_u": (["ubm_u", "hand_u"], "UBM+HAND"),
    "UBMpc+HAND": (["ubmpc", "hand"], "UBM+HAND")}


# ------------------------------------------------------------------ data
def load_real():
    import glob
    cols = {k: [] for k in FEATS + ["y", "t_hours", "t_frac"]}
    lab, night, hmc_lp, prms = [], [], [], []
    for f in sorted(glob.glob(f"{WORK}/*/*.npz")):
        z = np.load(f, allow_pickle=False)
        n = len(z["y"])
        for k in cols:
            cols[k].append(z[k])
        lab += [str(z["lab"])] * n
        night += [f"{z['lab']}/{z['unit']}"] * n
        hmc_lp += [str(z["hmc_lp"])] * n
        prms.append(z["proc_rms"])
    d = {k: np.concatenate(v) for k, v in cols.items()}
    d["T"] = np.stack([d["t_hours"], d["t_frac"]], 1).astype(np.float32)
    d.update(lab=np.array(lab), night=np.array(night), hmc_lp=np.array(hmc_lp), proc_rms=np.concatenate(prms))
    return d


def load_synth(seed=0):
    """Synthetic data with a known small UBM-over-HAND gain and a lab shift, for the dry run."""
    rng = np.random.default_rng(seed)
    nights = {"BOAS": 20, "HMC": 24, "ZAN": 12, "SURREY": 8}
    rows = []
    W8, W2 = rng.normal(0, 1, (5, 8)), rng.normal(0, 1, (5, 2))
    for lab, nn in nights.items():
        shift = rng.normal(0, 0.5, 8)
        for i in range(nn):
            y = np.repeat(rng.choice(5, 30, p=[.2, .1, .4, .15, .15]), 4)
            rows.append((lab, f"{lab}/n{i}", y, shift))
    d = {k: [] for k in FEATS + ["y", "t_hours", "t_frac", "lab", "night", "hmc_lp"]}
    for lab, nid, y, shift in rows:
        n = len(y)
        onehot = np.eye(5)[y]
        lat = onehot @ W8 + rng.normal(0, 1.6, (n, 8)) + shift
        extra = onehot @ W2 + rng.normal(0, 1.5, (n, 2))
        d["hand"].append(np.hstack([lat, rng.normal(0, 1, (n, 22))]))
        d["hand_u"].append(d["hand"][-1] + rng.normal(0, .1, (n, 30)))
        d["ubm"].append(np.hstack([lat[:, :4] + rng.normal(0, 1, (n, 4)), extra, rng.normal(0, 1, (n, 26))]))
        d["ubm_u"].append(d["ubm"][-1] + rng.normal(0, .1, (n, 32)))
        d["ubmpc"].append(np.hstack([d["ubm"][-1], rng.normal(0, 1, (n, 32))]))
        d["perm"].append(rng.normal(0, 1, (n, 32)) + onehot @ rng.normal(0, .3, (5, 32)))
        d["y"].append(y); d["t_hours"].append(np.linspace(0, 8, n)); d["t_frac"].append(np.linspace(0, 1, n))
        d["lab"] += [lab] * n; d["night"] += [nid] * n
        d["hmc_lp"] += [("35" if int(nid.split("/n")[1]) % 2 else "128") if lab == "HMC" else "na"] * n
    out = {k: (np.concatenate(v) if k in FEATS + ["y", "t_hours", "t_frac"] else np.array(v)) for k, v in d.items()}
    for k in FEATS:
        out[k] = out[k].astype(np.float32)
    out["T"] = np.stack([out["t_hours"], out["t_frac"]], 1).astype(np.float32)
    out["proc_rms"] = np.ones((len(out["y"]), 4), np.float32)
    return out


def X_of(d, parts):
    return np.hstack([d[p] for p in parts]).astype(np.float32)


# ------------------------------------------------------------------ models
def make(choice, seed=0):
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    fam, p = choice
    if fam == "lin":
        return make_pipeline(StandardScaler(), LogisticRegression(C=p, class_weight="balanced", max_iter=2000))
    return HistGradientBoostingClassifier(max_iter=300, learning_rate=0.1, max_leaf_nodes=p, l2_regularization=1.0,
                                          early_stopping=True, validation_fraction=0.1, n_iter_no_change=20,
                                          class_weight="balanced", random_state=seed)


def kappa_cm(cm):
    n = cm.sum()
    if n == 0:
        return np.nan
    po = np.trace(cm) / n
    pe = (cm.sum(0) * cm.sum(1)).sum() / n ** 2
    return (po - pe) / (1 - pe) if pe < 1 else np.nan


def cm_of(y, p):
    return np.bincount(y * 5 + p, minlength=25).reshape(5, 5)


def kappa(y, p):
    return kappa_cm(cm_of(y, p))


def subsample(idx, nights, per, seed):
    rng = np.random.default_rng(seed)
    out = []
    for n in np.unique(nights[idx]):
        ii = idx[nights[idx] == n]
        out.append(ii if len(ii) <= per else np.sort(rng.choice(ii, per, replace=False)))
    return np.concatenate(out)


def predict_proba_full(m, X):
    p = m.predict_proba(X)
    out = np.zeros((len(X), 5), np.float32)
    out[:, m.classes_ if hasattr(m, "classes_") else m[-1].classes_] = p
    return out


def tune(X, y, lab, night, tr_idx, seed):
    """Inner leave-one-lab-out over the training labs on <=60 epochs/night; pick by pooled kappa."""
    sub = subsample(tr_idx, night, TUNE_PER_NIGHT, seed)
    best, bc, scores = -np.inf, None, {}
    for ch in GRID:
        yy, pp = [], []
        for L_ in np.unique(lab[sub]):
            itr, ite = sub[lab[sub] != L_], sub[lab[sub] == L_]
            m = make(ch).fit(X[itr], y[itr])
            yy.append(y[ite]); pp.append(np.argmax(predict_proba_full(m, X[ite]), 1))
        k = kappa(np.concatenate(yy), np.concatenate(pp))
        scores[str(ch)] = k
        if k > best:
            best, bc = k, ch
    return bc, scores


def fit_fold(args):
    arm, parts, test_lab, choice, seed = args
    import os as _o
    _o.environ["OMP_NUM_THREADS"] = "1"
    ck = f"{RES}/fits/{arm}__{test_lab}.npz"  # checkpoint (deviation D6)
    if _o.path.exists(ck):
        z = np.load(ck, allow_pickle=True)
        return arm, test_lab, tuple(z["choice"].tolist()), z["scores"].item(), z["te"], z["pr"]
    d = DATA
    X = X_of(d, parts)
    tr = np.where(d["lab"] != test_lab)[0]; te = np.where(d["lab"] == test_lab)[0]
    scores = None
    if choice is None:
        choice, scores = tune(X, d["y"], d["lab"], d["night"], tr, seed)
    m = make(choice).fit(X[tr], d["y"][tr])
    pr = predict_proba_full(m, X[te])
    _o.makedirs(f"{RES}/fits", exist_ok=True)
    np.savez(ck + ".tmp.npz", choice=np.array(choice, dtype=object), scores=np.array(scores, dtype=object), te=te, pr=pr)
    _o.replace(ck + ".tmp.npz", ck)
    return arm, test_lab, choice, scores, te, pr


def run_arms(arms, parent_choice=None, workers=3):
    jobs = []
    for arm, parts in arms.items():
        for L_ in LABS:
            ch = None if parent_choice is None else parent_choice[(arm, L_)]
            jobs.append((arm, parts, L_, ch, 0))
    out, choices, tunes = {}, {}, {}
    with ProcessPoolExecutor(workers, initializer=_init, initargs=(DRY,)) as ex:
        for arm, L_, ch, sc, te, pr in ex.map(fit_fold, jobs):
            out.setdefault(arm, np.zeros((len(DATA["y"]), 5), np.float32))[te] = pr
            choices[(arm, L_)] = ch; tunes[(arm, L_)] = sc
            print(time.strftime("%H:%M:%S"), "fit", arm, L_, ch, flush=True)
    return out, choices, tunes


DATA = None


def _init(dry):
    global DATA
    DATA = load_synth() if dry else load_real()


# ------------------------------------------------------------------ stats
def night_cms(y, pred, night_codes, nn):
    cms = np.zeros((nn, 25), np.int64)
    np.add.at(cms, (night_codes, y * 5 + pred), 1)
    return cms.reshape(nn, 5, 5)


def paired(cmA, cmB, lab_of_night, rng, nboot=NBOOT, nperm=2000):
    """cmA/cmB (nights,5,5). Returns diff, bootstrap CI (night-cluster, stratified by lab), one-sided perm p."""
    kA, kB = kappa_cm(cmA.sum(0)), kappa_cm(cmB.sum(0))
    diff = kA - kB
    labs = np.unique(lab_of_night)
    groups = [np.where(lab_of_night == l)[0] for l in labs]
    bs = np.empty(nboot)
    for b in range(nboot):
        w = np.zeros(len(cmA))
        for g in groups:
            np.add.at(w, rng.choice(g, len(g), replace=True), 1)
        bs[b] = kappa_cm(np.tensordot(w, cmA, 1)) - kappa_cm(np.tensordot(w, cmB, 1))
    cnt = 0
    for _ in range(nperm):
        s = rng.random(len(cmA)) < 0.5
        a = cmA[~s].sum(0) + cmB[s].sum(0); b = cmB[~s].sum(0) + cmA[s].sum(0)
        cnt += (kappa_cm(a) - kappa_cm(b)) >= diff
    return dict(kA=kA, kB=kB, diff=diff, ci95=[float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))],
                p_one_sided=(cnt + 1) / (nperm + 1), boot=bs)


def holm(p):
    p = np.asarray(p, float); o = np.argsort(p); adj = np.empty_like(p); run = 0
    for r, i in enumerate(o):
        run = max(run, (len(p) - r) * p[i]); adj[i] = min(1, run)
    return adj


def f1s(y, p):
    from sklearn.metrics import f1_score
    return f1_score(y, p, labels=range(5), average=None)


def lab_id_probe(d, feat, mask, seed=0):
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import balanced_accuracy_score
    from sklearn.model_selection import GroupKFold
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    idx = subsample(np.where(mask)[0], d["night"], K1_PER_NIGHT, seed)
    X, yl, g = d[feat][idx], d["lab"][idx], d["night"][idx]
    pred = np.empty(len(idx), dtype=object)
    for tr, te in GroupKFold(5).split(X, yl, g):
        m = make_pipeline(StandardScaler(), LogisticRegression(C=1.0, class_weight="balanced", max_iter=2000)).fit(X[tr], yl[tr])
        pred[te] = m.predict(X[te])
    return float(balanced_accuracy_score(yl, pred.astype(str)))


def null_rep(args):
    rep, = args
    from sklearn.discriminant_analysis import LinearDiscriminantAnalysis as LDA
    from sklearn.preprocessing import StandardScaler
    d = DATA
    rng = np.random.default_rng(1000 + rep)
    idx = NULL_IDX
    y = d["y"].copy()
    if rep >= 0:  # rep -1 = real labels
        for n in np.unique(d["night"][idx]):
            ii = idx[d["night"][idx] == n]
            L_ = len(ii); s = rng.integers(max(1, L_ // 10), max(2, L_ - L_ // 10))
            y[ii] = np.roll(y[ii], s)
    out = {}
    for arm, parts in (("HAND", ["hand"]), ("UBM+HAND", ["ubm", "hand"])):
        X = X_of(d, parts)
        pred = np.zeros(len(y), int)
        for L_ in LABS:
            tr, te = idx[d["lab"][idx] != L_], idx[d["lab"][idx] == L_]
            sc = StandardScaler().fit(X[tr])
            m = LDA(solver="lsqr", shrinkage="auto").fit(sc.transform(X[tr]), y[tr])
            pred[te] = m.predict(sc.transform(X[te]))
        out[arm] = kappa(y[idx], pred[idx])
    return rep, out


NULL_IDX = None


def _init_null(dry):
    global DATA, NULL_IDX
    DATA = load_synth() if dry else load_real()
    NULL_IDX = subsample(np.arange(len(DATA["y"])), DATA["night"], NULL_PER_NIGHT, 7)


def jsonable(o):
    if isinstance(o, dict):
        return {str(k): jsonable(v) for k, v in o.items() if k != "boot"}
    if isinstance(o, (list, tuple)):
        return [jsonable(v) for v in o]
    if isinstance(o, np.ndarray):
        return o.tolist()
    if isinstance(o, (np.floating, np.integer)):
        return o.item()
    return o


# ------------------------------------------------------------------ main
def main():
    global DATA
    t0 = time.time()
    _init(DRY)
    d = DATA
    y = d["y"]
    nights, ncode = np.unique(d["night"], return_inverse=True)
    lab_of_night = np.array([n.split("/")[0] for n in nights])
    print("rows", len(y), "nights", len(nights), {l: int((lab_of_night == l).sum()) for l in LABS},
          "class counts", np.bincount(y, minlength=5).tolist(), flush=True)
    S = dict(n_rows=int(len(y)), n_nights={l: int((lab_of_night == l).sum()) for l in LABS},
             class_counts={l: np.bincount(y[d["lab"] == l], minlength=5).tolist() for l in LABS})
    # Stage 1: fit
    oof_path = f"{RES}/oof_predictions.npz"
    if os.path.exists(oof_path) and not DRY:
        z = np.load(oof_path, allow_pickle=True)
        probs = {k[2:]: z[k] for k in z.files if k.startswith("P_")}
        choices = json.load(open(f"{RES}/model_choices.json"))
        choices = {tuple(k.split("|")): tuple(v) for k, v in choices["choices"].items()}
    else:
        probs, choices, tunes = run_arms(PRIMARY)
        par = {(a, L_): choices[(p, L_)] for a, (_, p) in DERIVED.items() for L_ in LABS}
        p2, c2, _ = run_arms({a: f for a, (f, _) in DERIVED.items()}, par, workers=1)
        probs.update(p2); choices.update(c2)
        np.savez_compressed(oof_path, y=y, night=d["night"], lab=d["lab"], **{f"P_{k}": v for k, v in probs.items()})
        json.dump(dict(choices={f"{a}|{l}": list(c) for (a, l), c in choices.items()},
                       inner_tuning={f"{a}|{l}": s for (a, l), s in tunes.items()}),
                  open(f"{RES}/model_choices.json", "w"), indent=1, default=str)
    print("fits done", round(time.time() - t0), "s", flush=True)
    pred = {k: np.argmax(v, 1) for k, v in probs.items()}
    cms = {k: night_cms(y, p, ncode, len(nights)) for k, p in pred.items()}
    rng = np.random.default_rng(2026)
    # scores
    from sklearn.metrics import balanced_accuracy_score, f1_score
    S["scores"] = {k: dict(kappa_pooled=kappa(y, p), macro_f1=float(f1_score(y, p, average="macro")),
                           bal_acc=float(balanced_accuracy_score(y, p)),
                           kappa_by_lab={l: kappa(y[d["lab"] == l], p[d["lab"] == l]) for l in LABS},
                           f1_by_stage=dict(zip(STAGES, f1s(y, p).round(4).tolist())))
                   for k, p in pred.items()}
    S["model_choices"] = {f"{a}|{l}": list(c) for (a, l), c in choices.items()}
    # confirmatory family
    T = {}
    T["H1_UBM+HAND_vs_HAND"] = paired(cms["UBM+HAND"], cms["HAND"], lab_of_night, rng)
    T["H2_UBM_vs_HAND"] = paired(cms["UBM"], cms["HAND"], lab_of_night, rng)
    T["H3_UBM_vs_PERM"] = paired(cms["UBM"], cms["PERM"], lab_of_night, rng)
    adj = holm([T[k]["p_one_sided"] for k in T])
    for k, a in zip(T, adj):
        T[k]["p_holm"] = float(a)
    S["confirmatory"] = T
    # per-lab deltas (descriptive) and replication rule
    S["per_lab_delta_H1"] = {}
    for l in LABS:
        m = lab_of_night == l
        S["per_lab_delta_H1"][l] = paired(cms["UBM+HAND"][m], cms["HAND"][m], lab_of_night[m], rng, nboot=NBOOT, nperm=500)
    # secondary
    sec = {}
    sec["UBMpc+HAND_vs_HAND"] = paired(cms["UBMpc+HAND"], cms["HAND"], lab_of_night, rng)
    f1d, f1ci, f1p = {}, {}, {}
    nb = 1000 if not DRY else 100
    groups = [np.where(lab_of_night == l)[0] for l in LABS]
    night_rows = [np.where(ncode == i)[0] for i in range(len(nights))]
    fA, fB = f1s(y, pred["UBM+HAND"]), f1s(y, pred["HAND"])
    bs = np.empty((nb, 5))
    for b in range(nb):
        pick = np.concatenate([rng.choice(g, len(g)) for g in groups])
        rows = np.concatenate([night_rows[i] for i in pick])
        bs[b] = f1s(y[rows], pred["UBM+HAND"][rows]) - f1s(y[rows], pred["HAND"][rows])
    for i, s in enumerate(STAGES):
        f1d[s] = float(fA[i] - fB[i]); f1ci[s] = [float(np.percentile(bs[:, i], 2.5)), float(np.percentile(bs[:, i], 97.5))]
        f1p[s] = float(2 * min((bs[:, i] <= 0).mean(), (bs[:, i] >= 0).mean()))
    sec["per_stage_F1_UBM+HAND_minus_HAND"] = dict(diff=f1d, ci95=f1ci, p_boot_two_sided=f1p,
                                                   p_holm=dict(zip(STAGES, holm(list(f1p.values())).tolist())))
    S["secondary"] = sec
    # kill tests
    K = {}
    # K2 time of night
    k2 = paired(cms["UBM+HAND+T"], cms["HAND+T"], lab_of_night, rng)
    pn = []
    for i in range(len(nights)):
        a, b = kappa_cm(cms["UBM+HAND+T"][i]), kappa_cm(cms["HAND+T"][i])
        if np.isfinite(a) and np.isfinite(b):
            pn.append(a - b)
    pn = np.array(pn)
    flips = np.array([(np.where(rng.random(len(pn)) < .5, -1, 1) * pn).mean() for _ in range(2000)])
    k2["within_night"] = dict(n=len(pn), mean=float(pn.mean()), median=float(np.median(pn)),
                              frac_positive=float((pn > 0).mean()), p_signflip_one_sided=float(((flips >= pn.mean()).sum() + 1) / 2001))
    K["K2_time_of_night"] = k2
    # K3 PERM
    k3 = paired(cms["PERM+HAND"], cms["HAND"], lab_of_night, rng)
    d1b, dpb = T["H1_UBM+HAND_vs_HAND"]["boot"], k3["boot"]
    # joint bootstrap of (Δ1 - ΔP): recompute with shared resamples
    bs = np.empty(NBOOT)
    for b in range(NBOOT):
        w = np.zeros(len(nights))
        for g in groups:
            np.add.at(w, rng.choice(g, len(g)), 1)
        kH = kappa_cm(np.tensordot(w, cms["HAND"], 1))
        bs[b] = (kappa_cm(np.tensordot(w, cms["UBM+HAND"], 1)) - kH) - (kappa_cm(np.tensordot(w, cms["PERM+HAND"], 1)) - kH)
    k3["delta1_minus_deltaP"] = dict(diff=T["H1_UBM+HAND_vs_HAND"]["diff"] - k3["diff"],
                                     ci95=[float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))])
    K["K3_PERM"] = k3
    # K4 filter
    k4 = paired(cms["UBM_u+HAND_u"], cms["HAND_u"], lab_of_night, rng)
    hmc_lp_night = np.array([d["hmc_lp"][ncode == i][0] for i in range(len(nights))])
    sub = {}
    for g in ("35", "128"):
        m = (lab_of_night == "HMC") & (hmc_lp_night == g)
        if m.sum() >= 2:
            sub[g] = paired(cms["UBM+HAND"][m], cms["HAND"][m], lab_of_night[m], rng, nperm=500)
    if len(sub) == 2:
        bd = sub["35"]["boot"] - sub["128"]["boot"]
        k4["hmc_subgroup_delta1"] = dict(lp35=sub["35"], lp128=sub["128"], diff=sub["35"]["diff"] - sub["128"]["diff"],
                                         ci95_approx_independent=[float(np.percentile(bd, 2.5)), float(np.percentile(bd, 97.5))])
    K["K4_unfiltered"] = k4
    # K1 site fingerprint
    allm = np.ones(len(y), bool); n2 = y == 2
    K["K1_lab_id"] = dict(all_epochs=dict(UBM=lab_id_probe(d, "ubm", allm), HAND=lab_id_probe(d, "hand", allm),
                                          PERM=lab_id_probe(d, "perm", allm)),
                          N2_only=dict(UBM=lab_id_probe(d, "ubm", n2), HAND=lab_id_probe(d, "hand", n2)))
    K["K1_lab_id"]["flag"] = bool(K["K1_lab_id"]["all_epochs"]["UBM"] - K["K1_lab_id"]["all_epochs"]["HAND"] >= 0.05)
    print("K1 done", flush=True)
    # K5 null
    with ProcessPoolExecutor(3, initializer=_init_null, initargs=(DRY,)) as ex:
        res = dict(ex.map(null_rep, [(r,) for r in range(-1, NNULL)]))
    real = res.pop(-1)
    nd = np.array([r["UBM+HAND"] - r["HAND"] for r in res.values()])
    nk = {a: np.array([r[a] for r in res.values()]) for a in ("HAND", "UBM+HAND")}
    rd = real["UBM+HAND"] - real["HAND"]
    K["K5_shuffled_label_null"] = dict(n=len(nd), real_LDA=real, real_LDA_delta=rd, null_delta_mean=float(nd.mean()),
                                       null_delta_p95=float(np.percentile(nd, 95)),
                                       null_kappa_mean={a: float(v.mean()) for a, v in nk.items()},
                                       null_kappa_p95={a: float(np.percentile(v, 95)) for a, v in nk.items()},
                                       p_null=float(((nd >= rd).sum() + 1) / (len(nd) + 1)))
    np.save(f"{RES}/null_deltas.npy", nd)
    S["kill_tests"] = K
    # verdict per pre-registered rules
    h1 = T["H1_UBM+HAND_vs_HAND"]
    sig = h1["p_holm"] < 0.05 and h1["ci95"][0] > 0
    reasons = []
    killed = []
    if sig:
        if k2["diff"] < 0.5 * h1["diff"] or k2["ci95"][0] <= 0 or k2["within_night"]["mean"] <= 0:
            killed.append("K2 time-of-night")
        if k3["delta1_minus_deltaP"]["ci95"][0] <= 0:
            killed.append("K3 PERM")
        if k4["diff"] <= 0:
            killed.append("K4 unfiltered sign flip")
    null_ok = K["K5_shuffled_label_null"]["p_null"] < 0.05
    pos_labs = [l for l in LABS if S["per_lab_delta_H1"][l]["diff"] > 0]
    if len(set(lab_of_night)) < 3:
        v = "BLOCKED"
    elif not sig or not null_ok:
        v = "NULL"; reasons.append("H1 not significant after Holm / CI includes 0" if not sig else "K5 null not passed")
    elif killed:
        v = "KILLED"; reasons += killed
    else:
        strong = (h1["diff"] >= 0.02 and len(pos_labs) >= 3 and "HMC" in pos_labs and not K["K1_lab_id"]["flag"]
                  and k4["ci95"][0] > 0 and not ("hmc_subgroup_delta1" in k4 and (k4["hmc_subgroup_delta1"]["ci95_approx_independent"][0] > 0 or k4["hmc_subgroup_delta1"]["ci95_approx_independent"][1] < 0)))
        v = "STRONG" if strong else "WEAK"
    S["verdict_by_rule"] = dict(verdict=v, reasons=reasons, labs_with_positive_delta=pos_labs)
    S["proc_rms_by_lab"] = {l: np.round(np.median(d["proc_rms"][d["lab"] == l], 0), 3).tolist() for l in LABS}
    S["runtime_s"] = round(time.time() - t0)
    json.dump(jsonable(S), open(f"{RES}/summary.json", "w"), indent=1)
    print(json.dumps(jsonable(dict(verdict=S["verdict_by_rule"], H=T)), indent=1)[:3000])


if __name__ == "__main__":
    main()
