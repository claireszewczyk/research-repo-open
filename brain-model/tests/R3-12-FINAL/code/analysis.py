"""R3-12 final confirmation analysis = the broadband retest's analysis.py, frozen, plus only:
  * SNR-tertile refits of a2 (HAND_FULL) and c2 (UBM+HAND_FULL): the new PRIMARY test,
  * SNR-matched delta by magnitude bin (for the figure),
  * within-magnitude-type refits for NC D, L, W (a/c and a2/c2),
  * the shuffled null also for a2 - c2 (same permutations),
  * SC -> NC transfer,
  * the new verdict rule (CONFIRMED / WEAK / CLOSED).
Everything else (features, models, folds, seeds, alpha grid, bootstrap, cap) is unchanged.
Original retest docstring follows.

Broadband retest analysis (adapted from R3-12 code/analysis.py).

Ridge models on HAND_BASE / HAND_FULL / UBM / PERM, 5x5 station x day grid CV per network,
NC -> SC transfer, kill tests K1-K5, shuffled null. Writes results/*.csv and results/summary.json.

Usage: python analysis.py [--nnull 200] [--nboot 2000] [--tag main] [--dryrun]
"""
import argparse, glob, json, os, time, zlib
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ALPHAS = np.logspace(-2, 5, 15)
CAP = 60000
TYPES = {"NC": ["D", "L", "W"], "SC": ["l"]}


# ---------------- data ----------------
def load(net):
    parts = []
    for f in sorted(glob.glob(f"{ROOT}/data_feats/feat_{net}_*.npz")):
        d = np.load(f, allow_pickle=False)
        df = pd.DataFrame({k: d[k] for k in ["event_id", "event_time", "mag", "mag_type", "depth_km",
                                             "station", "distance_km", "snr_z"]})
        df["year_file"] = os.path.basename(f)[5:-4]
        for nm, cols in (("HAND_BASE", "base_cols"), ("HAND_RATIO", "ratio_cols")):
            for i, c in enumerate(d[cols]):
                df[str(c)] = d[nm][:, i]
        arrs = {k: d[k] for k in ["UBM_z", "PERM_z", "UBM_3c", "PERM_3c"] if k in d.files}
        parts.append((df, arrs))
    if not parts:
        return None, None, [], []
    d = np.load(sorted(glob.glob(f"{ROOT}/data_feats/feat_{net}_*.npz"))[0])
    bc, rc = [str(c) for c in d["base_cols"]], [str(c) for c in d["ratio_cols"]]
    df = pd.concat([p[0] for p in parts], ignore_index=True)
    keys = set.intersection(*[set(p[1]) for p in parts])
    A = {k: np.concatenate([p[1][k] for p in parts]) for k in keys}
    return df, A, bc, rc


def select(df, A, net, cols):
    keep = df.mag_type.isin(TYPES[net]).values & np.isfinite(df.mag.values.astype(float))
    keep &= np.isfinite(df[cols].values.astype(float)).all(1)
    for k in A:
        keep &= np.isfinite(A[k]).all(1)
    n = keep.sum()
    if n > CAP:  # label-blind event-wise cap
        frac = CAP / n
        keep &= np.array([zlib.crc32(e.encode()) / 2 ** 32 < frac for e in df.event_id.values])
    idx = np.where(keep)[0]
    return df.iloc[idx].reset_index(drop=True), {k: v[idx] for k, v in A.items()}


def type_cov(df, net, notype=False, force=None):
    if net != "NC" or notype:
        return np.zeros((len(df), 0))
    t = df.mag_type.values if force is None else np.array([force] * len(df))
    return np.column_stack([(t == "L").astype(float), (t == "W").astype(float)])


def design(df, a, model, B, R, I):
    ld = df[["log_dist"]].values.astype(float)
    U, PU = a["UBM_z"], a["PERM_z"]
    spec = {"a": [B, I], "c": [U, B, I], "a2": [B, R, I], "c2": [U, B, R, I],
            "b": [U, ld, I], "pc": [PU, B, I], "pb": [PU, ld, I], "pc2": [PU, B, R, I]}
    if "UBM_3c" in a:
        spec["c3"] = [a["UBM_3c"], B, I]
        spec["pc3"] = [a["PERM_3c"], B, I]
    return np.column_stack(spec[model])


# ---------------- ridge ----------------
def _std(Xtr, Xte):
    mu = Xtr.mean(0); sd = Xtr.std(0); sd[sd < 1e-12] = 1.0
    return (Xtr - mu) / sd, (Xte - mu) / sd


def ridge_fit_predict(Xtr, ytr, Xte, alpha):
    Xs, Xt = _std(Xtr, Xte)
    ym = ytr.mean(0)
    G = Xs.T @ Xs
    G[np.diag_indices_from(G)] += alpha
    w = np.linalg.solve(G, Xs.T @ (ytr - ym))
    return Xt @ w + ym


def choose_alpha(X, y, groups):
    err = np.zeros(len(ALPHAS))
    for tr, te in GroupKFold(3).split(X, y, groups):
        Xs, Xt = _std(X[tr], X[te])
        ym = y[tr].mean()
        evals, evecs = np.linalg.eigh(Xs.T @ Xs)
        bt = evecs.T @ (Xs.T @ (y[tr] - ym))
        for i, al in enumerate(ALPHAS):
            err[i] += np.abs(Xt @ (evecs @ (bt / (evals + al))) + ym - y[te]).sum()
    return ALPHAS[np.argmin(err)]


def grid_folds(df, seed=0):
    st = df.station.values
    day = df.event_time.str[:10].values
    sf = np.zeros(len(df), int)
    for k, (_, te) in enumerate(GroupKFold(5).split(st, groups=st)):
        sf[te] = k
    r = np.random.default_rng(seed)
    ud = np.unique(day); dmap = dict(zip(ud, r.permutation(len(ud)) % 5))
    dfold = np.array([dmap[x] for x in day])
    folds = []
    for i in range(5):
        for j in range(5):
            te = np.where((sf == i) & (dfold == j))[0]
            tr = np.where((sf != i) & (dfold != j))[0]
            if len(te):
                folds.append((tr, te))
    return folds


def cv_predict(X, y, df, folds, alphas=None):
    pred = np.full(len(y), np.nan); used = []
    st = df.station.values
    for k, (tr, te) in enumerate(folds):
        al = choose_alpha(X[tr], y[tr], st[tr]) if alphas is None else alphas[k]
        used.append(al)
        pred[te] = ridge_fit_predict(X[tr], y[tr], X[te], al)
    return pred, used


# ---------------- stats ----------------
def boot_delta(err_ref, err_new, events, nboot, seed=1):
    """delta = MAE(ref) - MAE(new); cluster bootstrap over events."""
    rng = np.random.default_rng(seed)
    codes, uniq = pd.factorize(events)
    ne = len(uniq)
    sr = np.bincount(codes, err_ref, ne); sn = np.bincount(codes, err_new, ne); cnt = np.bincount(codes, minlength=ne)
    point = (sr.sum() - sn.sum()) / cnt.sum()
    W = np.stack([np.bincount(rng.integers(0, ne, ne), minlength=ne) for _ in range(nboot)])
    bs = (W @ sr - W @ sn) / (W @ cnt)
    lo, hi = np.percentile(bs, [2.5, 97.5])
    return float(point), float(lo), float(hi)


def metrics(y, p):
    out = {"n": int(len(y)), "MAE": float(np.mean(np.abs(y - p))),
           "R2": float(1 - np.sum((y - p) ** 2) / np.sum((y - y.mean()) ** 2))}
    lab = y >= 3
    out["AUC_M3"] = float(roc_auc_score(lab, p)) if 0 < lab.sum() < len(lab) else np.nan
    out["n_M3"] = int(lab.sum())
    m3 = lab
    out["MAE_M3"] = float(np.mean(np.abs(y[m3] - p[m3]))) if m3.any() else np.nan
    return out


def event_level(df, y, p):
    g = pd.DataFrame({"e": df.event_id.values, "y": y, "p": p}).groupby("e").mean()
    return metrics(g.y.values, g.p.values)


def trow(name, res, n=None, **kw):
    p, lo, hi = res
    return {"test": name, "point": p, "ci_lo": lo, "ci_hi": hi, "ci_excludes_0": bool(lo > 0 or hi < 0), "n": n, **kw}


# ---------------- per network ----------------
def run_net(net, args, out):
    t0 = time.time()
    df0, A0, bc, rc = load(net)
    if df0 is None:
        return None
    df, A = select(df0, A0, net, bc + rc)
    if args.dryrun:
        df["mag"] = np.random.default_rng(99).permutation(df.mag.values)
    y = df.mag.values.astype(float)
    B = df[bc].values.astype(float); R = df[rc].values.astype(float)
    I = type_cov(df, net)
    folds = grid_folds(df)
    NB = args.nboot
    S = {"net": net, "n": len(df), "n_events": int(df.event_id.nunique()), "n_stations": int(df.station.nunique()),
         "years": sorted(df.year_file.unique().tolist()), "mag_types": df.mag_type.value_counts().to_dict(),
         "n_M3": int((y >= 3).sum()), "n_M3_events": int(df.event_id[y >= 3].nunique()),
         "n_before_select": len(df0)}
    print(json.dumps(S), flush=True)
    models = ["a", "c", "a2", "c2", "b", "pc", "pb", "pc2"] + (["c3", "pc3"] if "UBM_3c" in A else [])
    P, AL = {}, {}
    rows = []
    for m in models:
        P[m], AL[m] = cv_predict(design(df, A, m, B, R, I), y, df, folds)
        r = {"net": net, "model": m, "set": "cv", **metrics(y, P[m])}
        r.update({f"event_{k}": v for k, v in event_level(df, y, P[m]).items()})
        rows.append(r)
        print(net, m, {k: round(v, 4) for k, v in metrics(y, P[m]).items()}, f"{time.time() - t0:.0f}s", flush=True)
    E = {m: np.abs(y - P[m]) for m in models}
    ev = df.event_id.values
    m3 = y >= 3
    T = []
    T.append(trow("H1_M3_a_minus_c", boot_delta(E["a"][m3], E["c"][m3], ev[m3], NB), m3.sum()))
    T.append(trow("H2_all_a_minus_c", boot_delta(E["a"], E["c"], ev, NB), len(y)))
    T.append(trow("K2_M3_a2_minus_c2", boot_delta(E["a2"][m3], E["c2"][m3], ev[m3], NB), m3.sum()))
    T.append(trow("K2_all_a2_minus_c2", boot_delta(E["a2"], E["c2"], ev, NB), len(y)))
    T.append(trow("ratio_gain_M3_a_minus_a2", boot_delta(E["a"][m3], E["a2"][m3], ev[m3], NB), m3.sum()))
    T.append(trow("K4_M3_pc_minus_c", boot_delta(E["pc"][m3], E["c"][m3], ev[m3], NB), m3.sum()))
    T.append(trow("K4_all_pc_minus_c", boot_delta(E["pc"], E["c"], ev, NB), len(y)))
    T.append(trow("PERM_M3_a_minus_pc", boot_delta(E["a"][m3], E["pc"][m3], ev[m3], NB), m3.sum()))
    T.append(trow("PERM_M3_a2_minus_pc2", boot_delta(E["a2"][m3], E["pc2"][m3], ev[m3], NB), m3.sum()))
    T.append(trow("P3_all_pb_minus_b", boot_delta(E["pb"], E["b"], ev, NB), len(y)))
    T.append(trow("all_a_minus_b", boot_delta(E["a"], E["b"], ev, NB), len(y)))
    if "c3" in models:
        T.append(trow("sec3c_M3_a_minus_c3", boot_delta(E["a"][m3], E["c3"][m3], ev[m3], NB), m3.sum()))
        T.append(trow("sec3c_all_a_minus_c3", boot_delta(E["a"], E["c3"], ev, NB), len(y)))
        T.append(trow("sec3c_M3_pc3_minus_c3", boot_delta(E["pc3"][m3], E["c3"][m3], ev[m3], NB), m3.sum()))

    # strata: magnitude bins, distance terciles
    strat = []
    mb = pd.cut(y, [-10, 1, 2, 3, 4, 10], right=False, labels=["M<1", "1<=M<2", "2<=M<3", "3<=M<4", "M>=4"]).astype(str)
    dt = pd.qcut(df.distance_km.astype(float), 3, labels=["near", "mid", "far"]).astype(str).values
    for name, lab in (("magnitude", mb), ("distance", dt)):
        for g in pd.unique(lab):
            s = lab == g
            if s.sum() < 20:
                continue
            for ref, new, tag in (("a", "c", "a_minus_c"), ("a2", "c2", "a2_minus_c2"), ("pc", "c", "pc_minus_c")):
                p_, lo, hi = boot_delta(E[ref][s], E[new][s], ev[s], NB)
                strat.append({"net": net, "stratum": name, "bin": g, "comparison": tag, "n": int(s.sum()),
                              "n_events": int(pd.Series(ev[s]).nunique()), "MAE_ref": E[ref][s].mean(),
                              "MAE_new": E[new][s].mean(), "delta": p_, "ci_lo": lo, "ci_hi": hi,
                              "bin_lo": float(df.distance_km[s].min()) if name == "distance" else float(y[s].min()),
                              "bin_hi": float(df.distance_km[s].max()) if name == "distance" else float(y[s].max())})
            if name == "distance":
                s3 = s & m3
                if s3.sum() >= 20:
                    p_, lo, hi = boot_delta(E["a"][s3], E["c"][s3], ev[s3], NB)
                    strat.append({"net": net, "stratum": "distance_M3", "bin": g, "comparison": "a_minus_c",
                                  "n": int(s3.sum()), "n_events": int(pd.Series(ev[s3]).nunique()),
                                  "MAE_ref": E["a"][s3].mean(), "MAE_new": E["c"][s3].mean(),
                                  "delta": p_, "ci_lo": lo, "ci_hi": hi,
                                  "bin_lo": float(df.distance_km[s].min()), "bin_hi": float(df.distance_km[s].max())})

    # K3 / PRIMARY: SNR tertiles, refit within tertile; pooled deltas. Pairs a-c (retest K3) and a2-c2 (PRIMARY).
    st3 = pd.qcut(df.log_snr, 3, labels=["snr_low", "snr_mid", "snr_high"]).astype(str).values
    PT = {m: np.full(len(y), np.nan) for m in ("a", "c", "a2", "c2")}
    for g in ["snr_low", "snr_mid", "snr_high"]:
        s = np.where(st3 == g)[0]
        sub = df.iloc[s].reset_index(drop=True); asub = {k: v[s] for k, v in A.items()}
        f2 = grid_folds(sub)
        for m in ("a", "c", "a2", "c2"):
            PT[m][s], _ = cv_predict(design(sub, asub, m, B[s], R[s], I[s]), y[s], sub, f2)
        for ref, new in (("a", "c"), ("a2", "c2")):
            ea, ec = np.abs(y[s] - PT[ref][s]), np.abs(y[s] - PT[new][s])
            for lab_, msk in (("all", np.ones(len(s), bool)), ("M3", y[s] >= 3)):
                if msk.sum() < 10:
                    continue
                p_, lo, hi = boot_delta(ea[msk], ec[msk], ev[s][msk], NB)
                strat.append({"net": net, "stratum": f"snr_refit_{lab_}", "bin": g, "comparison": f"{ref}_minus_{new}",
                              "n": int(msk.sum()), "n_events": int(pd.Series(ev[s][msk]).nunique()),
                              "MAE_ref": ea[msk].mean(), "MAE_new": ec[msk].mean(), "delta": p_, "ci_lo": lo, "ci_hi": hi,
                              "bin_lo": float(sub.snr_z.min()), "bin_hi": float(sub.snr_z.max())})
    pa_t, pc_t = PT["a"], PT["c"]
    ET = {m: np.abs(y - PT[m]) for m in PT}
    T.append(trow("PRIMARY_M3_snr_refit_pooled_a2_minus_c2", boot_delta(ET["a2"][m3], ET["c2"][m3], ev[m3], NB), m3.sum()))
    T.append(trow("PRIMARY_all_snr_refit_pooled_a2_minus_c2", boot_delta(ET["a2"], ET["c2"], ev, NB), len(y)))
    T.append(trow("K3_M3_snr_refit_pooled_a_minus_c", boot_delta(ET["a"][m3], ET["c"][m3], ev[m3], NB), m3.sum()))
    T.append(trow("K3_all_snr_refit_pooled_a_minus_c", boot_delta(ET["a"], ET["c"], ev, NB), len(y)))
    # SNR-matched (pooled refit) delta by magnitude bin, for the figure
    for g in pd.unique(mb):
        s = mb == g
        if s.sum() < 20:
            continue
        for ref, new in (("a", "c"), ("a2", "c2")):
            p_, lo, hi = boot_delta(ET[ref][s], ET[new][s], ev[s], NB)
            strat.append({"net": net, "stratum": "snr_refit_magnitude", "bin": g, "comparison": f"{ref}_minus_{new}",
                          "n": int(s.sum()), "n_events": int(pd.Series(ev[s]).nunique()), "MAE_ref": ET[ref][s].mean(),
                          "MAE_new": ET[new][s].mean(), "delta": p_, "ci_lo": lo, "ci_hi": hi,
                          "bin_lo": float(y[s].min()), "bin_hi": float(y[s].max())})
    print(net, "strata done", f"{time.time() - t0:.0f}s", flush=True)

    # leak diagnostics: UBM-only -> log snr and each ratio feature (CV R^2)
    leak = {}
    for nm, tgt in [] if args.quick else [("log_snr", df.log_snr.values.astype(float))] + [(c, R[:, i]) for i, c in enumerate(rc)]:
        pp, _ = cv_predict(A["UBM_z"], tgt, df, folds)
        leak[nm] = float(1 - np.sum((tgt - pp) ** 2) / np.sum((tgt - tgt.mean()) ** 2))
    print(net, "leak", {k: round(v, 3) for k, v in leak.items()}, flush=True)

    # NC sensitivity: no type indicators; ML only
    sens = []
    if net == "NC" and not args.quick:
        I0 = type_cov(df, net, notype=True)
        pa, _ = cv_predict(design(df, A, "a", B, R, I0), y, df, folds)
        pc, _ = cv_predict(design(df, A, "c", B, R, I0), y, df, folds)
        sens.append(trow("NC_notype_M3_a_minus_c", boot_delta(np.abs(y - pa)[m3], np.abs(y - pc)[m3], ev[m3], NB), m3.sum()))
        sens.append(trow("NC_notype_all_a_minus_c", boot_delta(np.abs(y - pa), np.abs(y - pc), ev, NB), len(y)))
        for typ, tname in (("L", "MLonly"), ("D", "Mdonly"), ("W", "Mwonly")):
            sL = np.where(df.mag_type.values == typ)[0]
            if len(sL) < 200:
                continue
            sub = df.iloc[sL].reset_index(drop=True); asub = {k: v[sL] for k, v in A.items()}
            f2 = grid_folds(sub); yL = y[sL]; I0L = I0[sL]
            PL = {m: cv_predict(design(sub, asub, m, B[sL], R[sL], I0L), yL, sub, f2)[0] for m in ("a", "c", "a2", "c2")}
            mL = yL >= 3
            for ref, new in (("a", "c"), ("a2", "c2")):
                er, en = np.abs(yL - PL[ref]), np.abs(yL - PL[new])
                if mL.sum() >= 10:
                    sens.append(trow(f"NC_{tname}_M3_{ref}_minus_{new}", boot_delta(er[mL], en[mL], sub.event_id.values[mL], NB), mL.sum()))
                sens.append(trow(f"NC_{tname}_all_{ref}_minus_{new}", boot_delta(er, en, sub.event_id.values, NB), len(yL)))
        T += sens

    # shuffled null (models a and c; alpha fixed per fold from real fit)
    Xa = design(df, A, "a", B, R, I); Xc = design(df, A, "c", B, R, I)
    Xa2 = design(df, A, "a2", B, R, I); Xc2 = design(df, A, "c2", B, R, I)
    codes, uniq = pd.factorize(ev)
    ev_mag = pd.Series(y).groupby(codes).first().values
    ev_year = pd.Series(df.year_file.values).groupby(codes).first().values
    r = np.random.default_rng(42)
    Yn = np.empty((len(y), args.nnull))
    for k in range(args.nnull):
        newm = ev_mag.copy()
        for yy in np.unique(ev_year):
            ii = np.where(ev_year == yy)[0]
            newm[ii] = ev_mag[r.permutation(ii)]
        Yn[:, k] = newm[codes]
    Pa = np.full_like(Yn, np.nan); Pc = np.full_like(Yn, np.nan)
    Pa2 = np.full_like(Yn, np.nan); Pc2 = np.full_like(Yn, np.nan)
    for (tr, te), aa, ac, aa2, ac2 in zip(folds, AL["a"], AL["c"], AL["a2"], AL["c2"]):
        Pa[te] = ridge_fit_predict(Xa[tr], Yn[tr], Xa[te], aa)
        Pc[te] = ridge_fit_predict(Xc[tr], Yn[tr], Xc[te], ac)
        Pa2[te] = ridge_fit_predict(Xa2[tr], Yn[tr], Xa2[te], aa2)
        Pc2[te] = ridge_fit_predict(Xc2[tr], Yn[tr], Xc2[te], ac2)
    Ea_n, Ec_n = np.abs(Yn - Pa), np.abs(Yn - Pc)
    M3n = Yn >= 3
    null_d_m3 = ((Ea_n - Ec_n) * M3n).sum(0) / M3n.sum(0)
    null_d_all = (Ea_n - Ec_n).mean(0)
    null_mae_c = Ec_n.mean(0)
    null_d_m3_2 = ((np.abs(Yn - Pa2) - np.abs(Yn - Pc2)) * M3n).sum(0) / M3n.sum(0)
    real_m3_2 = [t for t in T if t["test"] == "K2_M3_a2_minus_c2"][0]["point"]
    real_m3 = T[0]["point"]; real_all = T[1]["point"]
    pd.DataFrame({"null_delta_M3_a_minus_c": null_d_m3, "null_delta_all_a_minus_c": null_d_all,
                  "null_MAE_c": null_mae_c,
                  "null_delta_M3_a2_minus_c2": null_d_m3_2}).to_csv(f"{out}_{net}_null.csv", index=False)
    nullres = {"p_M3_delta": float((np.sum(null_d_m3 >= real_m3) + 1) / (args.nnull + 1)),
               "p_all_delta": float((np.sum(null_d_all >= real_all) + 1) / (args.nnull + 1)),
               "p_MAE_c": float((np.sum(null_mae_c <= E["c"].mean()) + 1) / (args.nnull + 1)),
               "null_M3_delta_mean": float(null_d_m3.mean()), "null_M3_delta_q975": float(np.percentile(null_d_m3, 97.5)),
               "null_all_delta_q975": float(np.percentile(null_d_all, 97.5)),
               "null_MAE_c_min": float(null_mae_c.min()), "real_MAE_c": float(E["c"].mean()),
               "p_M3_delta_a2_minus_c2": float((np.sum(null_d_m3_2 >= real_m3_2) + 1) / (args.nnull + 1)),
               "null_M3_delta_a2_minus_c2_q975": float(np.percentile(null_d_m3_2, 97.5))}
    print(net, "null", nullres, f"{time.time() - t0:.0f}s", flush=True)

    T.append({"test": "null_p_M3_a_minus_c", "point": nullres["p_M3_delta"], "ci_lo": np.nan, "ci_hi": np.nan,
              "ci_excludes_0": None, "n": args.nnull})
    T.append({"test": "null_p_M3_a2_minus_c2", "point": nullres["p_M3_delta_a2_minus_c2"], "ci_lo": np.nan,
              "ci_hi": np.nan, "ci_excludes_0": None, "n": args.nnull})
    for t in T:
        t["net"] = net
    pd.DataFrame({"event_id": ev, "station": df.station, "event_time": df.event_time, "year_file": df.year_file,
                  "mag": y, "mag_type": df.mag_type, "distance_km": df.distance_km, "snr_z": df.snr_z,
                  "depth_km": df.depth_km, **{f"pred_{m}": P[m] for m in models},
                  "pred_a_snrrefit": pa_t, "pred_c_snrrefit": pc_t,
                  "pred_a2_snrrefit": PT["a2"], "pred_c2_snrrefit": PT["c2"]}).to_csv(f"{out}_{net}_pred.csv", index=False)
    S.update({"null": nullres, "leak_R2_from_UBM": leak, "alphas": {m: [float(x) for x in AL[m]] for m in models},
              "runtime_s": time.time() - t0})
    return {"df": df, "A": A, "B": B, "R": R, "rows": rows, "tests": T, "strat": strat, "S": S, "bc": bc, "rc": rc}


def transfer(nc, sc, NB, out):
    """Fit on all NC, predict SC (SC gets the NC 'L' indicator). Sensitivity: NC ML-only fit."""
    rows, T = [], []
    ys = sc["df"].mag.values.astype(float); evs = sc["df"].event_id.values; m3 = ys >= 3
    yn = nc["df"].mag.values.astype(float)
    preds = {}
    for variant in ("all", "MLonly"):
        if variant == "all":
            dn, an, Bn, Rn = nc["df"], nc["A"], nc["B"], nc["R"]; In = type_cov(dn, "NC")
            Is = type_cov(sc["df"], "NC", force="L"); yy = yn
        else:
            s = np.where(nc["df"].mag_type.values == "L")[0]
            dn = nc["df"].iloc[s].reset_index(drop=True); an = {k: v[s] for k, v in nc["A"].items()}
            Bn, Rn = nc["B"][s], nc["R"][s]; In = np.zeros((len(s), 0)); Is = np.zeros((len(sc["df"]), 0)); yy = yn[s]
        P = {}
        for m in ("a", "c", "a2", "c2", "pc"):
            Xn = design(dn, an, m, Bn, Rn, In); Xs_ = design(sc["df"], sc["A"], m, sc["B"], sc["R"], Is)
            al = choose_alpha(Xn, yy, dn.station.values)
            P[m] = ridge_fit_predict(Xn, yy, Xs_, al)
            rows.append({"net": "NC->SC", "train": variant, "model": m, "alpha": al, **metrics(ys, P[m])})
            preds[f"pred_{variant}_{m}"] = P[m]
        E = {m: np.abs(ys - P[m]) for m in P}
        T.append(trow(f"K5_{variant}_M3_a_minus_c", boot_delta(E["a"][m3], E["c"][m3], evs[m3], NB), m3.sum(), net="NC->SC"))
        T.append(trow(f"K5_{variant}_all_a_minus_c", boot_delta(E["a"], E["c"], evs, NB), len(ys), net="NC->SC"))
        T.append(trow(f"K5_{variant}_M3_a2_minus_c2", boot_delta(E["a2"][m3], E["c2"][m3], evs[m3], NB), m3.sum(), net="NC->SC"))
        T.append(trow(f"K5_{variant}_M3_pc_minus_c", boot_delta(E["pc"][m3], E["c"][m3], evs[m3], NB), m3.sum(), net="NC->SC"))
    pd.DataFrame({"event_id": evs, "station": sc["df"].station, "mag": ys, **preds}).to_csv(f"{out}_transfer_pred.csv", index=False)
    return rows, T


def transfer_sc_nc(nc, sc, NB):
    """Added for the final confirmation: fit on all SC (ML only, no type indicators), predict NC
    (no type indicators). Tested on NC M>=3 (all types) and on NC ML ('L') M>=3."""
    rows, T = [], []
    dn = nc["df"]; yn = dn.mag.values.astype(float); evn = dn.event_id.values
    ds = sc["df"]; ys = ds.mag.values.astype(float)
    I0s = np.zeros((len(ds), 0)); I0n = np.zeros((len(dn), 0))
    P = {}
    for m in ("a", "c", "a2", "c2", "pc"):
        Xs_ = design(ds, sc["A"], m, sc["B"], sc["R"], I0s); Xn = design(dn, nc["A"], m, nc["B"], nc["R"], I0n)
        al = choose_alpha(Xs_, ys, ds.station.values)
        P[m] = ridge_fit_predict(Xs_, ys, Xn, al)
        rows.append({"net": "SC->NC", "train": "all", "model": m, "alpha": al, **metrics(yn, P[m])})
    E = {m: np.abs(yn - P[m]) for m in P}
    m3 = yn >= 3; mL = m3 & (dn.mag_type.values == "L")
    for ref, new in (("a", "c"), ("a2", "c2"), ("pc", "c")):
        T.append(trow(f"T_SCtoNC_M3_{ref}_minus_{new}", boot_delta(E[ref][m3], E[new][m3], evn[m3], NB), m3.sum(), net="SC->NC"))
        T.append(trow(f"T_SCtoNC_MLM3_{ref}_minus_{new}", boot_delta(E[ref][mL], E[new][mL], evn[mL], NB), mL.sum(), net="SC->NC"))
    T.append(trow("T_SCtoNC_all_a_minus_c", boot_delta(E["a"], E["c"], evn, NB), len(yn), net="SC->NC"))
    return rows, T


def verdict(T):
    """Final-confirmation rule (docs/04_preregistration.md), fixed before data:
    PRIMARY passes in a network if the pooled SNR-tertile-refit M>=3 delta MAE(a2) - MAE(c2) >= 0.05
    and its bootstrap 95% CI lower bound > 0.
    CONFIRMED = both pass; WEAK = exactly one; CLOSED = neither.
    Overrides to CLOSED: PERM matches UBM (K4: CI of MAE(PERM-c) - MAE(c) on M>=3 includes 0, or is
    negative, in either network) or the shuffled null is not beaten (rank p of the real M>=3 a - c delta
    > 0.05 in either network)."""
    g = {(t["net"], t["test"]): t for t in T}
    nets = ["NC", "SC"]
    prim = {n: bool(g[(n, "PRIMARY_M3_snr_refit_pooled_a2_minus_c2")]["point"] >= 0.05 and
                    g[(n, "PRIMARY_M3_snr_refit_pooled_a2_minus_c2")]["ci_lo"] > 0) for n in nets}
    perm_matches = {n: bool(g[(n, "K4_M3_pc_minus_c")]["ci_lo"] <= 0) for n in nets}
    null_p = {n: g[(n, "null_p_M3_a_minus_c")]["point"] for n in nets}
    null_not_beaten = {n: bool(null_p[n] > 0.05) for n in nets}
    npass = sum(prim.values())
    v = {2: "CONFIRMED", 1: "WEAK", 0: "CLOSED"}[npass]
    override = any(perm_matches.values()) or any(null_not_beaten.values())
    if override:
        v = "CLOSED"
    return {"verdict": v, "primary_pass": prim, "n_networks_pass": npass, "perm_matches_ubm": perm_matches,
            "null_p_M3_a_minus_c": null_p, "null_not_beaten": null_not_beaten, "override_to_closed": override}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--nnull", type=int, default=200); ap.add_argument("--nboot", type=int, default=2000)
    ap.add_argument("--tag", default="main"); ap.add_argument("--dryrun", action="store_true")
    ap.add_argument("--nets", default="NC,SC")
    ap.add_argument("--quick", action="store_true", help="dry-run only: skip leak and sensitivity fits")
    args = ap.parse_args()
    tag = args.tag + ("_DRYRUN" if args.dryrun else "")
    out = f"{ROOT}/results/{tag}"
    os.makedirs(f"{ROOT}/results", exist_ok=True)
    res = {}
    for net in args.nets.split(","):
        r = run_net(net, args, out)
        if r is not None:
            res[net] = r
    rows = sum([r["rows"] for r in res.values()], [])
    T = sum([r["tests"] for r in res.values()], [])
    strat = sum([r["strat"] for r in res.values()], [])
    if "NC" in res and "SC" in res:
        tr_rows, tr_T = transfer(res["NC"], res["SC"], args.nboot, out)
        rows += tr_rows; T += tr_T
        tr_rows, tr_T = transfer_sc_nc(res["NC"], res["SC"], args.nboot)
        rows += tr_rows; T += tr_T
    pd.DataFrame(rows).to_csv(f"{out}_metrics.csv", index=False)
    pd.DataFrame(T).to_csv(f"{out}_tests.csv", index=False)
    pd.DataFrame(strat).to_csv(f"{out}_strata.csv", index=False)
    summ = {n: r["S"] for n, r in res.items()}
    if "NC" in res and "SC" in res:
        summ["verdict_rule"] = verdict(T)
    with open(f"{out}_summary.json", "w") as fh:
        json.dump(summ, fh, indent=1, default=float)
    print(pd.DataFrame(T)[["net", "test", "point", "ci_lo", "ci_hi", "n"]].to_string())
    print(json.dumps(summ.get("verdict_rule"), indent=1))


if __name__ == "__main__":
    main()
