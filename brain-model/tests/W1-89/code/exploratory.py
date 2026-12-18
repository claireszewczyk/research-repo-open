"""POST-HOC exploratory checks (not pre-registered), run after seeing the confirmatory results.
E1: is the depth-rating link (H3) bigger for UBM than HAND / PERM / TA? (subject bootstrap)
E2: does H3 survive partialling out true/sham, label, position and blink rate per trial?
E3: is P1 (true vs sham) distorted by the eye-state imbalance? Partial out blinks + occipital alpha at the trial level."""
import sys, os, glob, json, warnings
warnings.filterwarnings("ignore"); os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np, pandas as pd
from scipy import stats
sys.argv += [] ; RES = "DATA_DIR/work/results"; CACHE = "DATA_DIR/work/cache"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
rng = np.random.default_rng(890)
s1 = json.load(open(f"{RES}/s1_sleep_probe.json"))["results"]
KEY = {"ubm": "emb_ubm", "perm0": "emb_perm0", "perm1": "emb_perm1", "perm2": "emb_perm2", "hand": "hand"}
B = [dict(np.load(f, allow_pickle=True)) for f in sorted(glob.glob(f"{CACHE}/boas_*.npz"))]
yb = np.concatenate([b["stage"] for b in B]).astype(int)
probe = {}
for k in KEY:   # identical to analysis.py final probes (same C, same data)
    X = np.concatenate([b[KEY[k]] for b in B]).astype(np.float64); sc = StandardScaler().fit(X)
    m = LogisticRegression(C=s1[k]["final_C"], class_weight="balanced", max_iter=3000).fit(sc.transform(X), yb)
    probe[k] = (sc, m)
cond = pd.read_csv(f"{RES}/ds004572_conditions.csv").set_index("bids_id")
rows = []
for f in sorted(glob.glob(f"{CACHE}/h4572_*.npz")):
    d = dict(np.load(f, allow_pickle=True)); sub = os.path.basename(f)[6:-4]; bid = int(sub[4:])
    df = pd.DataFrame({"sub": sub, "seg": d["seg"].astype(str), "pos": d["pos"].astype(int), "blinks": d["blinks"],
                       "occ": d["hand"][:, 11], "ta": d["ta"]})
    for k, (sc, m) in probe.items(): df[k] = m.predict_proba(sc.transform(d[KEY[k]].astype(np.float64)))[:, 1]
    df = df[~df.seg.str.startswith("baseline")]
    t = df.groupby("pos").mean(numeric_only=True).reset_index(); t["sub"] = sub
    r = cond.loc[bid]
    t["true"] = [float(str(r[f"trial_type_{p}"]).upper() == "TRUE") for p in t.pos]
    t["lab"] = [float(str(r[f"description_type_{p}"]).lower() == "hypnosis") for p in t.pos]
    t["depth"] = [pd.to_numeric(r[f"hypnosis_depth_{p}"], errors="coerce") for p in t.pos]
    if len(t) == 4: rows.append(t)
T = pd.concat(rows, ignore_index=True)
def h3(tt, k):
    rs = [stats.spearmanr(g.depth, g[k])[0] for _, g in tt.groupby("sub") if g.depth.nunique() > 1 and g[k].nunique() > 1 and g.depth.notna().all()]
    return np.nanmean(rs)
out = {"note": "POST-HOC, not pre-registered", "n_subjects": int(T["sub"].nunique())}
feat = ["ubm", "hand", "ta", "perm0", "perm1", "perm2"]
out["E1_h3_mean_rho"] = {k: float(h3(T, k)) for k in feat}
subs = T["sub"].unique(); boots = {k: [] for k in ["ubm-hand", "ubm-maxperm", "ubm-ta"]}
for _ in range(2000):
    s = rng.choice(subs, len(subs)); tt = pd.concat([T[T["sub"] == x].assign(sub=f"{x}_{j}") for j, x in enumerate(s)])
    v = {k: h3(tt, k) for k in feat}
    boots["ubm-hand"].append(v["ubm"] - v["hand"]); boots["ubm-ta"].append(v["ubm"] - v["ta"])
    boots["ubm-maxperm"].append(v["ubm"] - max(v["perm0"], v["perm1"], v["perm2"]))
out["E1_bootstrap"] = {k: {"ci95": [float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))], "p_le0": float(np.mean(np.array(b) <= 0))} for k, b in boots.items()}
# E2: within-subject partial correlation, depth vs ubm controlling true, lab, pos, blinks, occ alpha
def demean(c): return T[c] - T.groupby("sub")[c].transform("mean")
ctrl = np.column_stack([demean(c) for c in ["true", "lab", "pos", "blinks", "occ"]])
def resid(c):
    y = demean(c).values; return y - ctrl @ np.linalg.lstsq(ctrl, y, rcond=None)[0]
ok = T.depth.notna().values
out["E2_partial_r_depth_vs"] = {k: float(stats.pearsonr(resid("depth")[ok], resid(k)[ok])[0]) for k in ["ubm", "hand", "ta", "perm0"]}
out["E2_partial_p"] = {k: float(stats.pearsonr(resid("depth")[ok], resid(k)[ok])[1]) for k in ["ubm", "hand", "ta", "perm0"]}
out["E2_note"] = "pooled within-subject partial correlation; df ignores subject demeaning (approximate p)"
# E3: P1 with trial-level blinks + occipital alpha as covariates
def fe(c, extra):
    cols = ["true", "lab", "pos"] + extra; X = np.column_stack([demean(x) for x in cols]); y = demean(c).values
    return float(np.linalg.lstsq(X, y, rcond=None)[0][0])
out["E3_P1_b_with_eye_covariates"] = {k: fe(k, ["blinks", "occ"]) for k in ["ubm", "hand", "ta", "perm0"]}
out["E3_P1_b_without"] = {k: fe(k, []) for k in ["ubm", "hand", "ta", "perm0"]}
out["E4_depth_true_minus_sham"] = float(T.groupby("sub").apply(lambda g: g.depth[g.true == 1].mean() - g.depth[g.true == 0].mean()).mean())
out["E4_depth_lab_minus_control"] = float(T.groupby("sub").apply(lambda g: g.depth[g.lab == 1].mean() - g.depth[g.lab == 0].mean()).mean())
json.dump(out, open(f"{RES}/exploratory_posthoc.json", "w"), indent=1)
print(json.dumps(out, indent=1))
