"""Pre-registered analysis for W2 #77. usage: analysis.py  (env NNULL=200, SYNTH=0, NBOOT=2000)
SYNTH=1 replaces every feature with Gaussian noise (labels kept): every AUC should be ~0.5 (leak check)."""
import glob, json, os, sys
import numpy as np
from scipy import stats
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import w2lib as L  # noqa: E402
from common_r1 import cluster_bootstrap_diff, holm  # noqa: E402

NNULL = int(os.environ.get("NNULL", 200)); SYNTH = int(os.environ.get("SYNTH", 0)); NBOOT = int(os.environ.get("NBOOT", 2000))
NREMAP = int(os.environ.get("NREMAP", 20))
OUT = os.environ.get("OUT", "DATA_DIR/w2_77/results")
os.makedirs(OUT, exist_ok=True)
EMB = f"{L.WORK}/emb"
CGRID = [1e-3, 1e-2, 1e-1, 1, 10, 100]
rng0 = np.random.default_rng(0)
log = []


def say(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); log.append(s)


def zsess(X, sess):
    X = X.astype(np.float64).copy()
    for s in np.unique(sess):
        m = sess == s
        mu, sd = X[m].mean(0), X[m].std(0) + 1e-9
        X[m] = (X[m] - mu) / sd
    return X


def hand_pool(h):  # (W, 8, 14) -> (W, 28)
    return np.concatenate([h.mean(1), h.max(1)], 1)


def load(units, model_map=None):
    """Return dict of arrays for the given unit files."""
    D = {k: [] for k in ["kind", "unit", "subject", "centre", "movetype", "emg", "interp", "hand", "beta", "hg"]}
    feats = {}
    for u in units:
        z = np.load(u, allow_pickle=False)
        name = os.path.basename(u)[:-4]
        W = len(z["kind"])
        mac = name.startswith("mac_")
        if mac:
            chans = list(z["chans"])
            idx = [chans.index(c) for c, _ in L.M0]
        else:
            idx = list(range(8))
        h = z["hand"][:, idx]
        D["kind"] += list(z["kind"]); D["unit"] += [name] * W; D["subject"] += [str(z["subject"])] * W
        D["centre"] += [("MAC" if mac else str(z["centre"]))] * W
        D["movetype"] += [str(z["movetype"]) if mac else "human"] * W
        D["emg"].append(z["emg"][:, idx].mean(1)); D["interp"].append(z["interp"] if mac else np.zeros(W))
        D["hand"].append(hand_pool(h)); D["beta"].append(h[..., 7].mean(1, keepdims=True)); D["hg"].append(h[..., 5].mean(1, keepdims=True))
        for m in (model_map or ["ubm__M0", "perm0__M0", "perm1__M0", "perm2__M0"]):
            feats.setdefault(m, []).append(np.load(f"{EMB}/{name}__{m}.npy"))
    for k in ["emg", "interp", "hand", "beta", "hg"]:
        D[k] = np.concatenate(D[k])
    for k in ["kind", "unit", "subject", "centre", "movetype"]:
        D[k] = np.array(D[k])
    for m, v in feats.items():
        D[m] = np.concatenate(v)
    return D


def featsets(D):
    F = {"UBM": D["ubm__M0"], "PERM0": D["perm0__M0"], "PERM1": D["perm1__M0"], "PERM2": D["perm2__M0"],
         "HAND": D["hand"], "BETA": D["beta"], "HG": D["hg"]}
    F["UBM+HAND"] = np.concatenate([F["UBM"], F["HAND"]], 1)
    if SYNTH:
        F = {k: rng0.standard_normal(v.shape) for k, v in F.items()}
    return {k: zsess(v, D["unit"]) for k, v in F.items()}


def model(C):
    return make_pipeline(StandardScaler(), LogisticRegression(C=C, class_weight="balanced", max_iter=3000))


def choose_C(X, y, g):
    best, bestc, tab = -1, None, {}
    for C in CGRID:
        s = np.zeros(len(y))
        for gg in np.unique(g):
            m = g == gg
            s[m] = model(C).fit(X[~m], y[~m]).decision_function(X[m])
        a = roc_auc_score(y, s); tab[C] = a
        if a > best:
            best, bestc = a, C
    return bestc, best, tab


def loso(X, y, g, C):
    s = np.zeros(len(y)); per = {}
    for gg in np.unique(g):
        m = g == gg
        s[m] = model(C).fit(X[~m], y[~m]).decision_function(X[m])
        if len(np.unique(y[m])) == 2:
            per[gg] = roc_auc_score(y[m], s[m])
    return roc_auc_score(y, s), per


def per_unit_auc(y, s, u):
    out = {}
    for uu in np.unique(u):
        m = u == uu
        if len(np.unique(y[m])) == 2:
            out[uu] = float(roc_auc_score(y[m], s[m]))
    return out


def main():
    hum_units = sorted(glob.glob(f"{L.WORK}/ohsu_*.npz") + glob.glob(f"{L.WORK}/wsu_*.npz"))
    mac_units = sorted(glob.glob(f"{L.WORK}/mac_*.npz"))
    H = load(hum_units); M = load(mac_units)
    FH, FM = featsets(H), featsets(M)
    yH = (H["kind"] == "move").astype(int); gH = H["subject"].astype(object) + "_" + H["centre"]
    say("human windows", len(yH), "move", yH.sum(), "subjects", len(np.unique(gH)))
    # macaque window selection: interpolation exclusion (prereg B6)
    okM = M["interp"] <= 0.01
    say("macaque windows", len(okM), "excluded for interp>1%", int((~okM).sum()), "units", len(mac_units))
    prim = okM & np.isin(M["kind"], ["move", "rest"])
    yP = (M["kind"][prim] == "move").astype(int); uP = M["unit"][prim]
    say("primary macaque windows", prim.sum(), "move", yP.sum(), "rest", (1 - yP).sum())
    R = {"counts": {"human": int(len(yH)), "human_move": int(yH.sum()), "mac_primary": int(prim.sum()),
                    "mac_move": int(yP.sum()), "mac_interp_excluded": int((~okM).sum())}}
    # ---- fit every feature set on humans; S1 gate; zero-shot macaque scores
    fits, scores, R["human"], R["macaque"] = {}, {}, {}, {}
    for name, X in FH.items():
        C, cvauc, tab = choose_C(X, yH, gH)
        a_loso, per = loso(X, yH, gH, C)
        m = model(C).fit(X, yH)
        fits[name] = (C, m)
        s_all = m.decision_function(FM[name])
        scores[name] = s_all
        a = roc_auc_score(yP, s_all[prim])
        R["human"][name] = {"C": C, "loso_auc": a_loso, "loso_mean_subject_auc": float(np.mean(list(per.values()))),
                            "per_subject": per, "C_table": tab}
        R["macaque"][name] = {"primary_auc": a}
        say(f"{name:9s} C={C:<6} human LOSO {a_loso:.3f} (mean subj {np.mean(list(per.values())):.3f}) | macaque primary AUC {a:.3f}")
    best_perm = max(["PERM0", "PERM1", "PERM2"], key=lambda k: R["macaque"][k]["primary_auc"])
    R["best_perm"] = best_perm
    s_ubm = scores["UBM"]
    R["S1_pass"] = bool(R["human"]["UBM"]["loso_auc"] >= 0.70)
    # ---- T1 shuffled-label null (labels shuffled within subject, probe refit with chosen C)
    C_ubm = fits["UBM"][0]; null = []
    rng = np.random.default_rng(1)
    for i in range(NNULL):
        ys = yH.copy()
        for g in np.unique(gH):
            m = gH == g; ys[m] = rng.permutation(ys[m])
        s = model(C_ubm).fit(FH["UBM"], ys).decision_function(FM["UBM"])
        null.append(roc_auc_score(yP, s[prim]))
    null = np.array(null); obs = R["macaque"]["UBM"]["primary_auc"]
    p1 = (1 + (null >= obs).sum()) / (NNULL + 1)
    R["T1"] = {"auc": obs, "null_mean": float(null.mean()), "null_p95": float(np.percentile(null, 95)), "p": float(p1), "nnull": NNULL}
    # ---- T2-T4 day-cluster bootstrap
    def diff(a, b):
        d, lo, hi, p = cluster_bootstrap_diff(yP, scores[a][prim], scores[b][prim], uP, n=NBOOT, seed=0)
        return {"diff": d, "ci95": [lo, hi], "p": p}
    R["T2"] = {"vs": best_perm, **diff("UBM", best_perm)}
    R["T3"] = diff("UBM", "HAND")
    R["T4"] = diff("UBM+HAND", "HAND")
    ps = [R["T1"]["p"], R["T2"]["p"], R["T3"]["p"], R["T4"]["p"]]
    adj = holm(ps)
    for k, a in zip(["T1", "T2", "T3", "T4"], adj):
        R[k]["p_holm"] = float(a); R[k]["pass"] = bool(a < 0.05 and (R[k].get("diff", 1) > 0))
    say("T1", R["T1"]); say("T2", R["T2"]); say("T3", R["T3"]); say("T4", R["T4"])
    # ---- second-dataset test: each centre alone
    R["second_dataset"] = {}
    for cen in ["OHSU", "WSU"]:
        m = H["centre"] == cen; R["second_dataset"][cen] = {}
        for name in ["UBM", best_perm, "HAND", "UBM+HAND", "BETA", "HG"]:
            C, _, _ = choose_C(FH[name][m], yH[m], gH[m])
            s = model(C).fit(FH[name][m], yH[m]).decision_function(FM[name])
            R["second_dataset"][cen][name] = {"C": C, "macaque_auc": roc_auc_score(yP, s[prim])}
        say("trained on", cen, {k: round(v["macaque_auc"], 3) for k, v in R["second_dataset"][cen].items()})
    sd = R["second_dataset"]
    R["replicated"] = bool(all(sd[c]["UBM"]["macaque_auc"] >= 0.60 and sd[c]["UBM"]["macaque_auc"] >= sd[c]["HAND"]["macaque_auc"] for c in sd))
    # ---- kill tests
    K = {}
    allm = list(FH.keys())
    # K1 within-run
    k1 = okM & np.isin(M["kind"], ["move", "iti"]); y1 = (M["kind"][k1] == "move").astype(int)
    K["K1_within_run"] = {n: roc_auc_score(y1, scores[n][k1]) for n in allm}
    K["K1_within_run"]["n_move"], K["K1_within_run"]["n_iti"] = int(y1.sum()), int((1 - y1).sum())
    # K2a EMG gate
    keep = np.zeros(len(okM), bool)
    for u in np.unique(M["unit"]):
        mu = (M["unit"] == u) & prim
        if (mu & (M["kind"] == "rest")).sum() == 0 or (mu & (M["kind"] == "move")).sum() == 0:
            continue  # unit lost a class to the interpolation exclusion
        thr = np.percentile(M["emg"][mu & (M["kind"] == "rest")], 90)
        keep |= mu & (M["emg"] <= thr)
    y2 = (M["kind"][keep] == "move").astype(int)
    K["K2a_emg_gate"] = {n: roc_auc_score(y2, scores[n][keep]) for n in allm}
    K["K2a_emg_gate"]["n_move"], K["K2a_emg_gate"]["n_rest"] = int(y2.sum()), int((1 - y2).sum())
    # K2b EMG-matched pairs
    sel = []
    for u in np.unique(M["unit"]):
        mu = (M["unit"] == u) & prim
        cal = 0.1 * M["emg"][mu].std()
        mv = np.where(mu & (M["kind"] == "move"))[0]; rs = list(np.where(mu & (M["kind"] == "rest"))[0])
        for i in mv:
            if not rs:
                break
            d = np.abs(M["emg"][rs] - M["emg"][i]); j = int(np.argmin(d))
            if d[j] <= cal:
                sel += [i, rs.pop(j)]
    sel = np.array(sel, int); y3 = (M["kind"][sel] == "move").astype(int)
    K["K2b_emg_matched"] = {n: roc_auc_score(y3, scores[n][sel]) for n in allm} if len(sel) > 20 else {}
    K["K2b_emg_matched"]["n_pairs"] = int(len(sel) // 2)
    K["emg_alone_primary_auc"] = roc_auc_score(yP, M["emg"][prim])
    # K3 drift
    pu = {n: per_unit_auc(yP, scores[n][prim], uP) for n in ["UBM", best_perm, "HAND"]}
    days = {u: int(u.split("ses-day")[1].split("_")[0]) for u in pu["UBM"]}
    K["K3_per_unit_auc"] = pu
    K["K3_frac_units_gt_0.5"] = {n: float(np.mean([v > 0.5 for v in pu[n].values()])) for n in pu}
    K["K3_spearman_day_vs_auc_UBM"] = stats.spearmanr([days[u] for u in pu["UBM"]], list(pu["UBM"].values()))[0]
    order = []
    for u in mac_units:
        info = json.loads(str(np.load(u)["info"]))
        if info.get("acq_rest") and info.get("acq_task"):
            order.append(info["acq_rest"] < info["acq_task"])
    K["K3_rest_recorded_before_task_frac"] = float(np.mean(order)) if order else None
    K["K3_ext01_flat_all_units"] = all(json.loads(str(np.load(u)["info"])).get("rest_ext01_nuniq") in (1, None) for u in mac_units)
    # K4 simple features already in R["macaque"]["BETA"/"HG"]
    # K5 random remaps (UBM recomputed from remapped embeddings; HAND from the same remapped channels)
    rem = []
    for r in range(NREMAP):
        Xr, Hr = [], []
        for u in mac_units:
            name = os.path.basename(u)[:-4]; z = np.load(u)
            Xr.append(np.load(f"{EMB}/{name}__ubm__r{r}.npy"))
            rr = np.random.default_rng(r); idx = rr.choice(30, 8, replace=False)
            Hr.append(hand_pool(z["hand"][:, idx]))
        Xr, Hr = np.concatenate(Xr), np.concatenate(Hr)
        if SYNTH:
            Xr, Hr = rng0.standard_normal(Xr.shape), rng0.standard_normal(Hr.shape)
        Xr, Hr = zsess(Xr, M["unit"]), zsess(Hr, M["unit"])
        a_u = roc_auc_score(yP, fits["UBM"][1].decision_function(Xr)[prim])
        a_h = roc_auc_score(yP, fits["HAND"][1].decision_function(Hr)[prim])
        rem.append((a_u, a_h))
    rem = np.array(rem)
    K["K5_remaps"] = {"ubm": rem[:, 0].tolist(), "hand": rem[:, 1].tolist(), "ubm_median": float(np.median(rem[:, 0])),
                      "ubm_p95": float(np.percentile(rem[:, 0], 95)), "frac_ubm_gt_hand": float(np.mean(rem[:, 0] > rem[:, 1])),
                      "M0_ubm": R["macaque"]["UBM"]["primary_auc"]}
    # K7 exploratory reach vs press
    mv = okM & (M["kind"] == "move")
    K["K7_mean_score_by_movetype"] = {n: {t: float(scores[n][mv & (M["movetype"] == t)].mean()) for t in ["reaching", "pressing"]} for n in ["UBM", best_perm, "HAND"]}
    yr = (M["movetype"][mv] == "reaching").astype(int); ur = M["unit"][mv]
    K["K7_lodo_reach_vs_press"] = {}
    for n in ["UBM", best_perm, "HAND"]:
        X = FM[n][mv]; s = np.zeros(len(yr))
        for u in np.unique(ur):
            m = ur == u
            s[m] = model(1.0).fit(X[~m], yr[~m]).decision_function(X[m])
        K["K7_lodo_reach_vs_press"][n] = roc_auc_score(yr, s)
    R["kills"] = K
    for k, v in K.items():
        if k not in ("K3_per_unit_auc",):
            say(k, v if not isinstance(v, dict) else {a: (round(b, 3) if isinstance(b, float) else b) for a, b in v.items() if a not in ("ubm", "hand")})
    # ---- verdict per pre-registered rules
    k1ok = K["K1_within_run"]["UBM"] >= 0.60
    k2ok = all(K[k].get("UBM", 0) >= 0.60 and obs - K[k].get("UBM", 0) <= 0.10 for k in ["K2a_emg_gate", "K2b_emg_matched"])
    k5ok = not (K["K5_remaps"]["ubm_median"] < 0.60 and obs >= 0.60)
    simple_ok = obs > max(R["macaque"]["BETA"]["primary_auc"], R["macaque"]["HG"]["primary_auc"])
    t = {k: R[k]["pass"] for k in ["T1", "T2", "T3", "T4"]}
    if not R["S1_pass"] or not t["T1"] or not t["T2"]:
        v = "NULL"
    elif not (k1ok and k2ok and k5ok):
        v = "KILLED"
    elif all(t.values()) and R["replicated"] and simple_ok:
        v = "STRONG"
    else:
        v = "WEAK"
    R["verdict_rule"] = {"verdict": v, "S1": R["S1_pass"], **t, "replicated": R["replicated"], "K1_ok": k1ok, "K2_ok": k2ok,
                         "K5_ok": k5ok, "beats_BETA_and_HG": simple_ok}
    say("VERDICT (rule):", R["verdict_rule"])
    tag = "_synth" if SYNTH else ""
    L.atomic_json(f"{OUT}/results{tag}.json", R)
    open(f"{OUT}/analysis_log{tag}.txt", "w").write("\n".join(log))
    np.savez(f"{OUT}/scores{tag}.npz", **{k: v for k, v in scores.items()}, unit=M["unit"], kind=M["kind"],
             movetype=M["movetype"], interp=M["interp"], emg=M["emg"], t1_null=null)


if __name__ == "__main__":
    main()
