"""All pre-registered analyses for idea #87. usage: python analysis.py <featdir> <resultsdir> [nnull] [nboot]"""
import os, sys, glob, json, warnings
warnings.filterwarnings("ignore")
import numpy as np
from scipy.stats import spearmanr, wilcoxon
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.model_selection import GroupKFold
from sklearn.metrics import roc_auc_score
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C

featdir, resdir = sys.argv[1], sys.argv[2]
NNULL = int(sys.argv[3]) if len(sys.argv) > 3 else 200
NBOOT = int(sys.argv[4]) if len(sys.argv) > 4 else 2000
os.makedirs(resdir, exist_ok=True)
rng = np.random.default_rng(0)

# ---------- load ----------
rows = []
for f in sorted(glob.glob(os.path.join(featdir, "*", "*.npz"))):
    z = np.load(f, allow_pickle=False)
    if "empty" in z:
        continue
    n = len(z["cond"])
    rows.append(dict(ubm=z["ubm"], perm=z["perm"], hand=z["hand"], clamp=z["clampfrac"],
                     cond=z["cond"], ds=np.repeat(str(z["dataset"]), n),
                     sub=np.repeat(f"{z['dataset']}/{z['subject']}", n),
                     grp=np.repeat(str(z["group"]), n), pair=np.repeat(str(z["pair"]), n),
                     age=np.repeat(float(z["age"]), n)))
D = {k: np.concatenate([r[k] for r in rows]) for k in rows[0]}
ALIAS = {"synthA_inf": "ds005106", "synthA_ad": "ds003825", "synthB_inf": "ds004577", "synthB_ad": "ds004148"}
D["ds"] = np.array([ALIAS.get(x, x) for x in D["ds"]])  # dry-run only
PAIRMAP = {"ds005106": "A", "ds003825": "A", "ds004635": "B", "ds004148": "B", "ds004577": "X"}  # D4
D["pair"] = np.array([PAIRMAP.get(d, p) for d, p in zip(D["ds"], D["pair"])])
D["alpha"] = D["hand"][:, C.ALPHA_COLS]
D["y"] = (D["grp"] == "infant").astype(int)
ok = D["clamp"] <= 0.01
FEATS = ["ubm", "perm", "hand", "alpha"]


def sel(pair, cond="main"):
    m = ok & (D["pair"] == pair) & (D["cond"] == cond)
    # subjects need >= 3 windows
    subs, cnt = np.unique(D["sub"][m], return_counts=True)
    good = set(subs[cnt >= 3])
    return m & np.isin(D["sub"], list(good))


def probe():  # D5: max_iter 300 (lbfgs); same model as pre-registered (L2, C=1, balanced)
    return make_pipeline(StandardScaler(), LogisticRegression(C=1.0, class_weight="balanced", max_iter=300))


def subj_scores(p, m):
    subs = D["sub"][m]; u = np.unique(subs)
    s = np.array([p[subs == k].mean() for k in u])
    y = np.array([D["y"][m][subs == k][0] for k in u])
    return u, s, y


def auc(y, s):
    return float(roc_auc_score(y, s)) if len(np.unique(y)) == 2 else float("nan")


R = {"n_windows_total": int(len(ok)), "n_windows_rejected_clamp": int((~ok).sum())}
cnt = {}
for pr in ("A", "B"):
    for g in ("infant", "adult"):
        m = sel(pr) & (D["grp"] == g)
        cnt[f"{pr}_{g}"] = {"subjects": int(len(np.unique(D["sub"][m]))), "windows": int(m.sum()),
                            "rejected": int(((~ok) & (D["pair"] == pr) & (D["grp"] == g) & (D["cond"] == "main")).sum())}
R["counts"] = cnt

# ---------- H1 within pair ----------
H1 = {}
for pr in ("A", "B"):
    m = sel(pr); H1[pr] = {}
    for ft in FEATS:
        X, y, g = D[ft][m], D["y"][m], D["sub"][m]
        pred = np.zeros(m.sum())
        for tr, te in GroupKFold(10).split(X, y, g):
            pred[te] = probe().fit(X[tr], y[tr]).predict_proba(X[te])[:, 1]
        _, s, yy = subj_scores(pred, m)
        H1[pr][ft] = auc(yy, s)
R["H1_within_pair_subject_auc"] = H1

# ---------- H2 cross pair ----------
fits, H2, SC = {}, {}, {}
for tr_p, te_p in (("A", "B"), ("B", "A")):
    mtr, mte = sel(tr_p), sel(te_p)
    key = f"{tr_p}->{te_p}"; H2[key] = {}
    for ft in FEATS:
        pr = probe().fit(D[ft][mtr], D["y"][mtr])
        fits[(tr_p, ft)] = pr
        p = pr.predict_proba(D[ft][mte])[:, 1]
        u, s, y = subj_scores(p, mte)
        SC[(key, ft)] = (u, s, y, p)
        H2[key][ft] = auc(y, s)
R["H2_cross_pair_subject_auc"] = H2
R["H2_mean_of_directions"] = {ft: float(np.mean([H2[k][ft] for k in H2])) for ft in FEATS}

# ---------- bootstrap UBM vs others ----------
def boot_diff(key, a, b):
    u, sa, y, _ = SC[(key, a)]; _, sb, _, _ = SC[(key, b)]
    i1, i0 = np.where(y == 1)[0], np.where(y == 0)[0]
    d = []
    for _ in range(NBOOT):
        idx = np.r_[rng.choice(i1, len(i1)), rng.choice(i0, len(i0))]
        d.append(auc(y[idx], sa[idx]) - auc(y[idx], sb[idx]))
    return np.array(d)

CMP = {}
for other in ("perm", "hand", "alpha"):
    ds_ = [boot_diff(k, "ubm", other) for k in H2]
    dmean = (ds_[0] + ds_[1]) / 2
    CMP[other] = {"delta_point": float(R["H2_mean_of_directions"]["ubm"] - R["H2_mean_of_directions"][other]),
                  "p_one_sided": float((1 + (dmean <= 0).sum()) / (1 + NBOOT)),
                  "ci95": [float(np.percentile(dmean, 2.5)), float(np.percentile(dmean, 97.5))]}
R["UBM_vs_controls_bootstrap"] = CMP

# ---------- shuffled-label null ----------
def null_auc(tr_p, te_p, ft, mte_override=None, n=NNULL, seed=1):
    r = np.random.default_rng(seed)
    mtr = sel(tr_p); mte = sel(te_p) if mte_override is None else mte_override
    subs = D["sub"][mtr]; u = np.unique(subs)
    ylab = {k: D["y"][mtr][subs == k][0] for k in u}
    perms = [dict(zip(u, r.permutation([ylab[k] for k in u]))) for _ in range(n)]
    Xtr, Xte = D[ft][mtr], D[ft][mte]
    def one(perm):
        yy = np.array([perm[k] for k in subs])
        p = probe().fit(Xtr, yy).predict_proba(Xte)[:, 1]
        _, s, y = subj_scores(p, mte)
        return auc(y, s)
    from joblib import Parallel, delayed
    out = Parallel(n_jobs=4)(delayed(one)(pm) for pm in perms)
    print("null done", tr_p, te_p, ft, flush=True)
    return np.array(out)

NULL = {}
for tr_p, te_p in (("A", "B"), ("B", "A")):
    key = f"{tr_p}->{te_p}"
    nz = null_auc(tr_p, te_p, "ubm", seed=11 if tr_p == "A" else 12)
    NULL[key] = {"observed": H2[key]["ubm"], "null_mean": float(nz.mean()), "null_95": float(np.percentile(nz, 95)),
                 "p": float((1 + (nz >= H2[key]["ubm"]).sum()) / (1 + len(nz))), "n": int(len(nz))}
R["shuffled_label_null"] = NULL

# ---------- K2 alpha-matched ----------
def alpha_match(m, seed=0):
    r = np.random.default_rng(seed)
    a = D["hand"][:, C.HAND_NAMES.index("rel_alpha")]
    idx = np.where(m)[0]
    q = np.quantile(a[idx], np.linspace(0, 1, 11))
    b = np.clip(np.searchsorted(q, a[idx], side="right") - 1, 0, 9)
    keep = []
    for k in range(10):
        ii = idx[b == k]; i1 = ii[D["y"][ii] == 1]; i0 = ii[D["y"][ii] == 0]
        n = min(len(i1), len(i0))
        if n:
            keep += list(r.choice(i1, n, replace=False)) + list(r.choice(i0, n, replace=False))
    mm = np.zeros_like(m); mm[keep] = True
    subs, c = np.unique(D["sub"][mm], return_counts=True)
    return mm & np.isin(D["sub"], subs[c >= 3])

K2 = {}
for tr_p, te_p in (("A", "B"), ("B", "A")):
    key = f"{tr_p}->{te_p}"; mm = alpha_match(sel(te_p)); K2[key] = {}
    if len(np.unique(D["y"][mm])) < 2:
        K2[key] = {ft: float("nan") for ft in FEATS}
        K2[key].update(n_windows=int(mm.sum()), null_p=1.0, note="no alpha overlap between groups: untestable, counted as fail")
        continue
    for ft in FEATS:
        p = fits[(tr_p, ft)].predict_proba(D[ft][mm])[:, 1]
        _, s, y = subj_scores(p, mm)
        K2[key][ft] = auc(y, s)
    K2[key]["n_subjects"] = {"infant": int(len(np.unique(D["sub"][mm & (D["y"] == 1)]))),
                             "adult": int(len(np.unique(D["sub"][mm & (D["y"] == 0)])))}
    K2[key]["n_windows"] = int(mm.sum())
    nz = null_auc(tr_p, te_p, "ubm", mte_override=mm, seed=21 if tr_p == "A" else 22)
    K2[key]["null_p"] = float((1 + (nz >= K2[key]["ubm"]).sum()) / (1 + len(nz)))
R["K2_alpha_matched_subject_auc"] = K2

# ---------- K3 synthetic alpha removal ----------
def frac(tr_p, ft, m_from, m_to, m_inf):
    pr = fits[(tr_p, ft)]
    f = lambda m: subj_scores(pr.predict_proba(D[ft][m])[:, 1], m)
    u0, s0, _ = f(m_from); u1, s1, _ = f(m_to); _, si, _ = f(m_inf)
    common = sorted(set(u0) & set(u1))
    a0 = np.array([s0[list(u0).index(k)] for k in common]); a1 = np.array([s1[list(u1).index(k)] for k in common])
    gap = si.mean() - a0.mean()
    return {"F": float((a1.mean() - a0.mean()) / gap) if gap != 0 else float("nan"),
            "adult_before": float(a0.mean()), "adult_after": float(a1.mean()), "infant": float(si.mean()),
            "n_paired": len(common),
            "wilcoxon_p": float(wilcoxon(a1, a0).pvalue) if len(common) > 5 else float("nan")}

K3 = {}
for tr_p, te_p in (("A", "B"), ("B", "A")):
    key = f"{tr_p}->{te_p}"
    m_ad = sel(te_p) & (D["y"] == 0)
    m_bs = ok & (D["pair"] == te_p) & (D["cond"] == "bs") & (D["y"] == 0)
    m_inf = sel(te_p) & (D["y"] == 1)
    K3[key] = {ft: frac(tr_p, ft, m_ad, m_bs, m_inf) for ft in FEATS}
R["K3_synthetic_alpha_removal"] = K3
R["K3_F_syn_ubm_mean"] = float(np.nanmean([K3[k]["ubm"]["F"] for k in K3]))

# ---------- K4 natural EC -> EO (ds004148, probe trained on A) ----------
m_ec = ok & (D["ds"] == "ds004148") & (D["cond"] == "ec")
m_eo = sel("B") & (D["ds"] == "ds004148")
m_infB = sel("B") & (D["y"] == 1)
R["K4_natural_eyes_closed_to_open"] = {ft: frac("A", ft, m_ec, m_eo, m_infB) for ft in FEATS}
# synthetic-style control
for ds_ in ("synthB_ad",):
    pass

# ---------- K5 within-infant age gradient (probe trained on pair B, scored on ds005106) ----------
K5 = {}
m5 = sel("A") & (D["ds"] == "ds005106")
for ft in FEATS:
    p = fits[("B", ft)].predict_proba(D[ft][m5])[:, 1]
    u, s, _ = subj_scores(p, m5)
    ages = np.array([D["age"][m5][D["sub"][m5] == k][0] for k in u])
    rho, pv = spearmanr(s, ages)
    K5[ft] = {"rho": float(rho), "p_one_sided": float(pv / 2 if rho < 0 else 1 - pv / 2), "n": int(len(u))}
R["K5_age_gradient_ds005106"] = K5

# ---------- exploratory: ds004577 eyes-closed vs eyes-open (sleep contamination) ----------
m_ec4 = ok & (D["ds"] == "ds004577") & (D["cond"] == "ec")   # D4: likely-sleep infants
m_eo4 = sel("B") & (D["y"] == 1)                               # awake infants of pair B (ds004635)
EXP = {}
for ft in FEATS:
    pr = fits[("A", ft)]
    u0, s0, _ = subj_scores(pr.predict_proba(D[ft][m_eo4])[:, 1], m_eo4) if m_eo4.any() else ([], np.array([]), 0)
    u1, s1, _ = subj_scores(pr.predict_proba(D[ft][m_ec4])[:, 1], m_ec4) if m_ec4.any() else ([], np.array([]), 0)
    EXP[ft] = {"eyes_open_mean": float(np.mean(s0)) if len(s0) else None,
               "eyes_closed_mean": float(np.mean(s1)) if len(s1) else None,
               "n_eo": len(u0), "n_ec": len(u1)}
R["EXPL_ds004577_eyes_closed_vs_open"] = EXP
R["EXPL_ds004577_note"] = "eyes_open_mean = awake pair-B infants (ds004635); eyes_closed_mean = ds004577 eyes-closed (likely sleep); both scored by the pair-A probe"
K5b = {}
m5b = sel("B") & (D["y"] == 1)
for ft in FEATS:
    p = fits[("A", ft)].predict_proba(D[ft][m5b])[:, 1]
    u, s, _ = subj_scores(p, m5b)
    ages = np.array([D["age"][m5b][D["sub"][m5b] == k][0] for k in u])
    rho, pv = spearmanr(s, ages)
    K5b[ft] = {"rho": float(rho), "p_one_sided": float(pv / 2 if rho < 0 else 1 - pv / 2), "n": int(len(u))}
R["EXPL_K5b_age_gradient_ds004635_probeA"] = K5b

# ---------- Holm ----------
fam = {"null_A->B": NULL["A->B"]["p"], "null_B->A": NULL["B->A"]["p"],
       "UBM>PERM": CMP["perm"]["p_one_sided"], "UBM>HAND": CMP["hand"]["p_one_sided"],
       "UBM>ALPHA": CMP["alpha"]["p_one_sided"],
       "alpha_matched": float(np.mean([K2[k]["null_p"] for k in K2])),
       "K5_age": K5["ubm"]["p_one_sided"]}
order = sorted(fam, key=fam.get); m = len(fam); adj = {}; run = 0
for i, k in enumerate(order):
    run = max(run, min(1.0, (m - i) * fam[k])); adj[k] = run
R["holm"] = {"raw": fam, "adjusted": adj}

# ---------- decisions ----------
h2m = R["H2_mean_of_directions"]
dec = {
    "H1": all(H1[p]["ubm"] >= 0.90 for p in H1),
    "H2": all(H2[k]["ubm"] >= 0.80 for k in H2) and adj["null_A->B"] < 0.05 and adj["null_B->A"] < 0.05,
    "H2_PERM": CMP["perm"]["delta_point"] >= 0.05 and adj["UBM>PERM"] < 0.05,
    "H2_HAND": CMP["hand"]["delta_point"] >= 0.03 and adj["UBM>HAND"] < 0.05,
    "K1_not_alpha_only": CMP["alpha"]["delta_point"] >= 0.05 and adj["UBM>ALPHA"] < 0.05,
    "K2_alpha_matched": all(np.nan_to_num(K2[k]["ubm"]) >= 0.75 for k in K2) and adj["alpha_matched"] < 0.05,
    "K3_F_syn_below_0.5": bool(R["K3_F_syn_ubm_mean"] < 0.5),
    "K5_age_gradient": K5["ubm"]["rho"] < 0 and adj["K5_age"] < 0.05,
}
if not (dec["H1"] and dec["H2"]):
    grade = "BROKEN"
elif all(dec[k] for k in ("H2_PERM", "K1_not_alpha_only", "K2_alpha_matched", "K3_F_syn_below_0.5", "K5_age_gradient")):
    grade = "READY"
else:
    grade = "FRAGILE"
R["decisions"] = dec
R["readiness_grade"] = grade
R["H4_drug_transfer"] = "BLOCKED: no reachable psychedelic EEG/MEG (see docs/preregistration.md section 0)"
C.write_json_atomic(os.path.join(resdir, "main_results.json"), R)

# per-subject scores for transparency
subj = {}
for (key, ft), (u, s, y, _) in SC.items():
    subj[f"{key}|{ft}"] = [{"subject": str(a), "score": float(b), "infant": int(c)} for a, b, c in zip(u, s, y)]
C.write_json_atomic(os.path.join(resdir, "subject_scores_cross_pair.json"), subj)
print(json.dumps({"grade": grade, "decisions": dec, "H1": H1, "H2": H2, "K3_F": R["K3_F_syn_ubm_mean"]}, indent=1, default=float))
