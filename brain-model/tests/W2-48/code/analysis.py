"""Confirmatory analysis for W2 #48, exactly as pre-registered (docs/preregistration.md §2.6-§5).
usage: analysis.py INDIR OUTJSON [--nnull 200] [--primary]
PCA is label-free, so it is fitted once per training fold and reused across null reps (identical
to refitting); logistic regression is refit for every rep."""
import glob, json, os, sys, time
import numpy as np
from joblib import Parallel, delayed
from scipy import stats
from sklearn.decomposition import PCA
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import holm  # round 1

C = 0.05
NBOOT = 5000


def load(indir):
    S, W = [], []
    seg_off = 0
    for f in sorted(glob.glob(f"{indir}/sub-*.npz")):
        d = np.load(f, allow_pickle=False)
        if "empty" in d.files:
            continue
        ns = len(d["seg_depth"])
        S.append(dict(sub=d["seg_sub"], ses=d["seg_ses"], btype=d["seg_btype"], depth=d["seg_depth"],
                      conf=d["seg_conf"], feats=d["seg_feats"], names=d["seg_names"]))
        W.append(dict(seg=d["win_seg"] + seg_off, hand_R=d["hand_R"], hand_rand=d["hand_rand"], ubm_R=d["ubm_R"],
                      ubm_rand=d["ubm_rand"], perm_R=d["perm_R"], ubm_Recg=d["ubm_Recg"], wnames=d["win_names"]))
        seg_off += ns
    seg = {k: np.concatenate([s[k] for s in S]) for k in ("sub", "ses", "btype", "depth", "conf", "feats")}
    seg["names"] = S[0]["names"]
    win = {k: np.concatenate([w[k] for w in W]) for k in ("seg", "hand_R", "hand_rand", "ubm_R", "ubm_rand", "perm_R", "ubm_Recg")}
    win["wnames"] = W[0]["wnames"]
    return seg, win


def labels(seg):
    """§2.6 median split within person x block type; returns seg label (1 deep, 0 shallow, -1 dropped) and kept persons."""
    y = np.full(len(seg["depth"]), -1)
    for p in np.unique(seg["sub"]):
        for b in np.unique(seg["btype"]):
            m = (seg["sub"] == p) & (seg["btype"] == b)
            if m.sum() == 0:
                continue
            med = np.median(seg["depth"][m])
            y[m & (seg["depth"] > med)] = 1
            y[m & (seg["depth"] < med)] = 0
    keep = [p for p in np.unique(seg["sub"]) if (y[seg["sub"] == p] == 1).sum() >= 4 and (y[seg["sub"] == p] == 0).sum() >= 4]
    y[~np.isin(seg["sub"], keep)] = -1
    return y, keep


def zwithin(X, groups):
    X = X.astype(np.float64).copy()
    for g in np.unique(groups):
        m = groups == g
        mu = np.nanmean(X[m], 0)
        sd = np.nanstd(X[m], 0)
        sd[~np.isfinite(sd) | (sd == 0)] = 1
        X[m] = (X[m] - mu) / sd
    X[~np.isfinite(X)] = 0
    return X


class Folds:
    """Person-wise GroupKFold(5) with label-free scaler+PCA cached per fold."""

    def __init__(self, X, persons):
        self.persons = persons
        self.splits = list(GroupKFold(5).split(X, groups=persons))
        self.Z = []
        for tr, te in self.splits:
            sc = StandardScaler().fit(X[tr])
            k = min(100, X.shape[1])
            pca = PCA(k, random_state=0, svd_solver="randomized" if X.shape[1] > 200 else "full").fit(sc.transform(X[tr]))
            self.Z.append((pca.transform(sc.transform(X[tr])), pca.transform(sc.transform(X[te]))))

    def scores(self, y):
        s = np.zeros(len(y))
        for (tr, te), (Ztr, Zte) in zip(self.splits, self.Z):
            m = LogisticRegression(C=C, class_weight="balanced", max_iter=2000).fit(Ztr, y[tr])
            s[te] = m.decision_function(Zte)
        return s


def per_person_auc(y, s, persons):
    out = {}
    for p in np.unique(persons):
        m = persons == p
        if len(np.unique(y[m])) == 2:
            out[p] = roc_auc_score(y[m], s[m])
    return out


def seg_level(y, s, segid, persons):
    u = np.unique(segid)
    ys = np.array([y[segid == g][0] for g in u])
    ss = np.array([s[segid == g].mean() for g in u])
    ps = np.array([persons[segid == g][0] for g in u])
    return per_person_auc(ys, ss, ps)


def shuffle_labels(yseg_kept, seg_sub, seg_bt, rng):
    y = yseg_kept.copy()
    for p in np.unique(seg_sub):
        for b in np.unique(seg_bt):
            m = np.where((seg_sub == p) & (seg_bt == b) & (y >= 0))[0]
            y[m] = y[rng.permutation(m)]
    return y


def boot_diff(a, b, n=NBOOT, seed=0):
    rng = np.random.default_rng(seed)
    d = np.array(a) - np.array(b)
    bs = np.array([d[rng.integers(0, len(d), len(d))].mean() for _ in range(n)])
    w = stats.wilcoxon(d, alternative="greater") if np.any(d != 0) else None
    return dict(mean_diff=float(d.mean()), ci=[float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))],
                p_boot=float((bs <= 0).mean()), p_wilcoxon=float(w.pvalue) if w else 1.0, n=len(d))


def main():
    indir, outp = sys.argv[1], sys.argv[2]
    nnull = int(sys.argv[sys.argv.index("--nnull") + 1]) if "--nnull" in sys.argv else 200
    njobs = int(os.environ.get("NJOBS", "4"))
    t0 = time.time()
    seg, win = load(indir)
    yseg, keep = labels(seg)
    R = {"n_sessions": int(len(np.unique([f"{a}_{b}" for a, b in zip(seg["sub"], seg["ses"])]))),
         "n_persons_total": int(len(np.unique(seg["sub"]))), "n_persons_kept": len(keep),
         "n_segments": int(len(yseg)), "n_seg_deep": int((yseg == 1).sum()), "n_seg_shallow": int((yseg == 0).sum())}
    wm = yseg[win["seg"]] >= 0
    segid = win["seg"][wm]
    y = yseg[segid]
    persons = seg["sub"][segid]
    sess = np.array([f"{a}_{b}" for a, b in zip(seg["sub"][segid], seg["ses"][segid])])
    btype = seg["btype"][segid]
    R["n_windows"] = int(wm.sum())
    segF = seg["feats"][segid]
    hand_names = list(win["wnames"]) + list(seg["names"])
    feats = {
        "UBM_R": zwithin(win["ubm_R"][wm], sess),
        "UBM_rand": zwithin(win["ubm_rand"][wm], sess),
        "PERM_R": zwithin(win["perm_R"][wm], sess),
        "UBM_Recg": zwithin(win["ubm_Recg"][wm], sess),
        "HAND": zwithin(np.hstack([win["hand_R"][wm], segF]), sess),
    }
    feats["UBM+HAND"] = np.hstack([feats["UBM_R"], feats["HAND"]])
    feats["UBMecg+HAND"] = np.hstack([feats["UBM_Recg"], feats["HAND"]])
    hn = np.array(hand_names)
    sub_sets = {"HAND_cardiac": ["hr", "sdnn", "rmssd", "lfhf", "win_rr_prev", "win_rr_next"],
                "HAND_hep": [n for n in hand_names if "hep" in n],
                "HAND_spectral": [n for n in hand_names if n.startswith("seg_") and any(b in n for b in ("theta", "alpha", "delta", "beta", "lgam", "iapf"))] + ["win_theta", "win_alpha", "win_beta", "win_lgam"],
                "HAND_move_eyes": ["seg_emg", "win_emg", "seg_temp_hf", "win_temp_hf", "seg_fp_slow", "win_fp_slow", "resp_rate", "resp_amp", "gsr_mean", "gsr_slope", "t_in_block"]}
    for k, cols in sub_sets.items():
        idx = [i for i, n in enumerate(hn) if n in cols]
        feats[k] = feats["HAND"][:, idx]
    R["hand_feature_names"] = hand_names

    # ---- main fits
    folds, sc, ppa = {}, {}, {}
    for k, X in feats.items():
        folds[k] = Folds(X, persons)
        sc[k] = folds[k].scores(y)
        ppa[k] = per_person_auc(y, sc[k], persons)
    P = sorted(ppa["UBM_R"])
    R["per_person_auc"] = {k: {p: float(v[p]) for p in P if p in v} for k, v in ppa.items()}
    R["mean_auc"] = {k: float(np.mean([v[p] for p in P if p in v])) for k, v in ppa.items()}
    R["pooled_auc"] = {k: float(roc_auc_score(y, s)) for k, s in sc.items()}
    R["segment_level_mean_auc"] = {k: float(np.mean(list(seg_level(y, s, segid, persons).values()))) for k, s in sc.items()}
    print("mean AUC", json.dumps(R["mean_auc"], indent=0), flush=True)

    # ---- shuffled-label null (segment labels permuted within person x block type)
    seg_kept = yseg.copy()
    null_sets = ["UBM_R", "HAND", "UBM+HAND", "PERM_R", "UBM_Recg"]

    def one_rep(r):
        rng = np.random.default_rng(1000 + r)
        ys = shuffle_labels(seg_kept, seg["sub"], seg["btype"], rng)[segid]
        return {k: float(np.mean(list(per_person_auc(ys, folds[k].scores(ys), persons).values()))) for k in null_sets}

    reps = Parallel(n_jobs=njobs)(delayed(one_rep)(r) for r in range(nnull))
    R["null"] = {}
    for k in null_sets:
        nd = np.array([r[k] for r in reps])
        obs = R["mean_auc"][k]
        R["null"][k] = dict(obs=obs, null_mean=float(nd.mean()), null_sd=float(nd.std()), null_95=float(np.percentile(nd, 95)),
                            p=float((1 + (nd >= obs).sum()) / (1 + len(nd))), nrep=len(nd))

    # ---- paired tests
    def pa(a, b):
        return boot_diff([ppa[a][p] for p in P], [ppa[b][p] for p in P])
    T = {"P2_UBM_vs_HAND": pa("UBM_R", "HAND"), "P2b_UBM+HAND_vs_HAND": pa("UBM+HAND", "HAND"),
         "P3_R_vs_random": pa("UBM_R", "UBM_rand"), "P4_UBM_vs_PERM": pa("UBM_R", "PERM_R"),
         "K2_UBMecg+HAND_vs_HAND": pa("UBMecg+HAND", "HAND"), "K2_UBM_R_vs_UBM_Recg": pa("UBM_R", "UBM_Recg")}
    R["paired"] = T
    fam = ["P1", "P2", "P2b", "P3", "P4"]
    raw_p = [R["null"]["UBM_R"]["p"], T["P2_UBM_vs_HAND"]["p_boot"], T["P2b_UBM+HAND_vs_HAND"]["p_boot"],
             T["P3_R_vs_random"]["p_boot"], T["P4_UBM_vs_PERM"]["p_boot"]]
    eff = [R["mean_auc"]["UBM_R"], T["P2_UBM_vs_HAND"]["mean_diff"], T["P2b_UBM+HAND_vs_HAND"]["mean_diff"],
           T["P3_R_vs_random"]["mean_diff"], T["P4_UBM_vs_PERM"]["mean_diff"]]
    adj = holm(raw_p)
    R["holm"] = {f: dict(p_raw=float(p), p_holm=float(a), effect=float(e),
                         passed=bool(a < 0.05 and (e >= 0.55 if f == "P1" else e >= 0.02)))
                 for f, p, a, e in zip(fam, raw_p, adj, eff)}

    # ---- descriptive kill tests
    K = {}
    for bt in np.unique(btype):
        m = btype == bt
        if len(np.unique(persons[m])) < 6:
            continue
        r = {}
        for k in ("UBM_R", "HAND", "UBM+HAND", "PERM_R", "UBM_rand"):
            f = Folds(feats[k][m], persons[m])
            r[k] = float(np.mean(list(per_person_auc(y[m], f.scores(y[m]), persons[m]).values())))
        K[f"K4_blocktype_{bt}"] = r
    conf = seg["conf"][segid]
    m = conf >= 3
    if m.sum() > 100 and len(np.unique(persons[m])) >= 6:
        r = {}
        for k in ("UBM_R", "HAND", "UBM+HAND"):
            f = Folds(feats[k][m], persons[m])
            r[k] = float(np.mean(list(per_person_auc(y[m], f.scores(y[m]), persons[m]).values())))
        K["K6_conf_ge3"] = r
    R["kill_descriptive"] = K
    R["runtime_s"] = time.time() - t0
    with open(outp + ".tmp", "w") as fh:
        json.dump(R, fh, indent=1)
    os.replace(outp + ".tmp", outp)
    print(json.dumps({k: R[k] for k in ("mean_auc", "holm")}, indent=1))


if __name__ == "__main__":
    main()
