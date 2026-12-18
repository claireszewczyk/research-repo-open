"""W3 mouse sleep across labs: all pre-registered analyses (docs/preregistration.md).
Usage: analysis.py OUT.json [--nnull 200]. Reads $WORK/{mouse,rat}.npz, cached embeddings and HAND arrays."""
import json, os, sys, time
import numpy as np
from joblib import Parallel, delayed
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import cohen_kappa_score, f1_score, make_scorer, roc_auc_score, balanced_accuracy_score
from sklearn.model_selection import GridSearchCV, GroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import HistGradientBoostingClassifier
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from w3lib import WORK, SWEEP, POS_PRIMARY, zscore_by, holm
from scipy import signal

OUT = sys.argv[1]
NNULL = int(sys.argv[sys.argv.index("--nnull") + 1]) if "--nnull" in sys.argv else 200
CGRID = [0.01, 0.1, 1.0]
NSUB = 15000
T0 = time.time()
log = lambda *a: print(f"[{time.time() - T0:7.0f}s]", *a, flush=True)
KAPPA = make_scorer(cohen_kappa_score)


def lr(C=1.0):
    return make_pipeline(StandardScaler(), LogisticRegression(C=C, max_iter=2000))


def choose_C(X, y, g, seed=0):
    rng = np.random.default_rng(seed); s = rng.choice(len(y), min(NSUB, len(y)), replace=False)
    gs = GridSearchCV(lr(), {"logisticregression__C": CGRID}, cv=GroupKFold(3), scoring=KAPPA, n_jobs=3)
    gs.fit(X[s], y[s], groups=g[s]); return gs.best_params_["logisticregression__C"]


def loso(X, y, g, lab, model="lr"):
    """Leave-one-lab-out. Returns predicted class, log-probs (n,3), and the C chosen per fold."""
    pred = np.zeros(len(y), int); L = np.zeros((len(y), 3)); Cs = {}
    for l in np.unique(lab):
        te = lab == l; tr = ~te
        if model == "lr":
            C = choose_C(X[tr], y[tr], g[tr]); Cs[str(l)] = C; m = lr(C).fit(X[tr], y[tr])
        else:
            m = HistGradientBoostingClassifier(max_iter=200, learning_rate=0.1, random_state=0).fit(X[tr], y[tr])
        P = m.predict_proba(X[te]); L[te] = np.log(np.clip(P, 1e-9, 1)); pred[te] = P.argmax(1)
    return pred, L, Cs


def per_mouse(y, pred, g, trans):
    res = {}
    for s in np.unique(g):
        m = g == s; yy, pp = y[m], pred[m]
        f1s = f1_score(yy, pp, labels=[0, 1, 2], average=None, zero_division=0)
        present = [c for c in (0, 1, 2) if (yy == c).any()]
        t, st = m & (trans == 1), m & (trans == 0)
        res[s] = dict(kappa=float(cohen_kappa_score(yy, pp)) if len(set(yy) | set(pp)) > 1 else 0.0,
                      macro_f1=float(f1_score(yy, pp, labels=present, average="macro", zero_division=0)),
                      f1_W=float(f1s[0]) if (yy == 0).any() else np.nan, f1_NREM=float(f1s[1]) if (yy == 1).any() else np.nan,
                      f1_REM=float(f1s[2]) if (yy == 2).any() else np.nan,
                      acc_trans=float((y[t] == pred[t]).mean()) if t.sum() >= 5 else np.nan,
                      acc_stable=float((y[st] == pred[st]).mean()) if st.sum() >= 5 else np.nan,
                      kappa_WN=float(cohen_kappa_score(yy[yy < 2], np.where(pp[yy < 2] == 2, -1, pp[yy < 2]))) if ((yy == 0).any() and (yy == 1).any()) else np.nan)
    return res


def paired(a, b, metric="kappa", n=2000, seed=0):
    keys = sorted(k for k in a if k in b and np.isfinite(a[k][metric]) and np.isfinite(b[k][metric]))
    d = np.array([a[k][metric] - b[k][metric] for k in keys]); rng = np.random.default_rng(seed)
    bs = np.array([d[rng.integers(0, len(d), len(d))].mean() for _ in range(n)])
    return dict(diff=float(d.mean()), ci=[float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))],
                p_one_sided=max(float((bs <= 0).mean()), 1.0 / n), n=len(d))


def mean_metric(r, metric="kappa"):
    v = [x[metric] for x in r.values() if np.isfinite(x[metric])]; return float(np.mean(v))


def spec_feats(x, sf=128.0):
    f, p = signal.welch(np.asarray(x, np.float64), fs=sf, nperseg=256, axis=-1)
    return np.log(np.stack([p[:, (f >= lo) & (f < lo + 1)].sum(1) for lo in np.arange(0.5, 45, 1.0)], 1) + 1e-12)


def main():
    M = np.load(f"{WORK}/mouse.npz"); y, g, lab, trans = M["y"], M["sub"], M["lab"], M["trans"]
    rec = np.array([f"{a}_{b}" for a, b in zip(g, M["run"])])
    he, hm = np.load(f"{WORK}/mouse_hand_eeg.npy"), np.load(f"{WORK}/mouse_hand_emg.npy")
    HAND_raw = np.hstack([he, hm]); HAND = np.hstack([HAND_raw, zscore_by(HAND_raw, rec)])
    HANDeeg = np.hstack([he, zscore_by(he, rec)])
    sp = spec_feats(M["eeg_raw"]); SPEC = np.hstack([sp, zscore_by(sp, rec)])
    E = lambda n: np.load(f"{WORK}/emb_{n}.npy")
    U, P = E(f"mouse_ubm_{POS_PRIMARY}"), E(f"mouse_perm_{POS_PRIMARY}")
    U2 = E(f"mouse_ubm2ch_{POS_PRIMARY}")
    R = dict(n_windows=int(len(y)), n_mice=int(len(set(g))), labs={str(l): int(len(set(g[lab == l]))) for l in np.unique(lab)},
             class_counts={str(c): int((y == c).sum()) for c in (0, 1, 2)}, n_trans=int(trans.sum()), runs={}, tests={})
    sets = {"HAND": HAND, "UBM": U, "PERM": P, "UBM+HAND": np.hstack([U, HAND]), "PERM+HAND": np.hstack([P, HAND]),
            "SPEC+HAND": np.hstack([SPEC, HAND]), "UBM+SPEC+HAND": np.hstack([U, SPEC, HAND]),
            "UBM2ch+HAND": np.hstack([U2, HAND]), "UBM2ch": U2,
            "HANDz": zscore_by(HAND_raw, rec), "UBM+HANDz": np.hstack([U, zscore_by(HAND_raw, rec)]),
            "HANDeeg": HANDeeg, "UBM+HANDeeg": np.hstack([U, HANDeeg]), "PERM+HANDeeg": np.hstack([P, HANDeeg])}
    for pos in SWEEP:
        if pos != POS_PRIMARY: sets[f"UBM@{pos}+HAND"] = np.hstack([E(f"mouse_ubm_{pos}"), HAND]); sets[f"UBM@{pos}"] = E(f"mouse_ubm_{pos}")
    pm, Cs = {}, {}
    RESUME = "--resume" in sys.argv and os.path.exists(OUT.replace(".json", "_per_mouse.json"))
    if RESUME:  # deviation 6: reuse per-mouse results and per-fold C from the killed run (logs/analysis_run1.log)
        import ast, re
        pm = json.load(open(OUT.replace(".json", "_per_mouse.json")))
        for line in open(os.path.join(os.path.dirname(OUT), "..", "logs", "analysis_run1.log")):
            m = re.match(r"\[\s*\d+s\] (\S+) ([\d.]+) ([\d.]+) (\{.*\})$", line.strip())
            if m: Cs[m.group(1)] = ast.literal_eval(m.group(4))
        for name in pm:
            if name.startswith("GBM"):
                R["runs"][name] = dict(kappa=mean_metric(pm[name]), macro_f1=mean_metric(pm[name], "macro_f1")); continue
            R["runs"][name] = dict(kappa=mean_metric(pm[name]), macro_f1=mean_metric(pm[name], "macro_f1"), f1_REM=mean_metric(pm[name], "f1_REM"),
                                   pooled_kappa=float("nan"), C=Cs.get(name),
                                   per_lab_kappa={str(l): float(np.mean([pm[name][s]["kappa"] for s in set(g[lab == l])])) for l in np.unique(lab)})
        log("resumed", len(pm), "feature sets; C known for", len(Cs))
    for name, X in ({} if RESUME else sets).items():
        pred, L, C = loso(X, y, g, lab); pm[name] = per_mouse(y, pred, g, trans); Cs[name] = C
        R["runs"][name] = dict(kappa=mean_metric(pm[name]), macro_f1=mean_metric(pm[name], "macro_f1"),
                               f1_REM=mean_metric(pm[name], "f1_REM"), pooled_kappa=float(cohen_kappa_score(y, pred)), C=C,
                               per_lab_kappa={str(l): float(np.mean([pm[name][s]["kappa"] for s in set(g[lab == l])])) for l in np.unique(lab)})
        log(name, R["runs"][name]["kappa"], R["runs"][name]["macro_f1"], C)
        if name in ("HAND", "UBM+HAND", "PERM+HAND"): np.save(f"{WORK}/pred_{name}.npy", pred)
    for name, X in ([] if RESUME else [("GBM:HAND", HAND), ("GBM:UBM+HAND", np.hstack([U, HAND]))]):
        pred, L, _ = loso(X, y, g, lab, model="gbm"); pm[name] = per_mouse(y, pred, g, trans)
        R["runs"][name] = dict(kappa=mean_metric(pm[name]), macro_f1=mean_metric(pm[name], "macro_f1")); log(name, R["runs"][name])
    if not RESUME: json.dump({k: v for k, v in pm.items()}, open(OUT.replace(".json", "_per_mouse.json"), "w"), default=float)

    T = R["tests"]
    # primary family (Holm): P1 UBM+HAND > HAND, P2 UBM+HAND > PERM+HAND, P3 rats (below)
    T["P1_UBM+HAND_vs_HAND_kappa"] = paired(pm["UBM+HAND"], pm["HAND"])
    T["P2_UBM+HAND_vs_PERM+HAND_kappa"] = paired(pm["UBM+HAND"], pm["PERM+HAND"])
    for a, b in [("UBM+HAND", "HAND"), ("UBM+HAND", "PERM+HAND"), ("PERM+HAND", "HAND"), ("UBM", "HAND"), ("UBM", "PERM"),
                 ("UBM+SPEC+HAND", "SPEC+HAND"), ("SPEC+HAND", "HAND"), ("UBM2ch+HAND", "HAND"), ("UBM2ch", "UBM"),
                 ("UBM+HANDeeg", "HANDeeg"), ("UBM+HANDz", "HANDz"), ("HANDz", "HAND"), ("PERM+HANDeeg", "HANDeeg"), ("GBM:UBM+HAND", "GBM:HAND"), ("GBM:HAND", "HAND")]:
        T[f"{a}_vs_{b}"] = {m: paired(pm[a], pm[b], m) for m in ["kappa", "macro_f1", "f1_W", "f1_NREM", "f1_REM", "acc_trans", "acc_stable", "kappa_WN"]}
    # per-lab gains and drop-best-lab
    d = {s: pm["UBM+HAND"][s]["kappa"] - pm["HAND"][s]["kappa"] for s in pm["HAND"]}
    lab_of = {s: str(lab[g == s][0]) for s in set(g)}
    pl = {l: float(np.mean([d[s] for s in d if lab_of[s] == l])) for l in sorted(set(lab_of.values()))}
    best = max(pl, key=pl.get)
    keep = {s: v for s, v in pm["UBM+HAND"].items() if lab_of[s] != best}; keepH = {s: v for s, v in pm["HAND"].items() if lab_of[s] != best}
    T["K_site_per_lab_gain"] = dict(per_lab=pl, n_labs_positive=int(sum(v > 0 for v in pl.values())), best_lab=best,
                                    drop_best_lab=paired(keep, keepH))
    # position sweep
    sw = {}
    for pos in SWEEP:
        nm = "UBM+HAND" if pos == POS_PRIMARY else f"UBM@{pos}+HAND"; nu = "UBM" if pos == POS_PRIMARY else f"UBM@{pos}"
        sw[pos] = dict(gain=paired(pm[nm], pm["HAND"]), ubm_alone_kappa=R["runs"][nu]["kappa"])
    T["K_position_sweep"] = dict(by_position=sw, n_ci_above_0=int(sum(v["gain"]["ci"][0] > 0 for v in sw.values())),
                                 n_gain_positive=int(sum(v["gain"]["diff"] > 0 for v in sw.values())),
                                 range_gain=float(max(v["gain"]["diff"] for v in sw.values()) - min(v["gain"]["diff"] for v in sw.values())))
    # site fingerprint: 5-way lab decoding (GroupKFold by mouse), 20k subsample
    rng = np.random.default_rng(0); s = rng.choice(len(y), min(20000, len(y)), replace=False)
    fp = {}
    for name in ["HAND", "UBM", "PERM", "HANDeeg"]:
        X = sets[name][s]; pr = np.zeros(len(s), object)
        for tr, te in GroupKFold(5).split(X, groups=g[s]):
            pr[te] = lr(1.0).fit(X[tr], lab[s][tr]).predict(X[te])
        fp[name] = float(balanced_accuracy_score(lab[s].astype(str), pr.astype(str)))
    T["K_site_fingerprint_lab_decoding_bacc"] = dict(chance=1 / len(np.unique(lab)), **fp); log("fingerprint", fp)
    # shuffled-label null for the P1 gain (labels permuted within each training mouse), matched 15k-subsample protocol
    folds = {str(l): Cs[n][str(l)] for n in ["HAND", "UBM+HAND"] for l in np.unique(lab)}
    XH, XU = sets["HAND"], sets["UBM+HAND"]

    def gain_rep(rep):
        rr = np.random.default_rng(1000 + rep); yy = y.copy()
        if rep >= 0:
            for sname in np.unique(g):
                m = np.where(g == sname)[0]; yy[m] = yy[rr.permutation(m)]
        pa, pb = np.zeros(len(y), int), np.zeros(len(y), int)
        for l in np.unique(lab):
            te = lab == l; tri = np.where(~te)[0]
            ss = np.random.default_rng(7).choice(tri, min(NSUB, len(tri)), replace=False)
            pa[te] = lr(Cs["UBM+HAND"][str(l)]).fit(XU[ss], yy[ss]).predict(XU[te])
            pb[te] = lr(Cs["HAND"][str(l)]).fit(XH[ss], yy[ss]).predict(XH[te])
        A, B = per_mouse(y, pa, g, trans), per_mouse(y, pb, g, trans)
        if rep % 20 == 0: log("null rep", rep)
        return float(np.mean([A[k]["kappa"] - B[k]["kappa"] for k in A]))
    cachep = f"{WORK}/null_cache.json"  # deviation 8: checkpoint null reps so a restart cannot lose them
    cache = json.load(open(cachep)) if os.path.exists(cachep) else {}
    if "obs" not in cache: cache["obs"] = gain_rep(-1); json.dump(cache, open(cachep, "w"))
    obs_sub = cache["obs"]
    todo = [r for r in range(NNULL) if str(r) not in cache]
    for i in range(0, len(todo), 10):
        chunk = todo[i:i + 10]
        for r, v in zip(chunk, Parallel(n_jobs=2)(delayed(gain_rep)(r) for r in chunk)): cache[str(r)] = v
        json.dump(cache, open(cachep + ".tmp", "w")); os.replace(cachep + ".tmp", cachep); log("null reps cached", len(cache) - 1)
    null = [cache[str(r)] for r in range(NNULL)]
    T["K_shuffled_label_null"] = dict(n=NNULL, observed_gain_subsample_protocol=obs_sub, null_mean=float(np.mean(null)),
                                      null_sd=float(np.std(null)), null_max=float(np.max(null)),
                                      p=float((1 + np.sum(np.array(null) >= obs_sub)) / (1 + NNULL)))
    log("null", T["K_shuffled_label_null"])
    # P3 second dataset: rats, mouse-trained, level-free EEG HAND (z-scored) vs + UBM; per-rat AUC sleep-likely vs quiet-wake-likely
    if os.path.exists(f"{WORK}/rat.npz"):
        Rt = np.load(f"{WORK}/rat.npz"); ry, rg = Rt["y"], Rt["sub"]
        rhe = zscore_by(np.load(f"{WORK}/rat_hand_eeg.npy"), rg); mhe = zscore_by(he, rec)
        ru, rp = E(f"rat_ubm_{POS_PRIMARY}"), E(f"rat_perm_{POS_PRIMARY}")
        rat = {}
        for name, Xm, Xr in [("HANDz", mhe, rhe), ("UBM+HANDz", np.hstack([U, mhe]), np.hstack([ru, rhe])),
                             ("PERM+HANDz", np.hstack([P, mhe]), np.hstack([rp, rhe])), ("UBM", U, ru)]:
            C = choose_C(Xm, y, g); m = lr(C).fit(Xm, y); Lr = np.log(np.clip(m.predict_proba(Xr), 1e-9, 1))
            sc = Lr[:, 1] - Lr[:, 0]
            rat[name] = {str(r): dict(auc=float(roc_auc_score(ry[rg == r], sc[rg == r]))) for r in np.unique(rg)
                         if len(set(ry[rg == r])) == 2}
            R["runs"][f"rat:{name}"] = dict(mean_auc=float(np.mean([v["auc"] for v in rat[name].values()])), C=C)
            log("rat", name, R["runs"][f"rat:{name}"])
        T["P3_rat_UBM+HANDz_vs_HANDz_auc"] = paired(rat["UBM+HANDz"], rat["HANDz"], "auc")
        T["rat_UBM+HANDz_vs_PERM+HANDz_auc"] = paired(rat["UBM+HANDz"], rat["PERM+HANDz"], "auc")
        T["rat_n"] = len(rat["HANDz"])
    fam = ["P1_UBM+HAND_vs_HAND_kappa", "P2_UBM+HAND_vs_PERM+HAND_kappa", "P3_rat_UBM+HANDz_vs_HANDz_auc"]
    fam = [f for f in fam if f in T]
    adj = holm([T[f]["p_one_sided"] for f in fam])
    T["holm"] = {f: float(a) for f, a in zip(fam, adj)}
    R["runtime_s"] = time.time() - T0
    json.dump(R, open(OUT, "w"), indent=1, default=float); log("done")


if __name__ == "__main__":
    main()
