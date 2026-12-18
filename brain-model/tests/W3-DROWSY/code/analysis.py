"""W3 drowsy driving analysis (pre-registered in docs/02_preregistration.md).
usage: analysis.py [--synthetic] [--nnull N] [--out results/analysis.json]
Unit of inference = driver (recording). LODO = leave-one-driver-out.
"""
import os, sys, json, argparse, time
import numpy as np
from sklearn.decomposition import PCA
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold
from sklearn.preprocessing import StandardScaler
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from w3lib import HAND_NAMES, EYE, EEGF, VEHF, CTX, WIN, EMB, REC, ROOT  # noqa

ap = argparse.ArgumentParser()
ap.add_argument("--synthetic", action="store_true")
ap.add_argument("--nnull", type=int, default=200)
ap.add_argument("--out", default=f"{ROOT}/results/analysis.json")
ap.add_argument("--group", default="primary")
ap.add_argument("--only", default="")
args = ap.parse_known_args()[0]
CGRID = [0.01, 0.1, 1.0]
NPCA = 32
ARMS = ["small", "base", "small_perm", "base_perm", "small_reg", "small_sleep6"]
rng0 = np.random.default_rng(0)


# ------------------------------------------------------------------ data
def load_group(group):
    sel = json.load(open(f"{ROOT}/results/selection.json"))
    excl = set(json.load(open(f"{ROOT}/results/exclusions.json"))) if os.path.exists(f"{ROOT}/results/exclusions.json") else set()
    recs = [r for r in sel[group] if r["rid"] not in excl and os.path.exists(f"{WIN}/{r['rid']}.npz")]
    D = []
    for r in recs:
        w = np.load(f"{WIN}/{r['rid']}.npz")
        info = json.loads(str(np.load(f"{REC}/{r['rid']}.npz")["info"]))
        nseg = len(w["labels"])
        if nseg == 0:
            continue
        H, Hr = w["H"], w["Href"]
        mu, sd = Hr.mean(0), Hr.std(0) + 1e-9
        d = dict(rid=r["rid"], site=r["site"], y=w["labels"].astype(int), pair=w["pair_id"], H=H, Hz=(H - mu) / sd,
                 eog=w["eog_seg"], eog_ref=w["eog_ref"], n_flat=info["n_eeg_flat"], emb={}, embz={})
        for arm in ARMS:
            p = f"{EMB}/{r['rid']}__{arm}.npz"
            if not os.path.exists(p):
                continue
            m = np.load(p)["mu"]
            seg = m[:nseg * 4].reshape(nseg, 4, -1).mean(1); ref = m[nseg * 4:]
            d["emb"][arm] = seg
            d["embz"][arm] = (seg - ref.mean(0)) / (ref.std(0) + 1e-6)
        D.append(d)
    return D


def synthetic(n_drv=22, seed=1):
    """Dry-run data with a known small UBM signal and a strong vehicle signal."""
    r = np.random.default_rng(seed); D = []
    for i in range(n_drv):
        n = int(r.integers(15, 40)); y = np.r_[np.ones(n), np.zeros(n)].astype(int)
        H = r.normal(size=(2 * n, len(HAND_NAMES))); H[:, 15] += 1.0 * y; H[:, 7] += 0.3 * y
        lat = r.normal(size=(2 * n, 1)) + 0.4 * y[:, None]
        d = dict(rid=f"syn{i}", site="T1" if i < 8 else "T3", y=y, pair=np.r_[np.arange(n), np.arange(n)], H=H, Hz=H,
                 eog=r.random(2 * n), eog_ref=r.random(80), n_flat=int(i == 3), emb={}, embz={})
        for arm in ARMS:
            dim = 768 if arm.startswith("base") and arm != "small_sleep6" else 384
            E = r.normal(size=(2 * n, dim)); sig = 0.0 if "perm" in arm else 1.0
            E[:, :4] += sig * lat; d["emb"][arm] = E; d["embz"][arm] = E
        D.append(d)
    return D


# ------------------------------------------------------------------ models
def featurize(D, spec, idx=None):
    """spec: dict(hand=('Hz'|'H'|None), cols=list of HAND names, ubm=(arm or None), z=True)"""
    X, U = [], []
    for d in D:
        ii = slice(None) if idx is None else idx[d["rid"]]
        if spec.get("hand"):
            cols = [HAND_NAMES.index(c) for c in spec["cols"]]
            X.append(d[spec["hand"]][ii][:, cols])
        if spec.get("ubm"):
            U.append((d["embz"] if spec.get("z", True) else d["emb"])[spec["ubm"]][ii])
    X = np.concatenate(X) if X else None
    U = np.concatenate(U) if U else None
    return X, U


class Model:
    def __init__(self, C, npca=NPCA):
        self.C, self.npca = C, npca

    def fit(self, X, U, y):
        parts = []
        if U is not None:
            self.su = StandardScaler().fit(U)
            self.pca = PCA(n_components=min(self.npca, U.shape[1], len(U) - 1), random_state=0).fit(self.su.transform(U))
            parts.append(self.pca.transform(self.su.transform(U)))
        if X is not None:
            parts.append(X)
        Z = np.hstack(parts); self.sc = StandardScaler().fit(Z)
        self.lr = LogisticRegression(C=self.C, class_weight="balanced", max_iter=3000).fit(self.sc.transform(Z), y)
        return self

    def score(self, X, U):
        parts = []
        if U is not None:
            parts.append(self.pca.transform(self.su.transform(U)))
        if X is not None:
            parts.append(X)
        return self.lr.decision_function(self.sc.transform(np.hstack(parts)))


def _sub(A, m):
    return None if A is None else A[m]


def fit_cv(X, U, y, g, inner=True):
    """Pick C by inner GroupKFold(5) on drivers (mean per-fold AUC), refit on all."""
    if not inner or len(np.unique(g)) < 3:
        return Model(0.1).fit(X, U, y)
    k = min(5, len(np.unique(g))); best, bC = -1, 0.1
    for C in CGRID:
        s = []
        for tr, te in GroupKFold(k).split(y, y, g):
            if len(np.unique(y[te])) < 2:
                continue
            m = Model(C).fit(_sub(X, tr), _sub(U, tr), y[tr]); s.append(roc_auc_score(y[te], m.score(_sub(X, te), _sub(U, te))))
        if np.mean(s) > best:
            best, bC = np.mean(s), C
    return Model(bC).fit(X, U, y)


def lodo(D, spec, ylab=None, idx=None):
    """Returns per-driver AUCs (dict) and pooled AUC, from leave-one-driver-out scores."""
    X, U = featurize(D, spec, idx)
    y = np.concatenate([(d["y"] if ylab is None else ylab[d["rid"]])[slice(None) if idx is None else idx[d["rid"]]] for d in D])
    g = np.concatenate([[k] * (len(d["y"]) if idx is None else len(d["y"][idx[d["rid"]]])) for k, d in enumerate(D)])
    s = np.zeros(len(y)); per = {}
    for k, d in enumerate(D):
        te = g == k; tr = ~te
        if te.sum() == 0:
            continue
        m = fit_cv(_sub(X, tr), _sub(U, tr), y[tr], g[tr])
        s[te] = m.score(_sub(X, te), _sub(U, te))
        if len(np.unique(y[te])) == 2:
            per[d["rid"]] = roc_auc_score(y[te], s[te])
    return per, roc_auc_score(y, s)


def within(D, spec):
    """Secondary: within-driver 5-fold CV over pairs (pairs kept together), PCA-8 on UBM."""
    per = {}
    for d in D:
        X, U = featurize([d], spec); y = d["y"]; g = d["pair"]; s = np.zeros(len(y))
        for tr, te in GroupKFold(5).split(y, y, g):
            m = Model(0.1, npca=8).fit(_sub(X, tr), _sub(U, tr), y[tr]); s[te] = m.score(_sub(X, te), _sub(U, te))
        per[d["rid"]] = roc_auc_score(y, s)
    return per


# ------------------------------------------------------------------ stats
def paired(a, b, D, nboot=2000, nflip=20000, seed=0):
    ids = [d["rid"] for d in D if d["rid"] in a and d["rid"] in b]
    dlt = np.array([a[i] - b[i] for i in ids]); r = np.random.default_rng(seed)
    boot = np.array([dlt[r.integers(0, len(dlt), len(dlt))].mean() for _ in range(nboot)])
    flips = np.array([(dlt * r.choice([-1, 1], len(dlt))).mean() for _ in range(nflip)])
    p = (1 + (flips >= dlt.mean()).sum()) / (1 + nflip)
    return dict(delta=float(dlt.mean()), ci=[float(np.percentile(boot, 2.5)), float(np.percentile(boot, 97.5))],
                p_signflip=float(p), n=len(ids), per_driver={i: float(x) for i, x in zip(ids, dlt)},
                a=float(np.mean([a[i] for i in ids])), b=float(np.mean([b[i] for i in ids])))


def holm(ps):
    p = np.asarray(ps, float); o = np.argsort(p); adj = np.empty_like(p); run = 0
    for r, i in enumerate(o):
        run = max(run, (len(p) - r) * p[i]); adj[i] = min(1, run)
    return adj.tolist()


# ------------------------------------------------------------------ run
ALL = list(HAND_NAMES)  # copy: "__n1" is appended to HAND_NAMES only when the N1 score exists
SPEC = {
    "HANDz": dict(hand="Hz", cols=ALL),
    "HAND": dict(hand="H", cols=ALL),
    "STEER": dict(hand="Hz", cols=VEHF),
    "TOT": dict(hand="H", cols=["time_on_task"]),
    "EYEEEGz": dict(hand="Hz", cols=EYE + EEGF),
}
for arm in ARMS:
    SPEC[f"{arm}+HANDz"] = dict(hand="Hz", cols=ALL, ubm=arm)
    SPEC[f"{arm}z"] = dict(ubm=arm)
SPEC["small_raw+HAND"] = dict(hand="H", cols=ALL, ubm="small", z=False)
SPEC["base_raw+HAND"] = dict(hand="H", cols=ALL, ubm="base", z=False)
SPEC["small+STEER"] = dict(hand="Hz", cols=VEHF, ubm="small")
SPEC["small+EYEEEGz"] = dict(hand="Hz", cols=EYE + EEGF, ubm="small")
SPEC["base+EYEEEGz"] = dict(hand="Hz", cols=EYE + EEGF, ubm="base")
SPEC["N1+HANDz"] = dict(hand="Hz", cols=ALL + ["__n1"])  # filled below if the sleep probe exists


def attach_n1(D, synth=False):
    """Adds the per-recording z-scored N1 score as an extra HAND column '__n1' (only used by N1+HANDz)."""
    if synth:
        for d in D:
            d["n1z"] = np.random.default_rng(3).normal(size=len(d["y"]))
    else:
        if not os.path.exists(f"{EMB}/sleep_probe_coef.npz") or not all("small_sleep6" in d["emb"] for d in D):
            return False
        cf = np.load(f"{EMB}/sleep_probe_coef.npz")
        for d in D:
            w = np.load(f"{EMB}/{d['rid']}__small_sleep6.npz")["mu"]; nseg = len(d["y"])
            L = ((w - cf["mean"]) / cf["scale"]) @ cf["coef"].T + cf["intercept"]
            P = np.exp(L - L.max(1, keepdims=True)); P /= P.sum(1, keepdims=True)
            n1 = P[:, int(cf["n1_index"])]
            seg = n1[:nseg * 4].reshape(nseg, 4).mean(1); ref = n1[nseg * 4:]
            d["n1z"] = (seg - ref.mean()) / (ref.std() + 1e-9); d["n1raw"] = seg
    for d in D:
        d["Hz"] = np.hstack([d["Hz"], d["n1z"][:, None]]); d["H"] = np.hstack([d["H"], d["n1z"][:, None]])
    if "__n1" not in HAND_NAMES:
        HAND_NAMES.append("__n1")
    return True


def main():
    t0 = time.time()
    D = synthetic() if args.synthetic else load_group(args.group)
    have_n1 = attach_n1(D, args.synthetic)
    arms_avail = [a for a in ARMS if all(a in d["emb"] for d in D)]
    res = dict(n_drivers=len(D), drivers=[d["rid"] for d in D], sites={d["rid"]: d["site"] for d in D},
               n_pairs={d["rid"]: int(len(d["y"]) // 2) for d in D}, arms=arms_avail, have_n1=have_n1, models={})
    names = [k for k in SPEC if (SPEC[k].get("ubm") is None or SPEC[k]["ubm"] in arms_avail) and (k != "N1+HANDz" or have_n1)]
    if args.only:
        names = [n for n in names if n in args.only.split(",")]
    for nm in names:
        per, pooled = lodo(D, SPEC[nm])
        res["models"][nm] = dict(per_driver=per, mean=float(np.mean(list(per.values()))), pooled=pooled)
        print(f"{nm:22s} mean per-driver AUC {res['models'][nm]['mean']:.3f} pooled {pooled:.3f}  [{time.time()-t0:.0f}s]", flush=True)
    M = res["models"]; cmp = {}
    def C(a, b):
        if a in M and b in M:
            cmp[f"{a} vs {b}"] = paired(M[a]["per_driver"], M[b]["per_driver"], D)
    for a in ("small", "base", "small_perm", "base_perm", "small_reg"):
        C(f"{a}+HANDz", "HANDz")
    C("N1+HANDz", "HANDz"); C("small+HANDz", "small_perm+HANDz"); C("base+HANDz", "base_perm+HANDz")
    C("small_raw+HAND", "HAND"); C("base_raw+HAND", "HAND"); C("small+STEER", "STEER")
    C("small+EYEEEGz", "EYEEEGz"); C("base+EYEEEGz", "EYEEEGz"); C("smallz", "small_permz"); C("basez", "base_permz")
    res["comparisons"] = cmp
    fam = [k for k in ("small+HANDz vs HANDz", "base+HANDz vs HANDz", "N1+HANDz vs HANDz") if k in cmp]
    res["holm_family"] = dict(zip(fam, holm([cmp[k]["p_signflip"] for k in fam])))
    # ---- kill tests that need extra fits
    kt = {}
    if "small+HANDz vs HANDz" in cmp:
        base_d = cmp["small+HANDz vs HANDz"]
        # K1b EOG-gated: both members of a pair below the recording's 75th pct of tile EOG RMS
        idx = {}
        for d in D:
            thr = np.percentile(d["eog_ref"], 75); ok_seg = d["eog"] <= thr
            okp = {p for p in np.unique(d["pair"]) if ok_seg[d["pair"] == p].all()}
            idx[d["rid"]] = np.array([p in okp for p in d["pair"]])
        Dg = [d for d in D if idx[d["rid"]].sum() >= 6]
        a, _ = lodo(Dg, SPEC["small+HANDz"], idx=idx); b, _ = lodo(Dg, SPEC["HANDz"], idx=idx)
        kt["K1b_eog_gated_small"] = paired(a, b, Dg); kt["K1b_eog_gated_small"]["n_pairs_kept"] = int(sum(idx[d["rid"]].sum() // 2 for d in Dg))
        # K5 flat-channel files excluded
        Df = [d for d in D if d["n_flat"] == 0]
        for arm in [x for x in ("small", "base") if x in arms_avail]:
            a, _ = lodo(Df, SPEC[f"{arm}+HANDz"]); b, _ = lodo(Df, SPEC["HANDz"])
            kt[f"K5_noflat_{arm}"] = paired(a, b, Df)
        # K6 single driver / site
        for k in [x for x in ("small+HANDz vs HANDz", "base+HANDz vs HANDz") if x in cmp]:
            pdv = cmp[k]["per_driver"]; vals = np.array(list(pdv.values())); keys = list(pdv)
            jack = [float(np.delete(vals, i).mean()) for i in range(len(vals))]
            top = keys[int(np.argmax(vals))]
            persite = {s: float(np.mean([pdv[r] for r in keys if res["sites"][r] == s])) for s in ("T1", "T3")}
            pos = vals[vals > 0].sum()
            Dd = [d for d in D if d["rid"] != top]
            sub = {r: v for r, v in pdv.items() if r != top}
            boot = np.random.default_rng(1)
            sv = np.array(list(sub.values()))
            bci = np.percentile([sv[boot.integers(0, len(sv), len(sv))].mean() for _ in range(2000)], [2.5, 97.5]).tolist()
            kt[f"K6_{k}"] = dict(jackknife_min=min(jack), jackknife_max=max(jack), top_driver=top,
                                 top_share_of_positive=float(vals.max() / pos) if pos > 0 else None,
                                 per_site=persite, drop_top_delta=float(sv.mean()), drop_top_ci=bci)
        # K7 site decodability (driver-grouped CV) of UBM vs HANDz features
        ys = np.concatenate([[1 if d["site"] == "T3" else 0] * len(d["y"]) for d in D])
        gs = np.concatenate([[k] * len(d["y"]) for k, d in enumerate(D)])
        for nm in ["HANDz", "smallz", "small_permz"] + (["basez"] if "base" in arms_avail else []):
            if nm not in SPEC:
                continue
            X, U = featurize(D, SPEC[nm]); s = np.zeros(len(ys))
            for tr, te in GroupKFold(min(5, len(D))).split(ys, ys, gs):
                m = Model(0.1).fit(_sub(X, tr), _sub(U, tr), ys[tr]); s[te] = m.score(_sub(X, te), _sub(U, te))
            kt[f"K7_site_auc_{nm}"] = float(roc_auc_score(ys, s))
    res["kill_tests"] = kt
    # ---- within-driver secondary
    wd = {}
    for nm in ["HANDz", "small+HANDz", "base+HANDz", "small_perm+HANDz"]:
        if nm in SPEC and (SPEC[nm].get("ubm") is None or SPEC[nm]["ubm"] in arms_avail):
            wd[nm] = within(D, SPEC[nm])
    res["within"] = {k: float(np.mean(list(v.values()))) for k, v in wd.items()}
    res["within_cmp"] = {f"{a} vs HANDz": paired(wd[a], wd["HANDz"], D) for a in wd if a != "HANDz"}
    # ---- shuffled-label null on the primary (swap labels within pairs)
    nulls = []
    if args.nnull > 0 and "small+HANDz" in M:
        r = np.random.default_rng(2026)
        for rep in range(args.nnull):
            ylab = {}
            for d in D:
                flip = r.random(int(d["pair"].max()) + 1) < 0.5
                ylab[d["rid"]] = np.where(flip[d["pair"]], 1 - d["y"], d["y"])
            a, _ = lodo(D, SPEC["small+HANDz"], ylab=ylab); b, _ = lodo(D, SPEC["HANDz"], ylab=ylab)
            ids = list(a); nulls.append((float(np.mean([a[i] for i in ids])), float(np.mean([a[i] - b[i] for i in ids]))))
            if rep % 20 == 0:
                print("null rep", rep, f"[{time.time()-t0:.0f}s]", flush=True)
        nulls = np.array(nulls)
        obs_auc = M["small+HANDz"]["mean"]; obs_d = cmp["small+HANDz vs HANDz"]["delta"]
        res["null"] = dict(n=len(nulls), auc_mean=float(nulls[:, 0].mean()), auc_95=float(np.percentile(nulls[:, 0], 95)),
                           p_auc=float((1 + (nulls[:, 0] >= obs_auc).sum()) / (1 + len(nulls))),
                           delta_mean=float(nulls[:, 1].mean()), delta_95=float(np.percentile(nulls[:, 1], 95)),
                           p_delta=float((1 + (nulls[:, 1] >= obs_d).sum()) / (1 + len(nulls))))
        np.save(args.out.replace(".json", "_null.npy"), nulls)
    res["seconds"] = time.time() - t0
    tmp = args.out + ".tmp"; json.dump(res, open(tmp, "w"), indent=1); os.replace(tmp, args.out)
    print("saved", args.out)


if __name__ == "__main__":
    main()
