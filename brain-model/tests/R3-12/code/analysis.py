"""R3-12 analysis: ridge models on HAND / UBM / PERM features, station x day blocked CV,
NC->SC transfer, kill tests. Writes results/*.csv and results/summary.json.

Usage: python analysis.py [--feat z|3c] [--nnull 200] [--nboot 2000] [--tag main]
"""
import argparse, glob, json, os, time
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ALPHAS = np.logspace(-2, 5, 15)
RNG = np.random.default_rng(0)


# ---------------- data ----------------
def load(net):
    parts = []
    for f in sorted(glob.glob(f"{ROOT}/data_feats/feat_{net}_*.npz")):
        d = np.load(f, allow_pickle=False)
        n = len(d["mag"])
        df = pd.DataFrame({k: d[k] for k in ["event_id", "event_time", "mag", "mag_type", "depth_km",
                                              "station", "instrument", "distance_km", "snr_z", "ncomp", "sel"]})
        df["year_file"] = os.path.basename(f)[5:-4]
        H = d["HAND"]
        for i, c in enumerate(d["hand_cols"]):
            df[str(c)] = H[:, i]
        arrs = {k: d[k] for k in ["UBM_z", "PERM_z", "UBM_zC3", "UBM_3c", "PERM_3c", "UBM_3c_perm", "UBM_3c_allCz"]}
        parts.append((df, arrs))
    if not parts:
        return None, None
    df = pd.concat([p[0] for p in parts], ignore_index=True)
    A = {k: np.concatenate([p[1][k] for p in parts]) for k in parts[0][1]}
    return df, A


def select(df, A, magtype, cap, feat, seed=0):
    keep = (df.mag_type == magtype).values & np.isfinite(df.mag.values)
    hand_ok = np.isfinite(df[["log_tau_c", "log_Pd", "log_peakv", "log_snr", "log_dist", "depth_km"]].values).all(1)
    keep &= hand_ok
    if feat == "3c":
        keep &= (df.ncomp.values == 3)
    else:
        keep &= df.sel.values.astype(bool)
    idx = np.where(keep)[0]
    ev = df.event_id.values[idx]
    uev = np.unique(ev)
    if len(idx) > cap:
        r = np.random.default_rng(seed)
        order = r.permutation(uev)
        cnt = pd.Series(ev).value_counts()
        chosen, tot = [], 0
        for e in order:
            if tot + cnt[e] > cap:
                continue
            chosen.append(e); tot += cnt[e]
            if tot >= cap:
                break
        idx = idx[np.isin(ev, chosen)]
    d = df.iloc[idx].reset_index(drop=True)
    a = {k: v[idx] for k, v in A.items()}
    return d, a


def inst_cov(df):
    return np.column_stack([(df.instrument.isin(["HH", "BH"])).astype(float),
                            (df.instrument == "EL").astype(float)])


HAND_A = ["log_tau_c", "log_Pd", "log_peakv", "log_snr", "log_dist", "depth_km"]


def design(df, a, model, feat):
    ub = a["UBM_z"] if feat == "z" else a["UBM_3c"]
    pm = a["PERM_z"] if feat == "z" else a["PERM_3c"]
    H = df[HAND_A].values.astype(float)
    ld = df[["log_dist"]].values.astype(float)
    I = inst_cov(df)
    if model == "a":
        return np.column_stack([H, I])
    if model == "b":
        return np.column_stack([ub, ld, I])
    if model == "c":
        return np.column_stack([ub, H, I])
    if model == "perm_b":
        return np.column_stack([pm, ld, I])
    if model == "perm_c":
        return np.column_stack([pm, H, I])
    if model.startswith("pos_"):      # position variants: pos_<key>_<b|c>
        key, m = model[4:].rsplit("_", 1)
        u = a[key]
        return np.column_stack([u, ld, I]) if m == "b" else np.column_stack([u, H, I])
    raise ValueError(model)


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
    gkf = GroupKFold(3)
    err = np.zeros(len(ALPHAS))
    for tr, te in gkf.split(X, y, groups):
        Xs, Xt = _std(X[tr], X[te])
        ym = y[tr].mean()
        G = Xs.T @ Xs; b = Xs.T @ (y[tr] - ym)
        evals, evecs = np.linalg.eigh(G)
        bt = evecs.T @ b
        for i, al in enumerate(ALPHAS):
            w = evecs @ (bt / (evals + al))
            err[i] += np.abs(Xt @ w + ym - y[te]).sum()
    return ALPHAS[np.argmin(err)]


def grid_folds(df, seed=0):
    """5x5 station x day grid. Returns list of (train_idx, test_idx)."""
    st = df.station.values
    day = df.event_time.str[:10].values
    sf = np.zeros(len(df), int); dfold = np.zeros(len(df), int)
    for k, (_, te) in enumerate(GroupKFold(5).split(st, groups=st)):
        sf[te] = k
    r = np.random.default_rng(seed)
    ud = np.unique(day); perm = r.permutation(len(ud)); dmap = dict(zip(ud, perm % 5))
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
def ev_index(df):
    codes, uniq = pd.factorize(df.event_id.values)
    return codes, len(uniq)


def boot_delta(err_ref, err_new, df, nboot, rng=None):
    """delta = MAE(ref) - MAE(new), cluster bootstrap over events."""
    rng = rng or np.random.default_rng(1)
    codes, ne = ev_index(df)
    sr = np.bincount(codes, err_ref, ne); sn = np.bincount(codes, err_new, ne); cnt = np.bincount(codes, minlength=ne)
    point = (sr.sum() - sn.sum()) / cnt.sum()
    bs = np.empty(nboot)
    for b in range(nboot):
        w = np.bincount(rng.integers(0, ne, ne), minlength=ne)
        bs[b] = ((w * sr).sum() - (w * sn).sum()) / (w * cnt).sum()
    lo, hi = np.percentile(bs, [2.5, 97.5])
    return point, lo, hi


def metrics(y, p):
    out = {"n": int(len(y)), "MAE": float(np.mean(np.abs(y - p))),
           "R2": float(1 - np.sum((y - p) ** 2) / np.sum((y - y.mean()) ** 2))}
    lab = y >= 3
    out["AUC_M3"] = float(roc_auc_score(lab, p)) if 0 < lab.sum() < len(lab) else np.nan
    out["n_M3"] = int(lab.sum())
    return out


def event_level(df, y, p):
    g = pd.DataFrame({"e": df.event_id.values, "y": y, "p": p}).groupby("e").mean()
    return metrics(g.y.values, g.p.values)


# ---------------- main ----------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--feat", default="z"); ap.add_argument("--nnull", type=int, default=200)
    ap.add_argument("--nboot", type=int, default=2000); ap.add_argument("--tag", default="main")
    ap.add_argument("--nc_type", default="D"); ap.add_argument("--sc_type", default="l")
    ap.add_argument("--dryrun", action="store_true", help="labels scrambled: code check only")
    ap.add_argument("--nc_cap", type=int, default=40000); ap.add_argument("--sc_cap", type=int, default=20000)
    args = ap.parse_args()
    feat, NB = args.feat, args.nboot
    out = f"{ROOT}/results/{args.tag}_{feat}"
    os.makedirs(os.path.dirname(out), exist_ok=True)
    t0 = time.time()
    dfn, An = load("NC"); dfs, As = load("SC")
    nc, an = select(dfn, An, args.nc_type, args.nc_cap, feat)
    sc, asc = (select(dfs, As, args.sc_type, args.sc_cap, feat) if dfs is not None else (None, None))
    if args.dryrun:   # scramble labels so no real metric is seen
        nc["mag"] = np.random.default_rng(99).permutation(nc.mag.values)
        if sc is not None:
            sc["mag"] = np.random.default_rng(98).permutation(sc.mag.values)
        out += "_DRYRUN"
    y = nc.mag.values.astype(float)
    S = {"feat": feat, "n_nc": len(nc), "n_nc_events": int(nc.event_id.nunique()),
         "n_nc_stations": int(nc.station.nunique()),
         "n_sc": 0 if sc is None else len(sc), "n_sc_events": 0 if sc is None else int(sc.event_id.nunique()),
         "nc_years": sorted(nc.year_file.unique().tolist()),
         "sc_years": [] if sc is None else sorted(sc.year_file.unique().tolist()),
         "nc_instruments": nc.instrument.value_counts().to_dict(),
         "sc_instruments": {} if sc is None else sc.instrument.value_counts().to_dict()}
    print(json.dumps(S), flush=True)
    folds = grid_folds(nc)
    preds, alph = {}, {}
    models = ["a", "b", "c", "perm_b", "perm_c"]
    for m in models:
        preds[m], alph[m] = cv_predict(design(nc, an, m, feat), y, nc, folds)
        print(m, metrics(y, preds[m]), f"{time.time() - t0:.0f}s", flush=True)
    rows = []
    for m in models:
        r = {"model": m, "set": "NC_cv", **metrics(y, preds[m])}
        r.update({f"event_{k}": v for k, v in event_level(nc, y, preds[m]).items()})
        rows.append(r)
    E = {m: np.abs(y - preds[m]) for m in models}
    tests = {}
    tests["P1_a_minus_c"] = boot_delta(E["a"], E["c"], nc, NB)
    tests["P3_permb_minus_b"] = boot_delta(E["perm_b"], E["b"], nc, NB)
    tests["permc_minus_c"] = boot_delta(E["perm_c"], E["c"], nc, NB)
    tests["a_minus_b"] = boot_delta(E["a"], E["b"], nc, NB)

    # stratified (distance tercile, magnitude bin) on CV predictions
    strat = []
    dt = pd.qcut(nc.distance_km, 3, labels=["near", "mid", "far"]).astype(str).values
    mb = np.where(y < 2, "M<2", np.where(y < 3, "2<=M<3", "M>=3"))
    for name, lab in (("distance", dt), ("magnitude", mb)):
        for g in pd.unique(lab):
            s = lab == g
            if s.sum() < 20:
                continue
            p_, lo, hi = boot_delta(E["a"][s], E["c"][s], nc[s].reset_index(drop=True), NB)
            strat.append({"stratum": name, "bin": g, "n": int(s.sum()), "n_events": int(nc.event_id[s].nunique()),
                          "MAE_a": E["a"][s].mean(), "MAE_c": E["c"][s].mean(), "MAE_b": E["b"][s].mean(),
                          "delta_a_minus_c": p_, "ci_lo": lo, "ci_hi": hi,
                          "lo_bin": float(nc.distance_km[s].min()) if name == "distance" else float(y[s].min()),
                          "hi_bin": float(nc.distance_km[s].max()) if name == "distance" else float(y[s].max())})

    # K2: snr tertiles, refit within tertile
    st3 = pd.qcut(nc.log_snr, 3, labels=["snr_low", "snr_mid", "snr_high"]).astype(str).values
    for g in ["snr_low", "snr_mid", "snr_high"]:
        s = np.where(st3 == g)[0]
        sub = nc.iloc[s].reset_index(drop=True); asub = {k: v[s] for k, v in an.items()}
        f2 = grid_folds(sub)
        pa, _ = cv_predict(design(sub, asub, "a", feat), y[s], sub, f2)
        pc, _ = cv_predict(design(sub, asub, "c", feat), y[s], sub, f2)
        p_, lo, hi = boot_delta(np.abs(y[s] - pa), np.abs(y[s] - pc), sub, NB)
        strat.append({"stratum": "snr_refit", "bin": g, "n": len(s), "n_events": int(sub.event_id.nunique()),
                      "MAE_a": float(np.abs(y[s] - pa).mean()), "MAE_c": float(np.abs(y[s] - pc).mean()), "MAE_b": np.nan,
                      "delta_a_minus_c": p_, "ci_lo": lo, "ci_hi": hi,
                      "lo_bin": float(sub.snr_z.min()), "hi_bin": float(sub.snr_z.max())})
    print("strata done", f"{time.time() - t0:.0f}s", flush=True)

    # SNR leak: UBM-only -> log snr
    ub = an["UBM_z"] if feat == "z" else an["UBM_3c"]
    ls = nc.log_snr.values
    psnr, _ = cv_predict(ub, ls, nc, folds)
    tests["snr_leak_R2"] = float(1 - np.sum((ls - psnr) ** 2) / np.sum((ls - ls.mean()) ** 2))

    # position checks
    pos = {}
    keys = ["UBM_zC3"] if feat == "z" else ["UBM_3c_perm", "UBM_3c_allCz"]
    for key in keys:
        for m in ("b", "c"):
            pp, _ = cv_predict(design(nc, an, f"pos_{key}_{m}", feat), y, nc, folds)
            mae = float(np.abs(y - pp).mean())
            pos[f"{key}_{m}"] = {"MAE": mae, "MAE_ref": float(E[m].mean()),
                                 "rel_change": (mae - E[m].mean()) / E[m].mean()}
    print("position done", pos, flush=True)

    # shuffled null for model c (alpha fixed per fold from the real fit)
    Xc = design(nc, an, "c", feat)
    codes, ne = ev_index(nc)
    yf = nc.year_file.values
    Ynull = np.empty((len(y), args.nnull))
    ev_mag = pd.Series(y).groupby(codes).first().values
    ev_year = pd.Series(yf).groupby(codes).first().values
    r = np.random.default_rng(42)
    for k in range(args.nnull):
        newm = ev_mag.copy()
        for yy in np.unique(ev_year):
            ii = np.where(ev_year == yy)[0]
            newm[ii] = ev_mag[r.permutation(ii)]
        Ynull[:, k] = newm[codes]
    Pn = np.full_like(Ynull, np.nan)
    for (tr, te), al in zip(folds, alph["c"]):
        Pn[te] = ridge_fit_predict(Xc[tr], Ynull[tr], Xc[te], al)
    null_mae = np.abs(Ynull - Pn).mean(0)
    tests["null_MAE_c_mean"] = float(null_mae.mean()); tests["null_MAE_c_min"] = float(null_mae.min())
    tests["null_rank_p"] = float((np.sum(null_mae <= E["c"].mean()) + 1) / (args.nnull + 1))
    pd.DataFrame({"null_MAE_c": null_mae}).to_csv(f"{out}_null.csv", index=False)
    print("null done", f"{time.time() - t0:.0f}s", flush=True)

    # transfer NC -> SC
    tr_rows = []
    psc = {}
    if sc is not None and len(sc) > 50:
        ys = sc.mag.values.astype(float)
        for m in models:
            Xn = design(nc, an, m, feat); Xs_ = design(sc, asc, m, feat)
            al = choose_alpha(Xn, y, nc.station.values)
            psc[m] = ridge_fit_predict(Xn, y, Xs_, al)
            r_ = {"model": m, "set": "NC->SC", "alpha": al, **metrics(ys, psc[m])}
            r_.update({f"event_{k}": v for k, v in event_level(sc, ys, psc[m]).items()})
            rows.append(r_)
        Es = {m: np.abs(ys - psc[m]) for m in models}
        tests["P2_SC_a_minus_c"] = boot_delta(Es["a"], Es["c"], sc, NB)
        tests["SC_permb_minus_b"] = boot_delta(Es["perm_b"], Es["b"], sc, NB)
        s3 = ys >= 3
        if s3.sum() >= 5:
            tests["SC_M3_a_minus_c"] = boot_delta(Es["a"][s3], Es["c"][s3], sc[s3].reset_index(drop=True), NB)
        pd.DataFrame({"event_id": sc.event_id, "station": sc.station, "mag": ys, "distance_km": sc.distance_km,
                      **{f"pred_{m}": psc[m] for m in models}}).to_csv(f"{out}_pred_SC.csv", index=False)

    # K6 depth (secondary)
    k6 = depth_test(nc, an, feat, folds, NB)

    pd.DataFrame(rows).to_csv(f"{out}_metrics.csv", index=False)
    pd.DataFrame(strat).to_csv(f"{out}_strata.csv", index=False)
    pd.DataFrame({"event_id": nc.event_id, "station": nc.station, "event_time": nc.event_time, "mag": y,
                  "distance_km": nc.distance_km, "snr_z": nc.snr_z, "depth_km": nc.depth_km,
                  **{f"pred_{m}": preds[m] for m in models}}).to_csv(f"{out}_pred_NC.csv", index=False)
    S.update({"tests": tests, "position": pos, "K6_depth": k6,
              "alphas": {m: [float(a_) for a_ in alph[m]] for m in models}, "runtime_s": time.time() - t0})
    with open(f"{out}_summary.json", "w") as fh:
        json.dump(S, fh, indent=1, default=float)
    print(json.dumps({"tests": tests, "position": pos, "K6": k6}, default=float, indent=1))


def depth_test(nc, an, feat, folds, NB):
    from sklearn.linear_model import LogisticRegression
    med = float(np.median(nc.depth_km))
    yb = (nc.depth_km.values >= med).astype(int)
    hcols = ["log_tau_c", "log_Pd", "log_peakv", "log_snr", "log_dist", "log_corner_ratio", "spec_slope"]
    H = np.column_stack([nc[hcols].values.astype(float), inst_cov(nc)])
    ub = an["UBM_z"] if feat == "z" else an["UBM_3c"]
    res = {}
    P = {}
    for name, X in (("HANDnoDepth", H), ("HANDnoDepth+UBM", np.column_stack([H, ub]))):
        p = np.full(len(yb), np.nan)
        for tr, te in folds:
            Xs, Xt = _std(X[tr], X[te])
            best, bc = -1, 1.0
            for C in (0.001, 0.01, 0.1, 1.0):     # inner station split for C
                inner = GroupKFold(3).split(Xs, yb[tr], nc.station.values[tr])
                sc_ = []
                for a_, b_ in inner:
                    if len(np.unique(yb[tr][b_])) < 2:
                        continue
                    m = LogisticRegression(C=C, max_iter=300).fit(Xs[a_], yb[tr][a_])
                    sc_.append(roc_auc_score(yb[tr][b_], m.decision_function(Xs[b_])))
                if np.mean(sc_) > best:
                    best, bc = np.mean(sc_), C
            p[te] = LogisticRegression(C=bc, max_iter=300).fit(Xs, yb[tr]).decision_function(Xt)
        P[name] = p
        res[f"AUC_{name}"] = float(roc_auc_score(yb, p))
    codes, ne = ev_index(nc)
    rng = np.random.default_rng(3); bs = []
    for b in range(min(NB, 500)):
        e = rng.integers(0, ne, ne); w = np.bincount(e, minlength=ne)[codes]
        sel = np.repeat(np.arange(len(yb)), w)
        if len(np.unique(yb[sel])) < 2:
            continue
        bs.append(roc_auc_score(yb[sel], P["HANDnoDepth+UBM"][sel]) - roc_auc_score(yb[sel], P["HANDnoDepth"][sel]))
    res["delta_AUC"] = res["AUC_HANDnoDepth+UBM"] - res["AUC_HANDnoDepth"]
    res["delta_AUC_ci"] = [float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))]
    res["depth_median_km"] = med
    return res


if __name__ == "__main__":
    main()
