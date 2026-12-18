"""Pre-registered analysis (docs/preregistration.md sections 5-8).

Usage: analysis.py <features_dir> <results_dir> [NNULL=200] [NBOOT=2000]
Writes results/primary.json, results/kills.json, results/null.json, results/predictions.npz.
"""
import json, os, sys, time
import numpy as np
from scipy import stats
from sklearn.metrics import roc_auc_score

ALPHAS = 10.0 ** np.arange(-3, 5)
FD, RD = sys.argv[1], sys.argv[2]
NNULL = int(sys.argv[3]) if len(sys.argv) > 3 else 200
NBOOT = int(sys.argv[4]) if len(sys.argv) > 4 else 2000
os.makedirs(RD, exist_ok=True)


def load(lab, variant):
    p = os.path.join(FD, f"{lab}_{variant}.npz")
    return dict(np.load(p, allow_pickle=False)) if os.path.exists(p) else None


def rep(d, name):
    if name == "LINRAW": return d["RAW"]
    if name == "DUR": return d["HAND"][:, -1:]
    if name == "LEVEL2": return d["HAND"][:, 9:11]
    if name == "CYC": return d["cycle"][:, None]
    return d[name]


# ------------------------------------------------------------- ridge with SVD caching
class SVDRidge:
    """Standardise on train, SVD once; refit for any y / alpha cheaply (used by the null)."""
    def __init__(self, X):
        self.mu = X.mean(0); self.sd = X.std(0) + 1e-12
        Z = (X - self.mu) / self.sd
        self.U, self.s, self.Vt = np.linalg.svd(Z, full_matrices=False)
        self._zte = {}

    def z(self, Xte):
        k = id(Xte)
        if k not in self._zte:
            self._zte[k] = (Xte, ((Xte - self.mu) / self.sd) @ self.Vt.T)   # keep ref so id stays valid
        return self._zte[k][1]

    def predict_many(self, Xte, y, alphas):
        """Predictions for every alpha at once: (len(alphas), n_test)."""
        ym = y.mean(); uty = self.U.T @ (y - ym); ZV = self.z(Xte)
        F = self.s / (self.s[None, :] ** 2 + np.asarray(alphas)[:, None])   # (A, k)
        return (F * uty[None, :]) @ ZV.T + ym

    def predict(self, Xte, y, a):
        return self.predict_many(Xte, y, [a])[0]


def inner_folds(groups, k=5):
    ug = np.unique(groups)
    rng = np.random.default_rng(0)
    perm = rng.permutation(ug)
    return [np.isin(groups, perm[i::k]) for i in range(min(k, len(ug)))]


class GroupRidgeCV:
    """RidgeCV over ALPHAS, alpha chosen by GroupKFold over training groups (cells)."""
    def __init__(self, X, groups):
        self.X = X; self.full = SVDRidge(X)
        self.inner = [(m, SVDRidge(X[~m]), X[m]) for m in inner_folds(groups)]

    def fit_predict(self, y, Xte):
        err = np.zeros(len(ALPHAS))
        for m, r, Xm in self.inner:
            err += ((r.predict_many(Xm, y[~m], ALPHAS) - y[m][None, :]) ** 2).sum(1)
        a = ALPHAS[int(np.argmin(err))]
        return self.full.predict(Xte, y, a), float(a)


def outer_folds(cells, k=5):
    ug = np.unique(cells)
    perm = np.random.default_rng(0).permutation(ug)
    return [np.isin(cells, perm[i::k]) for i in range(k)]


# ------------------------------------------------------------- metrics
def rho(y, p):
    return float(stats.spearmanr(y, p).correlation) if np.std(p) > 0 else 0.0


def metrics(y, p, cells=None):
    out = {"rho": rho(y, p), "mae": float(np.abs(y - p).mean()),
           "r2": float(1 - ((y - p) ** 2).sum() / ((y - y.mean()) ** 2).sum()), "n": int(len(y))}
    lab = (y < 0.90).astype(int)
    out["auc_soh_lt_0.90"] = float(roc_auc_score(lab, -p)) if 0 < lab.sum() < len(lab) else None
    if cells is not None:
        out["rho_per_cell"] = {str(c): rho(y[cells == c], p[cells == c]) for c in np.unique(cells)}
    return out


def boot_diff(y, pa, pb, clusters, n=NBOOT, seed=0):
    rng = np.random.default_rng(seed)
    uc = np.unique(clusters); idx = {c: np.where(clusters == c)[0] for c in uc}
    obs = rho(y, pa) - rho(y, pb)
    d = np.empty(n)
    for i in range(n):
        ii = np.concatenate([idx[c] for c in rng.choice(uc, len(uc), replace=True)])
        d[i] = rho(y[ii], pa[ii]) - rho(y[ii], pb[ii])
    return {"diff": float(obs), "ci95": [float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))],
            "p_one_sided": float((d <= 0).mean())}


def boot_ci(y, p, clusters, n=NBOOT, seed=1):
    rng = np.random.default_rng(seed)
    uc = np.unique(clusters); idx = {c: np.where(clusters == c)[0] for c in uc}
    r = [rho(y[ii], p[ii]) for ii in (np.concatenate([idx[c] for c in rng.choice(uc, len(uc))]) for _ in range(n))]
    return [float(np.percentile(r, 2.5)), float(np.percentile(r, 97.5))]


def holm(p):
    p = np.asarray(p, float); o = np.argsort(p); adj = np.empty_like(p); run = 0
    for k, i in enumerate(o):
        run = max(run, (len(p) - k) * p[i]); adj[i] = min(1.0, run)
    return adj


def partial_rho(y, p, covs):
    """Spearman partial correlation: rank everything, regress out covariates, correlate residuals."""
    R = lambda v: stats.rankdata(v)
    Z = np.column_stack([np.ones(len(y))] + [R(c) for c in covs])
    res = lambda v: R(v) - Z @ np.linalg.lstsq(Z, R(v), rcond=None)[0]
    return float(np.corrcoef(res(y), res(p))[0, 1])


def aal_clusters(d):
    return np.array([f"{c}_{int(r) // 6}" for c, r in zip(d["cell"], d["cycle"])])


# ------------------------------------------------------------- core runs
REPS = ["UBM", "PERM0", "PERM1", "PERM2", "HAND", "LINRAW", "DUR", "LEVEL2"]


def run_variant(variant, test_labs, reps=REPS, within=True):
    H = load("hust", variant)
    out = {"within": {}, "cross": {lab: {} for lab in test_labs}, "preds": {}}
    y, cells = H["soh"], H["cell"]
    folds = outer_folds(cells)
    tests = {lab: load(lab, variant) for lab in test_labs}
    for name in reps + (["CYC"] if within else []):
        X = rep(H, name)
        if within:
            p = np.zeros(len(y)); alphas = []
            for m in folds:
                pr, a = GroupRidgeCV(X[~m], cells[~m]).fit_predict(y[~m], X[m]); p[m] = pr; alphas.append(a)
            out["within"][name] = metrics(y, p) | {"alphas": alphas}
            out["preds"][f"hust_{name}"] = p
        if name == "CYC":
            continue
        model = GroupRidgeCV(X, cells)
        for lab, T in tests.items():
            if T is None: continue
            pt, a = model.fit_predict(y, rep(T, name))
            out["cross"][lab][name] = metrics(T["soh"], pt, T["cell"]) | {"alpha": a}
            out["preds"][f"{lab}_{name}"] = pt
    return out, H, tests


def best_perm(block):
    return max(("PERM0", "PERM1", "PERM2"), key=lambda k: block[k]["rho"])


def main():
    t0 = time.time()
    res, H, T = run_variant("main", ["aalborgc2", "aalborgc4"])
    A = T["aalborgc2"]
    y, cells = H["soh"], H["cell"]
    P = res["preds"]
    prim = {"within": res["within"], "cross": res["cross"]}
    bpw = best_perm(res["within"]); bpc = best_perm(res["cross"]["aalborgc2"])
    ac = aal_clusters(A)
    tests = {
        "H1_within_UBM_gt_bestPERM": boot_diff(y, P["hust_UBM"], P[f"hust_{bpw}"], cells) | {"vs": bpw},
        "H2_within_UBM_gt_HAND": boot_diff(y, P["hust_UBM"], P["hust_HAND"], cells),
        "H3_cross_UBM_gt_bestPERM": boot_diff(A["soh"], P["aalborgc2_UBM"], P[f"aalborgc2_{bpc}"], ac) | {"vs": bpc},
        "H4_cross_UBM_gt_HAND": boot_diff(A["soh"], P["aalborgc2_UBM"], P["aalborgc2_HAND"], ac),
    }
    adj = holm([v["p_one_sided"] for v in tests.values()])
    for (k, v), a in zip(tests.items(), adj):
        v["p_holm"] = float(a); v["significant"] = bool(a < 0.05)
    prim["tests"] = tests
    prim["ci95_rho"] = {
        "within": {k: boot_ci(y, P[f"hust_{k}"], cells) for k in ["UBM", bpw, "HAND", "LINRAW"]},
        "cross_aalborgc2": {k: boot_ci(A["soh"], P[f"aalborgc2_{k}"], ac) for k in ["UBM", bpc, "HAND", "LINRAW"]},
    }
    prim["S1_gate_within_UBM_rho_ge_0.60"] = bool(res["within"]["UBM"]["rho"] >= 0.60)
    prim["counts"] = {"hust_windows": int(len(y)), "hust_cells": int(len(np.unique(cells))),
                      "aalborg_windows": int(len(A["soh"])), "aalborg_cells": int(len(np.unique(A["cell"]))),
                      "aalborg_soh_range": [float(A["soh"].min()), float(A["soh"].max())],
                      "hust_soh_range": [float(y.min()), float(y.max())]}
    print("primary done", time.time() - t0, flush=True)

    # ---------------- shuffled-label null (UBM), 200 reps
    rng = np.random.default_rng(123)
    Xh = H["UBM"]
    full = GroupRidgeCV(Xh, cells)
    fold_models = [(m, GroupRidgeCV(Xh[~m], cells[~m]), Xh[m]) for m in outer_folds(cells)]
    null_c, null_w = [], []
    for r in range(NNULL):
        ys = rng.permutation(y)
        pc, _ = full.fit_predict(ys, A["UBM"]); null_c.append(rho(A["soh"], pc))
        pw = np.zeros(len(y))
        for m, gm, Xm in fold_models:
            pw[m], _ = gm.fit_predict(ys[~m], Xm)
        null_w.append(rho(y, pw))
    null_c, null_w = np.array(null_c), np.array(null_w)
    obs_c, obs_w = res["cross"]["aalborgc2"]["UBM"]["rho"], res["within"]["UBM"]["rho"]
    null = {"n": NNULL,
            "cross_aalborgc2": {"obs": obs_c, "null_mean": float(null_c.mean()), "null_sd": float(null_c.std()),
                                "null_q95": float(np.quantile(null_c, 0.95)),
                                "p": float((1 + (null_c >= obs_c).sum()) / (NNULL + 1))},
            "within_hust": {"obs": obs_w, "null_mean": float(null_w.mean()), "null_sd": float(null_w.std()),
                            "null_q95": float(np.quantile(null_w, 0.95)),
                            "p": float((1 + (null_w >= obs_w).sum()) / (NNULL + 1))},
            "null_cross_values": null_c.tolist(), "null_within_values": null_w.tolist()}
    print("null done", time.time() - t0, flush=True)

    # ---------------- kill tests
    kills = {}
    c4 = res["cross"]["aalborgc4"]
    kills["K1_rate_C4"] = {"UBM_rho_c2": obs_c, "UBM_rho_c4": c4.get("UBM", {}).get("rho"),
                           "bestPERM_rho_c4": max(c4[k]["rho"] for k in ("PERM0", "PERM1", "PERM2")) if c4 else None,
                           "HAND_rho_c4": c4.get("HAND", {}).get("rho"),
                           "all_c4": c4}
    kills["K1_rate_C4"]["pass_same_sign"] = bool(c4 and np.sign(c4["UBM"]["rho"]) == np.sign(obs_c))
    r2, H2, T2 = run_variant("k2", ["aalborgc2"], reps=["UBM", "PERM0", "PERM1", "PERM2", "HAND", "LINRAW"], within=True)
    k2c = r2["cross"]["aalborgc2"]; bp2 = best_perm(k2c)
    pr_dur = partial_rho(y, P["hust_UBM"], [H["dur"]])
    pr_dur_cyc = partial_rho(y, P["hust_UBM"], [H["dur"], H["cycle"]])
    kills["K2_band_shift_and_duration"] = {
        "k2_cross_UBM_rho": k2c["UBM"]["rho"], "k2_cross_bestPERM_rho": k2c[bp2]["rho"],
        "k2_within_UBM_rho": r2["within"]["UBM"]["rho"], "k2_all": {"within": r2["within"], "cross": k2c},
        "hust_partial_rho_UBM_given_DUR": pr_dur, "hust_partial_rho_UBM_given_DUR_and_cycle": pr_dur_cyc,
        "pass": bool(k2c["UBM"]["rho"] > 0 and k2c["UBM"]["rho"] > k2c[bp2]["rho"] and pr_dur_cyc > 0)}
    kills["K3_level"] = {"within_UBM_rho": res["within"]["UBM"]["rho"],
                         "within_LEVEL2_rho": res["within"]["LEVEL2"]["rho"],
                         "cross_LEVEL2_rho": res["cross"]["aalborgc2"]["LEVEL2"]["rho"],
                         "pass": bool(res["within"]["UBM"]["rho"] > res["within"]["LEVEL2"]["rho"])}
    within_cell = []
    for c in np.unique(cells):
        m = cells == c
        if m.sum() > 10:
            within_cell.append(partial_rho(y[m], P["hust_UBM"][m], [H["cycle"][m]]))
    kills["K4_cycle_confound"] = {"within_CYC_rho": res["within"]["CYC"]["rho"],
                                  "median_within_cell_partial_rho_UBM_given_cycle": float(np.nanmedian(within_cell)),
                                  "frac_cells_positive": float(np.nanmean(np.where(np.isnan(within_cell), np.nan, np.array(within_cell) > 0))),
                                  "n_cells_undefined": int(np.isnan(within_cell).sum()),
                                  "pooled_partial_rho_UBM_given_cycle": partial_rho(y, P["hust_UBM"], [H["cycle"]])}
    r5, _, _ = run_variant("k5", ["aalborgc2"], reps=["UBM", "PERM0", "PERM1", "PERM2", "HAND"], within=False)
    k5 = r5["cross"]["aalborgc2"]
    kills["K5_grid32"] = {"cross_UBM_rho_32": k5["UBM"]["rho"], "cross_UBM_rho_64": obs_c,
                          "cross_bestPERM_rho_32": k5[best_perm(k5)]["rho"], "all": k5,
                          "pass_same_sign": bool(np.sign(k5["UBM"]["rho"]) == np.sign(obs_c))}
    # dropped-window / selection diagnostics
    print("kills done", time.time() - t0, flush=True)

    # ---------------- verdict per pre-registered rule
    t = prim["tests"]; xc = res["cross"]["aalborgc2"]
    per_cell_pos = all(v > 0 for v in xc["UBM"]["rho_per_cell"].values())
    strong = (prim["S1_gate_within_UBM_rho_ge_0.60"] and t["H3_cross_UBM_gt_bestPERM"]["significant"]
              and t["H4_cross_UBM_gt_HAND"]["significant"] and xc["UBM"]["rho"] >= 0.5
              and null["cross_aalborgc2"]["p"] < 0.05 and per_cell_pos and xc["UBM"]["rho"] >= xc["LINRAW"]["rho"]
              and kills["K2_band_shift_and_duration"]["pass"] and kills["K3_level"]["pass"])
    if not prim["S1_gate_within_UBM_rho_ge_0.60"]:
        verdict = "UNINTERPRETABLE (S1 failed)"
    elif strong:
        verdict = "STRONG"
    elif t["H3_cross_UBM_gt_bestPERM"]["significant"] and null["cross_aalborgc2"]["p"] < 0.05:
        verdict = "WEAK"
    elif t["H1_within_UBM_gt_bestPERM"]["significant"] or t["H2_within_UBM_gt_HAND"]["significant"]:
        verdict = "NULL across labs; WEAK within lab"  # pre-reg ambiguity resolved in deviations.md D1
    else:
        verdict = "NULL"
    prim["verdict_by_rule"] = verdict
    prim["verdict_inputs"] = {"per_cell_all_positive": per_cell_pos, "best_perm_within": bpw, "best_perm_cross": bpc}
    for name, obj in (("primary", prim), ("null", null), ("kills", kills)):
        tmp = os.path.join(RD, name + ".json.tmp")
        json.dump(obj, open(tmp, "w"), indent=1); os.replace(tmp, os.path.join(RD, name + ".json"))
    np.savez_compressed(os.path.join(RD, "predictions.npz"), **P, hust_soh=y, hust_cell=cells,
                        hust_cycle=H["cycle"], aal_soh=A["soh"], aal_cell=A["cell"], aal_round=A["cycle"])
    print("VERDICT", verdict, "total s", time.time() - t0, flush=True)


if __name__ == "__main__":
    main()
