"""D9 post-hoc checks for chaos readout (d). usage: chaos_posthoc.py"""
import sys, os, json, numpy as np, pandas as pd
from scipy import stats
from sklearn.model_selection import GroupKFold
sys.path.insert(0, "DATA_DIR/w2/code"); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib, ubmtok, readouts as R
from sklearn.decomposition import PCA
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.preprocessing import StandardScaler
OUT = "DATA_DIR/data/check/chaos"; RES = "DATA_DIR/check/results/chaos"; W = "DATA_DIR/data/work"
T7 = np.array([-0.08416110277175903, -0.016018718481063843, -0.009345999918878078], np.float32)
CHAOS = ["lorenz", "rossler", "logistic"]
M = dict(np.load(f"{OUT}/real_meta.npz")); y = M["y"].astype(int); g = M["patient"]; win = M["win"]
SM = dict(np.load(f"{OUT}/synth_meta.npz")); S = np.load(f"{W}/synth.npz")
def feat(T): p = ubmtok.pooled(T, 1); return np.hstack([p["mean"], p["std"], p["max"]])
def hgb(X, yy, seed):
    sc = StandardScaler().fit(X); A = sc.transform(X); pca = PCA(n_components=min(64, A.shape[1]), random_state=0).fit(A)
    m = HistGradientBoostingClassifier(max_iter=300, learning_rate=0.05, max_leaf_nodes=15, l2_regularization=1.0, early_stopping=True,
                                       validation_fraction=0.1, class_weight="balanced", random_state=seed).fit(pca.transform(A), yy)
    return lambda Z: m.decision_function(pca.transform(sc.transform(Z)))
def delta(scorer_by_variant):
    d = {}
    for v in ["orig", "iaaft"]:
        d[v] = pd.DataFrame({"sig": SM["sig"], "level": SM["level"], "seed": SM["seed"], "v": scorer_by_variant[v]}).groupby(["sig", "level", "seed"])["v"].mean()
    dd = (d["orig"] - d["iaaft"]).reset_index(); dd = dd[dd.sig.isin(CHAOS)]
    return dd["v"].values
out = {}
# real ictal IAAFT surrogates (same as original embed.py: rng 2029, lib.iaaft on x[sz])
x = np.concatenate([p["x"] for p in (np.load(f) for f in sorted(__import__("glob").glob(f"{W}/ds003029/sub-*.npz"))) if len(p["y"])])
sz = np.where(y == 1)[0]
if not os.path.exists(f"{OUT}/real_iaaft_x.npy"):
    xs = lib.iaaft(x[sz], np.random.default_rng(2029)); np.save(f"{OUT}/real_iaaft_x.npy", xs)
xs = np.load(f"{OUT}/real_iaaft_x.npy")
res_k1 = {}
for enc in ["small", "small_perm0"]:
    perm = 0 if "perm" in enc else None
    Ti = ubmtok.tokens_to_memmap(xs[:, None, :], np.broadcast_to(T7, (len(xs), 1, 3)), f"{OUT}/real_iaaft_{enc}.npy", "small", perm, batch=256)
    X = feat(np.load(f"{OUT}/real_{enc}.npy", mmap_mode="r")); XI = feat(Ti)
    pos_in_sz = {i: k for k, i in enumerate(sz)}; p = np.zeros(len(y)); ps = np.zeros(len(sz))
    for tr, te in GroupKFold(5).split(X, y, g):
        f = hgb(X[tr], y[tr], 0); p[te] = f(X[te]); k = [pos_in_sz[i] for i in te if i in pos_in_sz]
        ps[k] = f(XI[k])
    def ws(v, w): s = pd.DataFrame({"w": w, "p": v}).groupby("w", sort=False)["p"].mean(); return s.values
    s_all = pd.DataFrame({"w": win, "p": p, "y": y}).groupby("w", sort=False).agg(p=("p", "mean"), y=("y", "first"))
    neg = s_all.p.values[s_all.y.values == 0]; a_orig = lib.auc(s_all.y.values, s_all.p.values)
    s_sur = ws(ps, win[sz])
    a_sur = lib.auc(np.r_[np.ones(len(s_sur)), np.zeros(len(neg))], np.r_[s_sur, neg])
    res_k1[enc] = dict(auc_orig=a_orig, auc_iaaft_ictal_vs_nonseizure=a_sur, retention=a_sur / a_orig, K1_fires=bool(a_sur / a_orig >= 0.95),
                       H2_orig_minus_iaaft_patient_mean=float(pd.Series(p[sz] - ps).groupby(g[sz]).mean().mean()))
    print("K1", enc, res_k1[enc], flush=True)
out["K1_retention_readout_d"] = res_k1
# HGB seed robustness (UBM small) and PERM0 paired
X = feat(np.load(f"{OUT}/real_small.npy", mmap_mode="r")); XS = {v: feat(np.load(f"{OUT}/synth_{v}_small.npy", mmap_mode="r")) for v in ["orig", "iaaft"]}
seeds = {}
for sd in [0, 1, 2, 3, 4]:
    f = hgb(X, y, sd); dl = delta({v: f(XS[v]) for v in XS})
    seeds[sd] = dict(mean_delta=float(dl.mean()), wilcoxon_p=float(stats.wilcoxon(dl, alternative="greater").pvalue))
    if sd == 0: du = dl
    print("seed", sd, seeds[sd], flush=True)
out["hgb_seed_robustness_small_d"] = seeds
XP = feat(np.load(f"{OUT}/real_small_perm0.npy", mmap_mode="r")); XPS = {v: feat(np.load(f"{OUT}/synth_{v}_small_perm0.npy", mmap_mode="r")) for v in ["orig", "iaaft"]}
fp = hgb(XP, y, 0); dp = delta({v: fp(XPS[v]) for v in XPS})
out["H3b_style_small_d_minus_perm0_d"] = dict(mean=float((du - dp).mean()), wilcoxon_p=float(stats.wilcoxon(du - dp, alternative="greater").pvalue))
# HAND with readout (d) and with the original linear probe, on H3
H = np.load(f"{OUT}/real_hand.npy"); HS = {v: lib.hand_features(S[v]) for v in ["orig", "iaaft"]}
fh = hgb(H, y, 0); dh = delta({v: fh(HS[v]) for v in HS})
C = 1.0
from joblib import Parallel, delayed
out["HAND_d_H3"] = dict(mean_delta=float(dh.mean()), wilcoxon_p=float(stats.wilcoxon(dh, alternative="greater").pvalue))
mlin = lib.make_probe(100).fit(H, y); dhl = delta({v: mlin.decision_function(HS[v]) for v in HS})
out["HAND_linear_H3_C100"] = dict(mean_delta=float(dhl.mean()), wilcoxon_p=float(stats.wilcoxon(dhl, alternative="greater").pvalue))
print(json.dumps(out, indent=1, default=float))
json.dump(out, open(f"{RES}/posthoc_D9.json", "w"), indent=1, default=float)
