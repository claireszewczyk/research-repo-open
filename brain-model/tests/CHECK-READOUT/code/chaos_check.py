"""CHECK on W2 70 (chaos vs seizure): S1/H1 (held-out patients, vs HAND) and H3 (chaos orig - IAAFT) for
readouts a-d on small / PERM0 / base / base-PERM0. usage: chaos_check.py ENC READOUT NNULL"""
import sys, os, json, time, numpy as np, pandas as pd
from joblib import Parallel, delayed
from scipy import stats
from sklearn.model_selection import GroupKFold
sys.path.insert(0, "DATA_DIR/w2/code"); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib, ubmtok, readouts as R
OUT = "DATA_DIR/data/check/chaos"; RES = "DATA_DIR/check/results/chaos"; os.makedirs(RES, exist_ok=True)
GRID = (1e-3, 1e-2, 1e-1, 1, 10, 100); CHAOS = ["lorenz", "rossler", "logistic"]
enc, ro, nnull = sys.argv[1], sys.argv[2], int(sys.argv[3])
M = dict(np.load(f"{OUT}/real_meta.npz")); y = M["y"].astype(int); g = M["patient"]; win = M["win"]
SM = dict(np.load(f"{OUT}/synth_meta.npz"))

def feat(tok, kind):
    p = ubmtok.pooled(tok, 1)
    return p["mean"] if kind == "a" else np.hstack([p["mean"], p["std"], p["max"]])

if enc == "hand":
    X = np.load(f"{OUT}/real_hand.npy"); Tr = None
else:
    Tr = np.load(f"{OUT}/real_{enc}.npy", mmap_mode="r")
    Ts = {v: np.load(f"{OUT}/synth_{v}_{enc}.npy", mmap_mode="r") for v in ["orig", "iaaft"]}
    if ro in "abd":
        fk = "a" if ro == "a" else "b"
        X = feat(Tr, fk); XS = {v: feat(Ts[v], fk) for v in Ts}; Tr = Ts = None   # keep closures picklable

def choose_C(Xa, ya, ga):
    def one(C):
        s = np.zeros(len(ya))
        for tr, te in GroupKFold(min(5, len(np.unique(ga)))).split(Xa, ya, ga):
            s[te] = lib.make_probe(C).fit(Xa[tr], ya[tr]).decision_function(Xa[te])
        return lib.auc(ya, s)
    a = Parallel(n_jobs=4)(delayed(one)(C) for C in GRID)
    return GRID[int(np.argmax(a))]

def fit(idx, yy, C=None):
    """returns (scorer over real idx -> decision, scorer for synth variant -> decision, C)"""
    if ro in "ab" or enc == "hand":
        C = C if C is not None else choose_C(X[idx], yy[idx], g[idx])
        m = lib.make_probe(C).fit(X[idx], yy[idx])
        return (lambda ii: m.decision_function(X[ii])), (lambda v: m.decision_function(XS[v])), C
    if ro == "d":
        f = R.fit_hgb(X[idx], yy[idx]); return (lambda ii: f(X[ii])), (lambda v: f(XS[v])), None
    if ro == "c":
        f = R.fit_attn(Tr, yy, idx); return (lambda ii: f(ii)), (lambda v: f(None, Ts[v])), None

def window_scores(p, w):
    s = pd.DataFrame({"w": w, "p": p}).groupby("w", sort=False)["p"].mean(); return s.index.values, s.values

t0 = time.time(); res = {"enc": enc, "readout": ro}
# S1 / H1: 5-fold GroupKFold over patients (same folds as the original), window score = mean P over channels
p = np.zeros(len(y)); Cs = []
for tr, te in GroupKFold(5).split(np.zeros(len(y)), y, g):
    sc_real, _, C = fit(tr, y); Cs.append(C); p[te] = 1 / (1 + np.exp(-sc_real(te)))
w, s = window_scores(p, win)
first = pd.Series(np.arange(len(win))).groupby(win, sort=False).first().loc[w].values
y_w, g_w = y[first], g[first]
res.update(S1_auc=lib.auc(y_w, s), C_per_fold=Cs)
np.savez(f"{RES}/S1_window_scores_{enc}_{ro}.npz", win=w, y=y_w, g=g_w, s=s)
print(enc, ro, "S1", round(res["S1_auc"], 4), f"{time.time() - t0:.0f}s", flush=True)
if enc != "hand":
    hw = dict(np.load(f"{RES}/S1_window_scores_hand_a.npz", allow_pickle=True))
    assert (hw["win"] == w).all()
    res["H1_vs_hand"] = lib.cluster_bootstrap_diff(y_w, s, hw["s"], g_w)
    # H3: probe on all real data; recording-mean logit of synthetic orig vs IAAFT, chaotic family
    allidx = np.arange(len(y))
    _, sc_syn, Cfull = fit(allidx, y)
    def delta(scorer):
        d = {}
        for v in ["orig", "iaaft"]:
            df = pd.DataFrame({"sig": SM["sig"], "level": SM["level"], "seed": SM["seed"], "v": scorer(v)})
            d[v] = df.groupby(["sig", "level", "seed"])["v"].mean()
        dd = (d["orig"] - d["iaaft"]).reset_index(); dd = dd[dd.sig.isin(CHAOS)]
        return dd["v"].values, {sg: float(dd[dd.sig == sg]["v"].mean()) for sg in CHAOS}
    dl, per = delta(sc_syn)
    wp = float(stats.wilcoxon(dl, alternative="greater").pvalue)
    # shuffled-label null: labels permuted within patient, refit (same C for linear readouts)
    def null_one(i):
        rng = np.random.default_rng(1000 + i); yn = y.copy()
        for pt in np.unique(g):
            ii = np.where(g == pt)[0]; yn[ii] = yn[ii][rng.permutation(len(ii))]
        _, sc, _ = fit(allidx, yn, Cfull); return float(delta(sc)[0].mean())
    nj = 4 if ro in "abd" else 1
    null = np.array(Parallel(n_jobs=nj, prefer="threads")(delayed(null_one)(i) for i in range(nnull))) if nnull else np.array([])
    pn = float((1 + (null >= dl.mean()).sum()) / (1 + len(null))) if len(null) else float("nan")
    ext = 2000 if ro in "abd" else 1000   # D6: extend the null when the first batch gives p <= 0.05
    if len(null) and max(wp, pn) <= 0.05 and len(null) < ext and os.environ.get("NO_EXT") != "1" and wp < float(os.environ.get("EXT_IF_WIL_BELOW", "1")):
        print(enc, ro, "first-batch p", round(max(wp, pn), 4), "-> extending null to", ext, flush=True)
        more = np.array(Parallel(n_jobs=nj, prefer="threads")(delayed(null_one)(i) for i in range(len(null), ext)))
        null = np.concatenate([null, more]); pn = float((1 + (null >= dl.mean()).sum()) / (1 + len(null)))
    np.save(f"{RES}/null_{enc}_{ro}.npy", null)
    res["H3"] = dict(mean_delta=float(dl.mean()), wilcoxon_p=wp, null_p=pn, p=max(wp, pn) if len(null) else wp,
                     n_recordings=int(len(dl)), per_signal=per, C_full=Cfull, n_null=int(len(null)),
                     null_mean=float(null.mean()) if len(null) else None, null_95=float(np.percentile(null, 95)) if len(null) else None)
    print(enc, ro, "H3 delta", round(dl.mean(), 4), "wil p", round(wp, 4), "null p", round(pn, 4), f"{time.time() - t0:.0f}s", flush=True)
json.dump(res, open(f"{RES}/{enc}_{ro}.json", "w"), indent=1, default=float)
