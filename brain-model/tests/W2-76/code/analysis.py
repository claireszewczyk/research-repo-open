"""Pre-registered analysis for the W2 #76 SUBSTITUTE (ds003570 improviser vs classical, person-level).
Usage: python analysis.py [--synthetic] [--nnull N]
"""
import json, os, sys, glob, time
import numpy as np, pandas as pd
from joblib import Parallel, delayed
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GridSearchCV, GroupKFold, StratifiedKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import roc_auc_score

R = "DATA_DIR/w2_76/results"
SYN = "--synthetic" in sys.argv
NNULL = int(sys.argv[sys.argv.index("--nnull") + 1]) if "--nnull" in sys.argv else 200
NREP = 2 if "--quick" in sys.argv else 10
CGRID = [1e-3, 1e-2, 1e-1, 1, 10, 100]
OUT = f"{R}/analysis_synthetic" if SYN else f"{R}/analysis"
os.makedirs(OUT, exist_ok=True)


def save_json(obj, name):
    tmp = f"{OUT}/{name}.tmp"; json.dump(obj, open(tmp, "w"), indent=1, default=float); os.replace(tmp, f"{OUT}/{name}")


# ---------------------------------------------------------------- data
def load():
    rows, W = [], {}
    for fp in sorted(glob.glob(f"{R}/subjects/sub-*.npz")):
        sub = os.path.basename(fp)[:-4]
        d = np.load(fp, allow_pickle=False); m = json.loads(str(d["meta"]))
        rows.append(dict(sub=sub, **{k: v for k, v in m.items() if k not in ("hand_names", "x_shape", "missing")},
                         missing=",".join(m.get("missing", []) or [])))
        if m.get("include"):
            W[sub] = {k: d[k] for k in ("ubm", "perm", "hand", "frac")}
            hand_names = m["hand_names"]
    scr = pd.DataFrame(rows)
    scr.to_csv(f"{R}/screening.csv", index=False)
    return scr, W, hand_names


def synthetic():
    rng = np.random.default_rng(1)
    part = pd.read_csv(f"{R}/participants.tsv", sep="\t")
    W = {}
    for _, r in part.iterrows():
        y = r.group == "Imp"
        W[r.participant_id] = dict(ubm=rng.standard_normal((150, 384)) + 0.15 * y, perm=rng.standard_normal((150, 384)),
                                   hand=rng.standard_normal((150, 31)), frac=np.linspace(0, 1, 150))
    scr = pd.DataFrame(dict(sub=list(W), include=True, behav_rate=rng.random(len(W)), line60=rng.random(len(W)),
                            logvar_raw=rng.random(len(W)), n_flat=0, sfreq=2048, read_pnts=rng.random(len(W)), truncated_frac=0))
    return scr, W, [f"h{i}" for i in range(31)]


# ---------------------------------------------------------------- probes
def wprobe(Xtr, ytr, gtr, seed):
    n_in = min(5, len(np.unique(gtr)))
    m = GridSearchCV(make_pipeline(StandardScaler(), LogisticRegression(class_weight="balanced", max_iter=2000)),
                     {"logisticregression__C": CGRID}, cv=GroupKFold(n_in), scoring="roc_auc", n_jobs=1)
    m.fit(Xtr, ytr, groups=gtr)
    return m


def person_splits(y, seed):
    return list(StratifiedKFold(5, shuffle=True, random_state=seed).split(np.zeros(len(y)), y))


def window_cv(feat, persons, ylab, seeds, mask=None, zsex=None):
    """feat: dict person -> (nw, d). Returns person scores averaged over seeds (array aligned to persons)."""
    y = np.array([ylab[p] for p in persons])
    jobs = []
    for seed in seeds:
        for tr, te in person_splits(y, seed):
            jobs.append((seed, tr, te))

    def run(seed, tr, te):
        def stack(idx):
            X, Y, G, S = [], [], [], []
            for i in idx:
                p = persons[i]; f = feat[p]
                mk = np.ones(len(f), bool) if mask is None else mask[p]
                X.append(f[mk]); Y.append(np.full(mk.sum(), y[i])); G.append(np.full(mk.sum(), i))
                S.append(np.full(mk.sum(), zsex[p] if zsex is not None else 0))
            return np.concatenate(X), np.concatenate(Y), np.concatenate(G), np.concatenate(S)
        Xtr, Ytr, Gtr, Str = stack(tr); Xte, _, Gte, Ste = stack(te)
        if zsex is not None:  # z-score within sex using training-fold statistics
            Xtr, Xte = Xtr.copy(), Xte.copy()
            for s in np.unique(Str):
                mu, sd = Xtr[Str == s].mean(0), Xtr[Str == s].std(0) + 1e-9
                Xtr[Str == s] = (Xtr[Str == s] - mu) / sd
                if (Ste == s).any(): Xte[Ste == s] = (Xte[Ste == s] - mu) / sd
        m = wprobe(Xtr, Ytr, Gtr, seed)
        pw = m.predict_proba(Xte)[:, 1]
        return seed, {int(i): float(pw[Gte == i].mean()) for i in te}

    res = Parallel(n_jobs=4)(delayed(run)(*j) for j in jobs)
    sc = np.zeros((len(seeds), len(persons)))
    for seed, d in res:
        for i, v in d.items(): sc[seeds.index(seed), i] = v
    return sc.mean(0)


def person_cv(Xp, y, seeds):
    sc = np.zeros((len(seeds), len(y)))
    for k, seed in enumerate(seeds):
        for tr, te in person_splits(y, seed):
            m = GridSearchCV(make_pipeline(StandardScaler(), LogisticRegression(class_weight="balanced", max_iter=2000)),
                             {"logisticregression__C": CGRID}, cv=StratifiedKFold(3, shuffle=True, random_state=seed), scoring="roc_auc")
            m.fit(Xp[tr], y[tr]); sc[k, te] = m.predict_proba(Xp[te])[:, 1]
    return sc.mean(0)


def boot_diff(y, a, b, n=2000, seed=0):
    rng = np.random.default_rng(seed); obs = roc_auc_score(y, a) - roc_auc_score(y, b); d = []
    for _ in range(n):
        ii = rng.integers(0, len(y), len(y))
        if len(np.unique(y[ii])) < 2: continue
        d.append(roc_auc_score(y[ii], a[ii]) - roc_auc_score(y[ii], b[ii]))
    d = np.array(d)
    return dict(diff=obs, lo=float(np.percentile(d, 2.5)), hi=float(np.percentile(d, 97.5)), p=float((d <= 0).mean()))


def boot_auc(y, s, n=2000, seed=0):
    rng = np.random.default_rng(seed); v = []
    for _ in range(n):
        ii = rng.integers(0, len(y), len(y))
        if len(np.unique(y[ii])) < 2: continue
        v.append(roc_auc_score(y[ii], s[ii]))
    return dict(auc=float(roc_auc_score(y, s)), lo=float(np.percentile(v, 2.5)), hi=float(np.percentile(v, 97.5)))


def holm(p):
    p = np.asarray(p, float); o = np.argsort(p); adj = np.empty_like(p); run = 0
    for r, i in enumerate(o):
        run = max(run, (len(p) - r) * p[i]); adj[i] = min(1, run)
    return adj


# ---------------------------------------------------------------- main
def main():
    t0 = time.time()
    scr, W, hn = synthetic() if SYN else load()
    part = pd.read_csv(f"{R}/participants.tsv", sep="\t").set_index("participant_id")
    persons = sorted(W)
    y = np.array([int(part.loc[p, "group"] == "Imp") for p in persons])
    ylab = dict(zip(persons, y))
    sex = {p: int(part.loc[p, "gender"] == "M") for p in persons}
    print("n persons", len(persons), "Imp", y.sum(), "Cl", (1 - y).sum(), flush=True)
    seeds = list(range(NREP))
    F = {"UBM": {p: W[p]["ubm"] for p in persons}, "PERM": {p: W[p]["perm"] for p in persons},
         "HAND": {p: W[p]["hand"] for p in persons},
         "UBM+HAND": {p: np.hstack([W[p]["ubm"], W[p]["hand"]]) for p in persons}}
    out = {"n": len(persons), "n_imp": int(y.sum()), "n_cl": int((1 - y).sum()), "persons": persons,
           "sex_by_group": pd.crosstab(y, [sex[p] for p in persons]).to_dict()}
    scores = {}
    for k, f in F.items():
        scores[k] = window_cv(f, persons, ylab, seeds); out[k] = boot_auc(y, scores[k])
        print(k, out[k], round(time.time() - t0), flush=True)
    # person-level twin models
    sc = scr.set_index("sub").loc[persons]
    Xs = np.array([[sex[p]] for p in persons], float)
    hand_map = {"R": 0, "L": 1, "A": 2}
    Xah = np.array([[part.loc[p, "age"], part.loc[p, "handedness"] == "L", part.loc[p, "handedness"] == "A"] for p in persons], float)
    Xb = sc[["behav_rate"]].to_numpy(float)
    Xn = sc[["line60", "logvar_raw", "n_flat", "sfreq", "read_pnts", "truncated_frac"]].to_numpy(float)
    for k, X in [("SEX_ONLY", Xs), ("AGE_HAND", Xah), ("BEHAV", Xb), ("NUISANCE", Xn)]:
        scores[k] = person_cv(X, y, seeds); out[k] = boot_auc(y, scores[k]); print(k, out[k], flush=True)
    for k in ["UBM", "PERM", "HAND"]:  # feature + nuisance, person level: append mean window score
        Xc = np.column_stack([Xn, scores[k]])  # note: score is already out-of-fold
        scores[k + "+NUIS"] = person_cv(Xc, y, seeds); out[k + "+NUIS"] = boot_auc(y, scores[k + "+NUIS"])
    # primary comparisons
    cmp = {"H1_UBM_vs_HAND": boot_diff(y, scores["UBM"], scores["HAND"]),
           "H2_UBM_vs_PERM": boot_diff(y, scores["UBM"], scores["PERM"]),
           "H4_UBMHAND_vs_HAND": boot_diff(y, scores["UBM+HAND"], scores["HAND"]),
           "PERM_vs_HAND": boot_diff(y, scores["PERM"], scores["HAND"]),
           "UBM_vs_SEX": boot_diff(y, scores["UBM"], scores["SEX_ONLY"]),
           "UBM_vs_NUIS": boot_diff(y, scores["UBM"], scores["NUISANCE"]),
           "UBMNUIS_vs_NUIS": boot_diff(y, scores["UBM+NUIS"], scores["NUISANCE"]),
           "UBM_vs_BEHAV": boot_diff(y, scores["UBM"], scores["BEHAV"])}
    out["comparisons"] = cmp
    save_json(out, "main_partial.json")
    # ---- kill tests (UBM, PERM, HAND side by side)
    hidx = {n: i for i, n in enumerate(hn)}
    allh = np.concatenate([W[p]["hand"] for p in persons])
    emg_cols = [hidx[n] for n in hn if n.startswith("relpow_30-75_front") or n.startswith("relpow_30-75_cent")] if not SYN else [0]
    eye_col = hidx.get("Fp_delta_blink", 1)
    emg_thr = np.percentile(allh[:, emg_cols].mean(1), 80); eye_thr = np.percentile(allh[:, eye_col], 80)
    masks = {"K3_EMG_gate": {p: W[p]["hand"][:, emg_cols].mean(1) <= emg_thr for p in persons},
             "K4_EYE_gate": {p: W[p]["hand"][:, eye_col] <= eye_thr for p in persons},
             "K5_first_half": {p: W[p]["frac"] < 0.5 for p in persons},
             "K5_second_half": {p: W[p]["frac"] >= 0.5 for p in persons}}
    kills = {}
    for km, mk in masks.items():
        kills[km] = {"windows_kept_frac": float(np.mean(np.concatenate(list(mk.values()))))}
        for k in ["UBM", "PERM", "HAND"]:
            s = window_cv(F[k], persons, ylab, seeds[:3], mask=mk); kills[km][k] = boot_auc(y, s)
        print(km, kills[km], round(time.time() - t0), flush=True)
    kills["K1c_within_sex_z"] = {}
    for k in ["UBM", "PERM", "HAND"]:
        s = window_cv(F[k], persons, ylab, seeds[:3], zsex=sex); kills["K1c_within_sex_z"][k] = boot_auc(y, s)
    # K1b within-sex AUC from main scores
    kb = {}
    for k in ["UBM", "PERM", "HAND", "UBM+HAND"]:
        per = {}
        for sx, name in [(1, "M"), (0, "F")]:
            ii = np.array([sex[p] == sx for p in persons])
            n1, n0 = int(y[ii].sum()), int((1 - y[ii]).sum())
            per[name] = dict(n_imp=n1, n_cl=n0, auc=float(roc_auc_score(y[ii], scores[k][ii])) if min(n1, n0) >= 3 else None)
        vals = [v["auc"] for v in per.values() if v["auc"] is not None]
        per["mean_eligible"] = float(np.mean(vals)) if vals else None
        kb[k] = per
    kills["K1b_within_sex_auc"] = kb
    print("K1", kills["K1b_within_sex_auc"], kills["K1c_within_sex_z"], flush=True)
    out["kills"] = kills
    save_json(out, "main.json")
    np.savez(f"{OUT}/person_scores.npz", persons=np.array(persons), y=y, **{k.replace("+", "_"): v for k, v in scores.items()})
    # ---- shuffled-label null for UBM and PERM (1 repeat, seed 0), observed counterpart on same split
    obs1 = {k: roc_auc_score(y, window_cv(F[k], persons, ylab, [0])) for k in ["UBM", "PERM"]}
    rng = np.random.default_rng(123); null = {"UBM": [], "PERM": []}
    for r in range(NNULL):
        yp = rng.permutation(y); yl = dict(zip(persons, yp))
        for k in ["UBM", "PERM"]:
            null[k].append(roc_auc_score(yp, window_cv(F[k], persons, yl, [0])))
        if r % 10 == 9:
            print("null", r + 1, round(time.time() - t0), flush=True)
            save_json({"obs_seed0": obs1, "null": null}, "null_partial.json")
    nul = {k: dict(obs_seed0=obs1[k], null_mean=float(np.mean(v)), null_95=float(np.percentile(v, 95)),
                   p=float((1 + np.sum(np.array(v) >= obs1[k])) / (1 + len(v))), n=len(v)) for k, v in null.items()}
    out["null"] = nul
    pv = [cmp["H1_UBM_vs_HAND"]["p"], cmp["H2_UBM_vs_PERM"]["p"], nul["UBM"]["p"], cmp["H4_UBMHAND_vs_HAND"]["p"]]
    out["holm"] = dict(zip(["H1", "H2", "H3", "H4"], [dict(p=p, p_holm=h) for p, h in zip(pv, holm(pv))]))
    out["secs"] = time.time() - t0
    save_json(out, "main.json"); save_json(null, "null_values.json")
    print("DONE", json.dumps(out["holm"]), flush=True)


if __name__ == "__main__":
    main()
