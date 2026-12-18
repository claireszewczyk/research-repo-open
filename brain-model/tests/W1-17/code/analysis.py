"""Pre-registered analysis for idea #17 (docs/preregistration.md sections 4-7).
Usage: analysis.py <work_d1_dir> <work_d2_dir> <results_dir> [n_null] [d2_participants.tsv]"""
import glob
import json
import os
import sys
import time

import numpy as np
from joblib import Parallel, delayed

W1, W2, RES = sys.argv[1], sys.argv[2], sys.argv[3]
NNULL = int(sys.argv[4]) if len(sys.argv) > 4 else 200
PART2 = sys.argv[5] if len(sys.argv) > 5 else None
NBOOT = int(os.environ.get("NBOOT", 2000))
ALPHAS = np.logspace(-2, 5, 8)
os.makedirs(RES, exist_ok=True)
T0 = time.time()


def log(*a):
    print(f"[{time.time() - T0:7.1f}s]", *a, flush=True)


def dump(name, obj):
    tmp = f"{RES}/{name}.tmp"
    with open(tmp, "w") as f:
        json.dump(obj, f, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o))
    os.replace(tmp, f"{RES}/{name}")


# ------------------------------------------------------------------ data
def load(wdir):
    keys = None
    rows = {}
    subs_all, dropped = [], []
    for f in sorted(glob.glob(f"{wdir}/*.npz")):
        d = np.load(f, allow_pickle=True)
        sub = os.path.basename(f)[:-4]
        subs_all.append(sub)
        if "dropped" in d.files:
            dropped.append(sub)
            continue
        use = d["use"]
        n = int(use.sum())
        r = {"y": d["rr"][use], "strict": d["strict"][use], "g": np.array([sub] * n)}
        for k in d.files:
            if k.startswith(("ubm_", "perm", "hand_", "hrtwin_", "fusion_", "gen9_", "x1_")):
                r[k] = d[k]
        for k in ["hand_real", "hand_k2", "hand_k3"]:
            v = k.split("_")[1]
            if k in r:
                r[k] = np.concatenate([r[k], r[f"gen9_{v}"]], axis=1)  # HAND = PPG-respiration + generic 9
        if keys is None:
            keys = set(r)
        keys &= set(r)
        rows[sub] = (r, {"n_seg": len(use), "n_keep": int(d["keep"].sum()), "n_use": n,
                         "skew": float(d["skew"]), "fs_orig": float(d["fs_orig"])})
    data = {k: np.concatenate([rows[s][0][k] for s in rows]) for k in keys}
    qc = {"n_files": len(subs_all), "n_dropped": len(dropped), "dropped": dropped,
          "n_subjects": len(rows), "n_segments": int(len(data["y"])),
          "per_subject": {s: rows[s][1] for s in rows}}
    return data, qc


# ------------------------------------------------------------------ ridge via SVD
def subject_folds(g, k, seed):
    us = np.unique(g)
    rng = np.random.default_rng(seed)
    perm = rng.permutation(us)
    fold_of = {s: i % k for i, s in enumerate(perm)}
    return np.array([fold_of[s] for s in g])


def prep_stats(X):
    med = np.nanmedian(X, axis=0)
    med = np.where(np.isfinite(med), med, 0.0)
    Xi = np.where(np.isfinite(X), X, med)
    mu, sd = Xi.mean(0), Xi.std(0)
    sd = np.where(sd > 1e-12, sd, 1.0)
    return med, mu, sd


def apply_stats(X, st):
    med, mu, sd = st
    return ((np.where(np.isfinite(X), X, med) - mu) / sd).astype(np.float64)


class Ridge:
    """Ridge on standardized X, alpha chosen by inner subject-grouped 5-fold CV on MAE."""

    def __init__(self, X, g, seed=1):
        self.st = prep_stats(X)
        Xs = apply_stats(X, self.st)
        self.Xs = Xs
        inner = subject_folds(g, 5, seed)
        self.inner = []
        for j in range(5):
            tr, va = inner != j, inner == j
            U, s, Vt = np.linalg.svd(Xs[tr], full_matrices=False)
            self.inner.append((tr, va, U, s, Vt))
        self.full = np.linalg.svd(Xs, full_matrices=False)

    @staticmethod
    def _pred(U, s, Vt, ytr, Xte, alpha):
        ym = ytr.mean()
        w = Vt.T @ ((s / (s ** 2 + alpha)) * (U.T @ (ytr - ym)))
        return Xte @ w + ym, w, ym

    def solve(self, y):
        """Pure: returns (alpha, w, b) without mutating self (thread-safe)."""
        maes = np.zeros(len(ALPHAS))
        for tr, va, U, s, Vt in self.inner:
            for ai, a in enumerate(ALPHAS):
                p = np.clip(self._pred(U, s, Vt, y[tr], self.Xs[va], a)[0], 4, 45)
                maes[ai] += np.abs(p - y[va]).sum()
        alpha = ALPHAS[int(np.argmin(maes))]
        U, s, Vt = self.full
        _, w, b = self._pred(U, s, Vt, y, self.Xs[:1], alpha)
        return alpha, w, b

    def fit(self, y):
        self.alpha, self.w, self.b = self.solve(y)
        return self

    def predict(self, X):
        return np.clip(apply_stats(X, self.st) @ self.w + self.b, 4, 45)


def cv(X, y, g, folds, return_models=False):
    pred = np.zeros(len(y))
    models = []
    for k in np.unique(folds):
        tr, te = folds != k, folds == k
        m = Ridge(X[tr], g[tr]).fit(y[tr])
        pred[te] = m.predict(X[te])
        models.append((k, m))
    return (pred, models) if return_models else pred


# ------------------------------------------------------------------ metrics
def mae(y, p):
    return float(np.mean(np.abs(y - p)))


def within_z(y, p, g):
    z = {}
    for s in np.unique(g):
        m = g == s
        if m.sum() >= 5 and np.std(y[m]) >= 0.5 and np.std(p[m]) > 1e-9:
            z[s] = float(np.arctanh(np.clip(np.corrcoef(y[m], p[m])[0, 1], -0.999, 0.999)))
    return z


def within_r(y, p, g):
    z = within_z(y, p, g)
    return float(np.tanh(np.mean(list(z.values())))) if z else float("nan"), len(z)


def summary(y, p, g):
    wr, nw = within_r(y, p, g)
    return {"mae": mae(y, p), "within_r": wr, "n_within": nw, "pooled_r": float(np.corrcoef(y, p)[0, 1])
            if np.std(p) > 0 else float("nan"), "n_seg": int(len(y)), "n_sub": int(len(np.unique(g)))}


def boot_mae_diff(y, p_ctrl, p_ubm, g, seed=0):
    """diff = MAE(ctrl) - MAE(ubm); >0 favours UBM. Returns obs, CI, one-sided p (share <= 0)."""
    rng = np.random.default_rng(seed)
    us = np.unique(g)
    idx = {s: np.where(g == s)[0] for s in us}
    ac, au = np.abs(y - p_ctrl), np.abs(y - p_ubm)
    sc = np.array([ac[idx[s]].sum() for s in us])
    su = np.array([au[idx[s]].sum() for s in us])
    n = np.array([len(idx[s]) for s in us])
    obs = mae(y, p_ctrl) - mae(y, p_ubm)
    d = []
    for _ in range(NBOOT):
        b = rng.integers(0, len(us), len(us))
        d.append((sc[b].sum() - su[b].sum()) / n[b].sum())
    d = np.array(d)
    return {"diff": obs, "ci_lo": float(np.percentile(d, 2.5)), "ci_hi": float(np.percentile(d, 97.5)),
            "p": float((d <= 0).mean())}


def boot_wr_diff(y, p_ubm, p_ctrl, g, seed=0):
    """diff = mean z(UBM) - mean z(ctrl) over subjects eligible for both; >0 favours UBM."""
    zu, zc = within_z(y, p_ubm, g), within_z(y, p_ctrl, g)
    common = sorted(set(zu) & set(zc))
    if len(common) < 3:
        return {"diff": float("nan"), "p": float("nan"), "n": len(common)}
    a = np.array([zu[s] - zc[s] for s in common])
    rng = np.random.default_rng(seed)
    d = np.array([a[rng.integers(0, len(a), len(a))].mean() for _ in range(NBOOT)])
    return {"diff_z": float(a.mean()), "ci_lo": float(np.percentile(d, 2.5)), "ci_hi": float(np.percentile(d, 97.5)),
            "p": float((d <= 0).mean()), "n": len(common)}


def holm(p):
    p = np.asarray(p, float)
    order = np.argsort(p)
    adj = np.empty_like(p)
    run = 0
    for r, i in enumerate(order):
        run = max(run, (len(p) - r) * p[i])
        adj[i] = min(1.0, run)
    return adj


# ------------------------------------------------------------------ main
def main():
    d1, qc1 = load(W1)
    d2, qc2 = load(W2)
    log("D1", qc1["n_subjects"], "subjects", qc1["n_segments"], "segments; D2", qc2["n_subjects"], qc2["n_segments"])
    y1, g1, y2, g2 = d1["y"], d1["g"], d2["y"], d2["g"]
    folds1 = subject_folds(g1, 10, 0)
    folds2 = subject_folds(g2, 10, 0)
    qc = {"D1": qc1, "D2": qc2,
          "D1_ref": {"mean": float(y1.mean()), "sd": float(y1.std()), "strict_frac": float(d1["strict"].mean())},
          "D2_ref": {"mean": float(y2.mean()), "sd": float(y2.std()), "strict_frac": float(d2["strict"].mean())}}
    dump("qc.json", qc)

    # ---- D1 CV, all representations (X4 real)
    reps = {"UBM": "ubm_real", "PERM0": "perm0_real", "PERM1": "perm1_real", "PERM2": "perm2_real",
            "HAND": "hand_real", "HRTWIN": "hrtwin_real"}
    P1, M1 = {}, {}
    for name, key in reps.items():
        P1[name], M1[name] = cv(d1[key], y1, g1, folds1, return_models=True)
        log("D1 CV", name, summary(y1, P1[name], g1))
    # MEAN and FUSION-0 baselines
    P1["MEAN"] = np.zeros(len(y1))
    for k in np.unique(folds1):
        P1["MEAN"][folds1 == k] = y1[folds1 != k].mean()
    fu = d1["fusion_real"].copy()
    P1["FUSION0"] = np.clip(np.where(np.isfinite(fu), fu, y1.mean()), 4, 45)
    perm_maes = {s: mae(y1, P1[f"PERM{s}"]) for s in range(3)}
    best = int(min(perm_maes, key=perm_maes.get))
    P1["PERMBEST"] = P1[f"PERM{best}"]
    pb_key = f"perm{best}"
    log("PERM best seed", best, perm_maes)

    # ---- D2 transfer (fit on all D1, frozen) and D2 within CV
    P2t, P2w = {}, {}
    for name, key in [("UBM", "ubm_real"), ("PERMBEST", f"{pb_key}_real"), ("HAND", "hand_real"),
                      ("HRTWIN", "hrtwin_real")]:
        m = Ridge(d1[key], g1).fit(y1)
        P2t[name] = m.predict(d2[key])
        P2w[name] = cv(d2[key], y2, g2, folds2)
        log("D2", name, "transfer", summary(y2, P2t[name], g2), "within", summary(y2, P2w[name], g2))
    P2t["MEAN"] = np.full(len(y2), y1.mean())
    fu2 = d2["fusion_real"]
    P2t["FUSION0"] = np.clip(np.where(np.isfinite(fu2), fu2, y1.mean()), 4, 45)
    P2w["MEAN"] = np.zeros(len(y2))
    for k in np.unique(folds2):
        P2w["MEAN"][folds2 == k] = y2[folds2 != k].mean()

    # ---- shuffled-label null for UBM on D1 (SVDs cached per fold; y permuted within each training fold)
    log("null: caching folds")
    cache = []
    for k in np.unique(folds1):
        tr, te = folds1 != k, folds1 == k
        m = Ridge(d1["ubm_real"][tr], g1[tr])
        cache.append((tr, te, m, apply_stats(d1["ubm_real"][te], m.st)))

    def one_null(rep):
        rng = np.random.default_rng(1000 + rep)
        p = np.zeros(len(y1))
        for tr, te, m, Xte in cache:
            ytr = y1[tr].copy()
            rng.shuffle(ytr)
            _, w, b = m.solve(ytr)
            p[te] = np.clip(Xte @ w + b, 4, 45)
        return mae(y1, p)

    null = Parallel(n_jobs=3, backend="threading")(delayed(one_null)(r) for r in range(NNULL))
    null = np.array(null)
    obs = mae(y1, P1["UBM"])
    p_null = float((1 + (null <= obs).sum()) / (NNULL + 1))
    dump("null.json", {"n": NNULL, "observed_mae_ubm": obs, "null_mae": null.tolist(), "p": p_null,
                       "null_mean": float(null.mean()), "null_min": float(null.min())})
    log("null done p=", p_null, "null mean", null.mean())

    # ---- primary tests
    tests = {
        "P1_D1_UBM_vs_PERMBEST_MAE": boot_mae_diff(y1, P1["PERMBEST"], P1["UBM"], g1),
        "P2_D1_UBM_vs_HAND_MAE": boot_mae_diff(y1, P1["HAND"], P1["UBM"], g1),
        "P3_D2transfer_UBM_vs_HAND_MAE": boot_mae_diff(y2, P2t["HAND"], P2t["UBM"], g2),
        "P4_D1_UBM_vs_HAND_withinR": boot_wr_diff(y1, P1["UBM"], P1["HAND"], g1),
        "P5_D1_UBM_vs_shuffled_null": {"p": p_null, "observed": obs, "null_mean": float(null.mean())},
        "P6_D2transfer_UBM_vs_PERMBEST_MAE": boot_mae_diff(y2, P2t["PERMBEST"], P2t["UBM"], g2),
    }
    names = list(tests)
    adj = holm([tests[n]["p"] for n in names])
    for n, a in zip(names, adj):
        tests[n]["p_holm"] = float(a)
        tests[n]["pass"] = bool(a < 0.05)
    primary = {
        "perm_best_seed": best, "perm_seed_maes": perm_maes,
        "D1_cv": {k: summary(y1, v, g1) for k, v in P1.items()},
        "D2_transfer": {k: summary(y2, v, g2) for k, v in P2t.items()},
        "D2_within_cv": {k: summary(y2, v, g2) for k, v in P2w.items()},
        "alphas_D1": {k: [float(m.alpha) for _, m in M1[k]] for k in M1},
        "tests": tests,
    }
    dump("primary.json", primary)
    log("primary tests", {n: (round(tests[n]["p_holm"], 4), tests[n]["pass"]) for n in names})

    # ---- kill tests
    kills = {}
    ub = summary(y1, P1["UBM"], g1)
    hr = summary(y1, P1["HRTWIN"], g1)
    kills["K1_hr_twin"] = {"UBM": ub, "HRTWIN": hr, "boot_HRTWIN_minus_UBM": boot_mae_diff(y1, P1["HRTWIN"], P1["UBM"], g1),
                           "flag": bool(hr["mae"] <= ub["mae"] + 0.2 or not (ub["within_r"] >= 0.10))}
    # K2: frozen probes applied to beat-shuffled surrogate
    k2 = {}
    for name, key in [("UBM", "ubm"), ("PERMBEST", pb_key), ("HAND", "hand"), ("HRTWIN", "hrtwin")]:
        p = np.zeros(len(y1))
        for k, m in M1[name if name != "PERMBEST" else f"PERM{best}"]:
            te = folds1 == k
            p[te] = m.predict(d1[f"{key}_k2"][te])
        real = summary(y1, P1[name], g1)
        sur = summary(y1, p, g1)
        killed = bool(real["within_r"] >= 0.10 and sur["within_r"] >= 0.5 * real["within_r"])
        k2[name] = {"real": real, "surrogate": sur, "killed_H3": killed}
    fu_k2 = np.clip(np.where(np.isfinite(d1["fusion_k2"]), d1["fusion_k2"], y1.mean()), 4, 45)
    k2["FUSION0"] = {"real": summary(y1, P1["FUSION0"], g1), "surrogate": summary(y1, fu_k2, g1)}
    kills["K2_beat_shuffle_frozen"] = k2
    # K3: template beats (timing only), retrained
    k3p = {}
    for name, key in [("UBM", "ubm_k3"), ("PERMBEST", f"{pb_key}_k3"), ("HAND", "hand_k3")]:
        k3p[name] = cv(d1[key], y1, g1, folds1)
    k3 = {n: {"real": summary(y1, P1[n], g1), "k3": summary(y1, k3p[n], g1)} for n in k3p}
    for n in k3:
        rr_, kk = k3[n]["real"]["within_r"], k3[n]["k3"]["within_r"]
        k3[n]["frac_within_r_kept"] = float(kk / rr_) if rr_ and np.isfinite(rr_) else float("nan")
    k3["UBM_reads_timing"] = bool(k3["UBM"]["frac_within_r_kept"] >= 0.7)
    k3["UBM_vs_PERM_on_K3"] = boot_mae_diff(y1, k3p["PERMBEST"], k3p["UBM"], g1)
    k3["UBM_vs_HAND_on_K3"] = boot_mae_diff(y1, k3p["HAND"], k3p["UBM"], g1)
    k3["UBM_still_works"] = bool(k3["UBM_vs_PERM_on_K3"]["p"] < 0.05)
    kills["K3_template_timing_only_retrained"] = k3
    log("K3", {n: k3[n]["k3"] for n in ["UBM", "PERMBEST", "HAND"]})
    # K4: X1 real-time mapping
    if "x1_ubm" in d1:
        x1u = cv(d1["x1_ubm"], y1, g1, folds1)
        x1p = cv(d1[f"x1_{pb_key}"], y1, g1, folds1)
        kills["K4_timescale_X1"] = {"UBM_X1": summary(y1, x1u, g1), "PERMBEST_X1": summary(y1, x1p, g1),
                                    "UBM_X4": ub, "HAND": summary(y1, P1["HAND"], g1),
                                    "P1_X1_UBM_vs_PERM": boot_mae_diff(y1, x1p, x1u, g1),
                                    "P2_X1_UBM_vs_HAND": boot_mae_diff(y1, P1["HAND"], x1u, g1)}
        log("K4", kills["K4_timescale_X1"]["UBM_X1"])
    # K5: strict-quality subset (main CV predictions evaluated on strict rows)
    s = d1["strict"].astype(bool)
    k5 = {"n_seg": int(s.sum()), "n_sub": int(len(np.unique(g1[s]))),
          "P1": boot_mae_diff(y1[s], P1["PERMBEST"][s], P1["UBM"][s], g1[s]),
          "P2": boot_mae_diff(y1[s], P1["HAND"][s], P1["UBM"][s], g1[s]),
          "P4": boot_wr_diff(y1[s], P1["UBM"][s], P1["HAND"][s], g1[s]),
          "summaries": {n: summary(y1[s], P1[n][s], g1[s]) for n in ["UBM", "PERMBEST", "HAND", "MEAN"]}}
    full_sign = {"P1": np.sign(tests[names[0]]["diff"]), "P2": np.sign(tests[names[1]]["diff"]),
                 "P4": np.sign(tests[names[3]]["diff_z"])}
    k5["flag_sign_flip"] = bool(any(np.sign(k5[t]["diff" if t != "P4" else "diff_z"]) != full_sign[t] for t in full_sign))
    kills["K5_strict_reference"] = k5
    # K6: D2 per site
    if PART2 and os.path.exists(PART2):
        import csv
        site = {r["participant_id"]: r["site"] for r in csv.DictReader(open(PART2), delimiter="\t")}
        age = {r["participant_id"]: r["agegroup"] for r in csv.DictReader(open(PART2), delimiter="\t")}
        k6 = {}
        for col, mp in [("site", site), ("agegroup", age)]:
            lab = np.array([mp.get(x, "NA") for x in g2])
            for v in np.unique(lab):
                m = lab == v
                k6[f"{col}={v}"] = {n: summary(y2[m], P2t[n][m], g2[m]) for n in ["UBM", "PERMBEST", "HAND", "MEAN", "FUSION0"]}
                k6[f"{col}={v}"]["UBM_vs_HAND"] = boot_mae_diff(y2[m], P2t["HAND"][m], P2t["UBM"][m], g2[m])
        sites = [k for k in k6 if k.startswith("site=")]
        adv = [k6[k]["UBM_vs_HAND"]["diff"] > 0 for k in sites]
        k6["flag_one_site_only"] = bool(tests[names[2]]["diff"] > 0 and sum(adv) < len(sites))
        kills["K6_D2_by_site_age"] = k6
    dump("kills.json", kills)
    np.savez_compressed(f"{RES}/predictions.npz", y1=y1, g1=g1, y2=y2, g2=g2, folds1=folds1,
                        **{f"D1_{k}": v for k, v in P1.items()}, **{f"D2t_{k}": v for k, v in P2t.items()},
                        **{f"D2w_{k}": v for k, v in P2w.items()})

    # ---- verdict (prereg section 7)
    T = {n.split("_")[0]: tests[n]["pass"] for n in names}
    k2_ubm_killed = kills["K2_beat_shuffle_frozen"]["UBM"]["killed_H3"]
    if qc1["n_subjects"] < 50 or qc2["n_subjects"] < 50:
        v = "BLOCKED"
    elif not (T["P1"] and T["P5"]):
        v = "NULL"
    elif T["P2"] and T["P3"] and not k2_ubm_killed:
        v = "STRONG"
    else:
        v = "WEAK"
    dump("verdict.json", {"verdict_by_prereg_rule": v, "tests_pass": T, "K2_UBM_killed": k2_ubm_killed})
    log("VERDICT", v)


if __name__ == "__main__":
    main()
