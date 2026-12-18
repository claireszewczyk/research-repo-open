"""Pre-registered analysis for R3-80 (docs/04_preregistration.md). Writes results/*.csv, results/summary.json."""
import glob, json, sys, os
import numpy as np, pandas as pd
from scipy.stats import wilcoxon, spearmanr
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.metrics import roc_auc_score

R = "DATA_DIR/r380"
OUT = f"{R}/results"; os.makedirs(OUT, exist_ok=True)
FEATS = ["UBM", "PERM", "HAND"]
summary = {}

# ---------------- S1 probe ----------------
split = pd.read_csv(f"{R}/meta/boas_split.tsv", sep="\t", header=None, names=["sub", "set"])
def load_sleep(subs):
    X = {k: [] for k in FEATS}; y = []; who = []
    for s in subs:
        f = f"{R}/data/feat/sleep/{s}.npz"
        if not os.path.exists(f): continue
        d = np.load(f)
        for k in FEATS: X[k].append(d[k])
        y.append(d["labels"]); who += [s] * len(d["labels"])
    return {k: np.concatenate(v) for k, v in X.items()}, np.concatenate(y), np.array(who)

Xtr, ytr, wtr = load_sleep(split[split.set == "TRAIN"]["sub"])
Xga, yga, wga = load_sleep(split[split.set == "GATE"]["sub"])
summary["S1"] = {"n_train_people": int(len(set(wtr))), "n_gate_people": int(len(set(wga))),
                 "train_counts": np.bincount(ytr, minlength=5).tolist(), "gate_counts": np.bincount(yga, minlength=5).tolist()}
probes = {}
for k in FEATS:
    clf = make_pipeline(StandardScaler(), LogisticRegression(C=1.0, class_weight="balanced", max_iter=2000))
    clf.fit(Xtr[k], ytr); probes[k] = clf
    P = clf.predict_proba(Xga[k])
    m = np.isin(yga, [0, 2])
    auc_n2 = roc_auc_score(yga[m] == 2, P[m, 2])
    m2 = np.isin(yga, [0, 2, 3])
    auc_s = roc_auc_score(np.isin(yga[m2], [2, 3]), P[m2, 2] + P[m2, 3])
    acc = float((P.argmax(1) == yga).mean())
    summary["S1"][k] = {"gate_auc_N2_vs_W_PN2": float(auc_n2), "gate_auc_N2N3_vs_W_S": float(auc_s), "gate_5class_acc": acc}
summary["K5_stop"] = bool(summary["S1"]["UBM"]["gate_auc_N2_vs_W_PN2"] < 0.80)

def score(k, X):
    P = probes[k].predict_proba(X)
    return P[:, 2] + P[:, 3], P[:, 2]

rng_boot = np.random.default_rng(1)
def boot_ci(diff, n=10000, rng=None):
    rng = rng or np.random.default_rng(1)
    diff = np.asarray(diff); idx = rng.integers(0, len(diff), (n, len(diff)))
    m = diff[idx].mean(1)
    return [float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))]

def wil(x):
    x = np.asarray(x)
    if len(x) < 3: return float("nan")
    return float(wilcoxon(x, alternative="greater").pvalue)

# ---------------- ds002094 ----------------
def load_person(ds, f, muscle_pct=95):
    d = np.load(f, allow_pickle=True)
    meta = d["meta"]; prev, nxt, mus = meta[:, 2], meta[:, 3], meta[:, 4]
    out = {"sub": os.path.basename(f)[:-4]}
    if ds == "ds002094":
        g_ipi = (prev >= 4.1) & (nxt >= 4.1)
    else:
        g_ipi = nxt >= 2.1
    thr = np.nanpercentile(mus[g_ipi], muscle_pct) if g_ipi.any() else np.inf
    g_mus = g_ipi & (mus <= thr)
    out.update(d=d, meta=meta, g=g_mus, conds=d["conds"])
    return out

rows = []; pulse_rows = []; tc_rows = []; amp_rows = []
files = sorted(f for f in glob.glob(f"{R}/data/feat/ds002094/*.npz") if ".tmp" not in f)
S = {}
for f in files:
    P = load_person("ds002094", f)
    d = P["d"]; g = P["g"]
    gpair = g & d["pre_ok"] & d["post_ok"]
    g300 = g & d["pre_ok"] & d["post300_ok"]
    if gpair.sum() < 20:
        rows.append({"sub": P["sub"], "excluded": True, "n": int(gpair.sum())}); continue
    r = {"sub": P["sub"], "excluded": False, "n": int(gpair.sum()), "n_total": int(len(g)), "n_ipi_mus": int(g.sum()), "n300": int(g300.sum())}
    sc = {}
    for k in FEATS:
        s_pre, n2_pre = score(k, d[f"pre_{k}"]); s_post, n2_post = score(k, d[f"post_{k}"]); s_300, _ = score(k, d[f"post300_{k}"])
        sc[k] = (s_pre, s_post, s_300)
        r[f"D_{k}"] = float(s_post[gpair].mean() - s_pre[gpair].mean())
        r[f"D300_{k}"] = float(s_300[g300].mean() - s_pre[g300].mean())
        r[f"pre_{k}"] = float(s_pre[gpair].mean()); r[f"post_{k}"] = float(s_post[gpair].mean())
        r[f"Dz_{k}"] = float(r[f"D_{k}"] / (s_pre[gpair].std() + 1e-9))
        r[f"DN2_{k}"] = float(n2_post[gpair].mean() - n2_pre[gpair].mean())
    # muscle gate 80th pct
    P80 = load_person("ds002094", f, 80); g80 = P80["g"] & d["pre_ok"] & d["post_ok"]
    r["D_UBM_mus80"] = float(sc["UBM"][1][g80].mean() - sc["UBM"][0][g80].mean())
    # IPI terciles (previous IPI, within person)
    prev = P["meta"][:, 2]; dd = sc["UBM"][1] - sc["UBM"][0]
    q = np.nanpercentile(prev[gpair], [33.33, 66.67])
    for ti, (lo, hi) in enumerate([(-np.inf, q[0]), (q[0], q[1]), (q[1], np.inf)]):
        m = gpair & (prev > lo) & (prev <= hi)
        r[f"D_UBM_ipiT{ti+1}"] = float(dd[m].mean()) if m.any() else np.nan
    for i in np.where(gpair)[0]:
        pulse_rows.append({"sub": P["sub"], "run": int(P["meta"][i, 0]), "t": P["meta"][i, 1], "prev_ipi": prev[i],
                           "next_ipi": P["meta"][i, 3], "muscle": P["meta"][i, 4],
                           **{f"S_{w}_{k}": float(sc[k][j][i]) for k in FEATS for j, w in enumerate(["pre", "post", "post300"])},
                           "delta_pre": float(d["pre_delta"][i]), "delta_post": float(d["post_delta"][i])})
    # time course
    if "tc_UBM" in d.files:
        sel = np.where(d["tc_sel"])[0]
        okp = g[sel]
        for k in FEATS:
            X = d[f"tc_{k}"]; n, T = X.shape[:2]
            s, n2 = score(k, X.reshape(n * T, -1)); s = s.reshape(n, T); n2 = n2.reshape(n, T)
            okw = d["tc_ok"].reshape(n, T)
            for j, off in enumerate(d["tc_offsets"]):
                m = okp & okw[:, j]
                tc_rows.append({"sub": P["sub"], "feat": k, "offset": float(off), "S": float(s[m, j].mean()) if m.any() else np.nan,
                                "PN2": float(n2[m, j].mean()) if m.any() else np.nan, "n": int(m.sum())})
    # amplitude-matched (twin 1)
    if "rest_UBM" in d.files:
        rok = d["rest_ok"]; rdel = d["rest_delta"][rok]; rs, _ = score("UBM", d["rest_UBM"][rok])
        rsH, _ = score("HAND", d["rest_HAND"][rok])
        pidx = np.where(g & d["post_ok"])[0]; pdel = d["post_delta"][pidx]
        used = np.zeros(len(rdel), bool); pairs = []
        for i in np.argsort(pdel):
            diff = np.abs(rdel - pdel[i]); diff[used] = np.inf
            j = int(np.argmin(diff)) if len(diff) else -1
            if j >= 0 and diff[j] <= 0.05:
                used[j] = True; pairs.append((pidx[i], j))
        r["amp_n_pairs"] = len(pairs)
        r["rest_S_UBM_all"] = float(rs.mean()); r["rest_delta_mean"] = float(rdel.mean()); r["post_delta_mean"] = float(pdel.mean())
        if pairs:
            pi, rj = map(np.array, zip(*pairs))
            r["M_UBM"] = float(sc["UBM"][1][pi].mean() - rs[rj].mean())
            r["M_HAND"] = float(sc["HAND"][1][pi].mean() - rsH[rj].mean())
    rows.append(r)

df = pd.DataFrame(rows); df.to_csv(f"{OUT}/ds002094_per_person.csv", index=False)
pd.DataFrame(pulse_rows).to_csv(f"{OUT}/ds002094_per_pulse.csv", index=False)
pd.DataFrame(tc_rows).to_csv(f"{OUT}/ds002094_timecourse_per_person.csv", index=False)
inc = df[df.excluded == False] if len(df) else df
A = {}
if len(inc):
    A["n_people"] = int(len(inc)); A["n_excluded"] = int((df.excluded == True).sum())
    for k in FEATS:
        A[f"median_D_{k}"] = float(inc[f"D_{k}"].median()); A[f"mean_D_{k}"] = float(inc[f"D_{k}"].mean())
        A[f"p_wilcoxon_D_{k}"] = wil(inc[f"D_{k}"]); A[f"n_pos_D_{k}"] = int((inc[f"D_{k}"] > 0).sum())
        A[f"median_D300_{k}"] = float(inc[f"D300_{k}"].median()); A[f"p_wilcoxon_D300_{k}"] = wil(inc[f"D300_{k}"])
        A[f"median_DN2_{k}"] = float(inc[f"DN2_{k}"].median()); A[f"median_Dz_{k}"] = float(inc[f"Dz_{k}"].median())
    A["boot_ci_UBM_minus_HAND"] = boot_ci(inc.D_UBM - inc.D_HAND, rng=np.random.default_rng(1))
    A["boot_ci_UBM_minus_PERM"] = boot_ci(inc.D_UBM - inc.D_PERM, rng=np.random.default_rng(11))
    # sign-flip null at pulse level within person
    pr = pd.DataFrame(pulse_rows)
    rng = np.random.default_rng(2)
    for k in FEATS:
        obs = inc[f"D_{k}"].mean()
        null = np.zeros(10000)
        groups = [(g_[f"S_post_{k}"] - g_[f"S_pre_{k}"]).values for _, g_ in pr.groupby("sub")]
        for b in range(0, 10000, 500):
            acc = np.zeros(500)
            for dv in groups:
                s = rng.choice([-1.0, 1.0], (500, len(dv)))
                acc += (s * dv).mean(1)
            null[b:b + 500] = acc / len(groups)
        A[f"signflip_p_{k}"] = float((np.sum(null >= obs) + 1) / 10001)
    A["spearman_dUBM_vs_prev_ipi"] = list(map(float, spearmanr(pr.prev_ipi, pr.S_post_UBM - pr.S_pre_UBM))) if len(pr) else None
    for t in [1, 2, 3]:
        A[f"median_D_UBM_ipiT{t}"] = float(inc[f"D_UBM_ipiT{t}"].median())
    A["median_D_UBM_mus80"] = float(inc.D_UBM_mus80.median()); A["p_wilcoxon_D_UBM_mus80"] = wil(inc.D_UBM_mus80)
    am = inc.dropna(subset=["M_UBM"]) if "M_UBM" in inc else inc.iloc[0:0]
    am = am[am.amp_n_pairs >= 10] if len(am) else am
    A["amp_n_people"] = int(len(am))
    if len(am):
        A["amp_median_M_UBM"] = float(am.M_UBM.median()); A["amp_p_wilcoxon_M_UBM"] = wil(am.M_UBM)
        A["amp_median_M_HAND"] = float(am.M_HAND.median()); A["amp_p_wilcoxon_M_HAND"] = wil(am.M_HAND)
        A["amp_median_pairs"] = float(am.amp_n_pairs.median())
summary["ds002094"] = A

# ---------------- ds008037 ----------------
rows2 = []
for f in sorted(f for f in glob.glob(f"{R}/data/feat/ds008037/*.npz") if ".tmp" not in f):
    P = load_person("ds008037", f); d = P["d"]; g = P["g"]; conds = P["conds"]
    r = {"sub": P["sub"]}
    if "rest_UBM" not in d.files: continue
    rok = d["rest_ok"]
    ok = True
    for c in ["control", "premotor"]:
        m = g & (conds == c) & d["post_ok"]
        r[f"n_{c}"] = int(m.sum())
        if m.sum() < 20: ok = False
    r["excluded"] = not ok
    if ok:
        for k in FEATS:
            rs, _ = score(k, d[f"rest_{k}"][rok]); sp, _ = score(k, d[f"post_{k}"]); spre, _ = score(k, d[f"pre_{k}"])
            r[f"rest_{k}"] = float(rs.mean())
            for c in ["control", "premotor"]:
                m = g & (conds == c) & d["post_ok"]
                mp = m & d["pre_ok"]
                r[f"post_{c}_{k}"] = float(sp[m].mean())
                r[f"D2_{c}_{k}"] = float(sp[m].mean() - rs.mean())
                r[f"Dpre_{c}_{k}"] = float(sp[mp].mean() - spre[mp].mean())
            r[f"A_{k}"] = r[f"post_premotor_{k}"] - r[f"post_control_{k}"]
        # amp matched premotor
        rdel = d["rest_delta"][rok]; rsU, _ = score("UBM", d["rest_UBM"][rok]); spU, _ = score("UBM", d["post_UBM"])
        pidx = np.where(g & (conds == "premotor") & d["post_ok"])[0]; pdel = d["post_delta"][pidx]
        used = np.zeros(len(rdel), bool); pairs = []
        for i in np.argsort(pdel):
            diff = np.abs(rdel - pdel[i]); diff[used] = np.inf; j = int(np.argmin(diff))
            if diff[j] <= 0.05: used[j] = True; pairs.append((pidx[i], j))
        r["amp_n_pairs"] = len(pairs)
        if pairs:
            pi, rj = map(np.array, zip(*pairs)); r["M_UBM"] = float(spU[pi].mean() - rsU[rj].mean())
        # P3 permutation null (label shuffle within person), stored per person for later
        m = g & d["post_ok"] & np.isin(conds, ["control", "premotor"])
        r["_sp"] = spU[m]; r["_lab"] = (conds[m] == "premotor")
    rows2.append(r)
B = {}
if rows2:
    df2 = pd.DataFrame(rows2)
    df2.drop(columns=[c for c in df2.columns if c.startswith("_")]).to_csv(f"{OUT}/ds008037_per_person.csv", index=False)
    inc2 = df2[df2.excluded == False]
    B["n_people"] = int(len(inc2)); B["n_excluded"] = int((df2.excluded == True).sum())
    if len(inc2):
        for k in FEATS:
            for c in ["control", "premotor"]:
                B[f"median_D2_{c}_{k}"] = float(inc2[f"D2_{c}_{k}"].median()); B[f"p_wilcoxon_D2_{c}_{k}"] = wil(inc2[f"D2_{c}_{k}"])
                B[f"median_Dpre_{c}_{k}"] = float(inc2[f"Dpre_{c}_{k}"].median()); B[f"p_wilcoxon_Dpre_{c}_{k}"] = wil(inc2[f"Dpre_{c}_{k}"])
            B[f"median_A_{k}"] = float(inc2[f"A_{k}"].median()); B[f"p_wilcoxon_A_{k}"] = wil(inc2[f"A_{k}"])
        B["boot_ci_D2prem_UBM_minus_HAND"] = boot_ci(inc2.D2_premotor_UBM - inc2.D2_premotor_HAND, rng=np.random.default_rng(1))
        B["boot_ci_D2prem_UBM_minus_PERM"] = boot_ci(inc2.D2_premotor_UBM - inc2.D2_premotor_PERM, rng=np.random.default_rng(11))
        rng = np.random.default_rng(3); obs = inc2.A_UBM.mean(); null = np.zeros(10000)
        for _, rr in inc2.iterrows():
            sp, lab = rr["_sp"], rr["_lab"]
            for b in range(0, 10000, 1000):
                perm = np.array([rng.permutation(lab) for _ in range(1000)])
                null[b:b + 1000] += (perm * sp).sum(1) / lab.sum() - (~perm * sp).sum(1) / (~lab).sum()
        null /= len(inc2)
        B["P3_perm_p"] = float((np.sum(null >= obs) + 1) / 10001)
        am = inc2.dropna(subset=["M_UBM"]); am = am[am.amp_n_pairs >= 10]
        B["amp_n_people"] = int(len(am))
        if len(am): B["amp_median_M_UBM"] = float(am.M_UBM.median()); B["amp_p_wilcoxon_M_UBM"] = wil(am.M_UBM)
summary["ds008037"] = B

# ---------------- verdict ----------------
V = {}
if summary["K5_stop"]:
    V["verdict"] = "STOP (NULL-untestable): K5 gate failed"
elif A:
    p1a = A["p_wilcoxon_D_UBM"] < 0.01 and A["median_D_UBM"] > 0
    p1b = A["boot_ci_UBM_minus_HAND"][0] > 0 and A["boot_ci_UBM_minus_PERM"][0] > 0
    k1 = A["median_D_HAND"] >= A["median_D_UBM"]
    k3 = not (A["p_wilcoxon_D300_UBM"] < 0.01 and A["median_D300_UBM"] > 0)
    k4 = not (A.get("amp_p_wilcoxon_M_UBM", 1) < 0.01 and A.get("amp_median_M_UBM", -1) > 0)
    ran2 = B.get("n_people", 0) >= 10
    p2 = ran2 and B["p_wilcoxon_D2_premotor_UBM"] < 0.01 and B["median_D2_premotor_UBM"] > 0 and B["boot_ci_D2prem_UBM_minus_HAND"][0] > 0 and B["boot_ci_D2prem_UBM_minus_PERM"][0] > 0
    p3 = ran2 and B["p_wilcoxon_A_UBM"] < 0.01 and B["median_A_UBM"] > 0
    k2 = ran2 and B["median_D2_control_UBM"] >= B["median_D2_premotor_UBM"]
    k6 = ran2 and B["median_D2_premotor_UBM"] < 0 and A["median_D_UBM"] > 0
    V.update(P1a=p1a, P1b=p1b, K1=k1, K3=k3, K4=k4, ds008037_ran=ran2, P2=p2, P3=p3, K2=k2, K6=k6)
    if not p1a: V["verdict"] = "NULL"
    elif k2 or k4: V["verdict"] = "KILLED"
    elif k1 or k3 or k6 or (not p1b) or (not p2) or (not p3): V["verdict"] = "WEAK"
    else: V["verdict"] = "STRONG"
summary["verdict"] = {k: (bool(v) if isinstance(v, (bool, np.bool_)) else v) for k, v in V.items()}
json.dump(summary, open(f"{OUT}/summary.json", "w"), indent=1, default=float)
print(json.dumps(summary, indent=1, default=float))
