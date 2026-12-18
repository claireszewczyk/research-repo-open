"""Parts B1 + C1/C2: orca W2 #4 A/B and leak checks under processor variants.
usage: orca_ab.py embed VARIANT       -> DATA_DIR/data/oab/{VARIANT}.npz (UBM; PERM7 for V0,V6; generic feats of processed windows)
       orca_ab.py lopo ARM            -> DATA_DIR/data/oab/pred_ARM.npz   (ARM like UBM_V3, PERM7_V0, HAND, UBM+HAND_V0)
       orca_ab.py analyse OUTDIR"""
import sys, os, glob, json, time
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
OC = "DATA_DIR/past/orca/code"; sys.path.insert(0, OC)
FEAT, CACHE = "DATA_DIR/data/ofeat", "DATA_DIR/data/oab"
os.makedirs(CACHE, exist_ok=True)
VARS = ["V0", "V1", "V2", "V3", "V4", "V5", "V6"]
os.environ.setdefault("ORCA_RES", "DATA_DIR/past/orca/results")


def load_windows():
    files = sorted(glob.glob(f"{FEAT}/dclde_[0-9][0-9][0-9].npz"))
    uid = np.concatenate([np.load(f, allow_pickle=True)["uid"] for f in files])
    W = np.concatenate([np.load(f, allow_pickle=True)["win"] for f in files])
    hand = np.concatenate([np.load(f, allow_pickle=True)["hand"] for f in files])
    return uid, W, hand


def embed_variant(var):
    import proc_lib as P, torch
    import orca_common as oc
    torch.set_num_threads(int(os.environ.get("NT", "3")))
    uid, W, _ = load_windows()
    t0 = time.time()
    X = P.process_concat(W.astype(np.float64) * 20e-6, 200.0, P.VARIANTS[var], chunk=300, seed=7)
    print(var, "processed", X.shape, round(time.time() - t0), flush=True)
    out = {"uid": uid, "UBM": P.embed(X, oc.CH, None), "gen": __import__("synth_generic").generic(X),
           "clampfrac": (np.abs(X) >= 19.99).mean((1, 2))}
    if var in ("V0", "V6"):
        out["PERM7"] = P.embed(X, oc.CH, 7)
    if var == "V0":
        out["gen_in"] = __import__("synth_generic").generic(W)
    print(var, "embedded", round(time.time() - t0), flush=True)
    np.savez(f"{CACHE}/{var}.tmp.npz", **out); os.replace(f"{CACHE}/{var}.tmp.npz", f"{CACHE}/{var}.npz")


def load_all():
    import analysis as A
    s = pd.read_csv(f"{os.environ['ORCA_RES']}/dclde_sample.csv")
    uid, _, hand = load_windows()
    s = s.set_index("uid").loc[uid].reset_index()
    y = np.searchsorted(A.CLASSES, s.eco.values)
    feats = {"HAND": hand}
    for v in VARS:
        p = f"{CACHE}/{v}.npz"
        if not os.path.exists(p): continue
        z = np.load(p, allow_pickle=True); assert (z["uid"] == uid).all()
        feats[f"UBM_{v}"] = z["UBM"]; feats[f"GEN_{v}"] = z["gen"]
        feats[f"UBM+HAND_{v}"] = np.hstack([z["UBM"], hand])
        if "PERM7" in z: feats[f"PERM7_{v}"] = z["PERM7"]
        if "gen_in" in z: feats["GEN_in"] = z["gen_in"]
    return s, feats, y


def cmd_lopo(arm):
    import analysis as A
    s, feats, y = load_all()
    P_, C = A.lopo(feats[arm], y, s.prov.values, pca=True)
    np.savez(f"{CACHE}/pred_{arm}.npz", P=P_, C=np.array(C))
    cells = A.cells_of(s.site.values, y)
    print(arm, "primary", round(float(np.nanmean(A.cell_aucs(P_, y, s.site.values, cells))), 4), "C", C, flush=True)


def site_decode(X, y_site, groups, seed=0):
    """K3 protocol: 5-fold GroupKFold over days, StandardScaler->PCA64->LR(C=1). Returns OOF proba."""
    import analysis as A
    from sklearn.linear_model import LogisticRegression
    from sklearn.model_selection import GroupKFold
    K = y_site.max() + 1; Pp = np.zeros((len(y_site), K))
    for tr, te in GroupKFold(5).split(X, y_site, groups):
        a, b = A.fold_transform(X, tr, te, True)
        m = LogisticRegression(C=1, class_weight="balanced", max_iter=3000).fit(a, y_site[tr])
        Pp[np.ix_(te, m.classes_)] = m.predict_proba(b)
    return Pp


def cmd_analyse(outdir):
    import analysis as A
    from sklearn.metrics import balanced_accuracy_score, roc_auc_score
    from sklearn.model_selection import GroupKFold, StratifiedKFold
    os.makedirs(outdir, exist_ok=True)
    s, feats, y = load_all()
    site, prov, group = s.site.values, s.prov.values, s.group.values
    cells = A.cells_of(site, y)
    arms = [a for a in [f"UBM_{v}" for v in VARS] + ["PERM7_V0", "PERM7_V6", "HAND", "UBM+HAND_V0", "UBM+HAND_V6"]
            if os.path.exists(f"{CACHE}/pred_{a}.npz")]
    preds = {a: np.load(f"{CACHE}/pred_{a}.npz")["P"] for a in arms}
    preds["HAND_original_run"] = np.load(f"{os.environ['ORCA_RES']}/pred_HAND.npz")["P"]
    preds["UBM_original_run"] = np.load(f"{os.environ['ORCA_RES']}/pred_UBM.npz")["P"]
    preds["PERM7_original_run"] = np.load(f"{os.environ['ORCA_RES']}/pred_PERM7.npz")["P"]
    per = {a: A.cell_aucs(p, y, site, cells) for a, p in preds.items()}
    R = {"n_clips": int(len(y)), "n_cells": len(cells), "primary": {a: float(np.nanmean(v)) for a, v in per.items()},
         "chosen_C": {a: np.load(f"{CACHE}/pred_{a}.npz")["C"].tolist() for a in arms}}
    B = A.boot_sites(per, cells, n=2000, seed=0)

    def diff(a, b):
        d = B[a] - B[b]; obs = R["primary"][a] - R["primary"][b]
        return {"diff": obs, "ci": [float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))],
                "p_one_sided": float((d <= 0).mean()), "p_two_sided": float(min(1, 2 * min((d <= 0).mean(), (d >= 0).mean())))}
    R["ci"] = {a: [float(np.percentile(B[a], 2.5)), float(np.percentile(B[a], 97.5))] for a in per}
    R["vs_V0"] = {f"UBM_{v}-UBM_V0": diff(f"UBM_{v}", "UBM_V0") for v in VARS[1:] if f"UBM_{v}" in per}
    R["prereg_comparisons"] = {}
    for v in VARS:
        if f"UBM_{v}" not in per: continue
        pv = f"PERM7_{v}" if f"PERM7_{v}" in per else "PERM7_V0"
        c = {"H1_UBM-PERM7": diff(f"UBM_{v}", pv) | {"perm_arm": pv}, "H2_UBM-HAND": diff(f"UBM_{v}", "HAND")}
        if f"UBM+HAND_{v}" in per: c["H3_UBM+HAND-HAND"] = diff(f"UBM+HAND_{v}", "HAND")
        R["prereg_comparisons"][v] = c
    R["clamp_frac"] = {v: float(np.load(f"{CACHE}/{v}.npz")["clampfrac"].mean()) for v in VARS if os.path.exists(f"{CACHE}/{v}.npz")}

    # ---------------- C1 site decoding within TKW (K3 protocol)
    t = y == np.searchsorted(A.CLASSES, "T")
    ok = [si for si in np.unique(site[t]) if (t & (site == si)).sum() >= 30 and len(np.unique(group[t & (site == si)])) >= 3]
    m = t & np.isin(site, ok); ys = pd.factorize(site[m])[0]; gm = group[m]
    reps = ["GEN_in"] + [f"GEN_{v}" for v in VARS] + [f"UBM_{v}" for v in VARS] + ["PERM7_V0", "PERM7_V6", "HAND"]
    reps = [r for r in reps if r in feats]
    C1 = {"n_sites": len(ok), "n_clips": int(m.sum()), "chance": 1 / len(ok), "sites": ok}
    oof = {}
    for r in reps:
        Pp = site_decode(feats[r][m], ys, gm); oof[r] = Pp
        C1[r] = {"bal_acc": float(balanced_accuracy_score(ys, Pp.argmax(1))),
                 "macro_auc": float(roc_auc_score(ys, Pp, multi_class="ovr", labels=np.arange(len(ok))))}
    # bootstrap over day-groups for UBM_v - UBM_V0 balanced accuracy
    rng = np.random.default_rng(0); ug = np.unique(gm); gidx = {g: np.where(gm == g)[0] for g in ug}
    boots = {r: [] for r in reps}
    for _ in range(2000):
        ii = np.concatenate([gidx[g] for g in rng.choice(ug, len(ug), replace=True)])
        for r in reps: boots[r].append(balanced_accuracy_score(ys[ii], oof[r][ii].argmax(1)))
    boots = {r: np.array(v) for r, v in boots.items()}
    C1["UBM_v_minus_V0"] = {}
    for v in VARS[1:]:
        if f"UBM_{v}" not in boots: continue
        d = boots[f"UBM_{v}"] - boots["UBM_V0"]
        C1["UBM_v_minus_V0"][v] = {"diff": C1[f"UBM_{v}"]["bal_acc"] - C1["UBM_V0"]["bal_acc"],
                                   "ci": [float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))],
                                   "p_two_sided": float(min(1, 2 * min((d <= 0).mean(), (d >= 0).mean())))}
    C1["ci"] = {r: [float(np.percentile(boots[r], 2.5)), float(np.percentile(boots[r], 97.5))] for r in reps}
    R["C1_site_decode_TKW"] = C1

    # ---------------- C2 sample-rate residue within mixed-rate sites (K7 protocol), pooled over estimable sites
    C2 = {"sites": {}}; pooled = {r: ([], [], []) for r in reps}
    for si in np.unique(site):
        mm = site == si
        if len(np.unique(s.sample_rate[mm])) < 2: continue
        ysr = pd.factorize(s.sample_rate.values[mm])[0]
        if np.bincount(ysr).min() < 10 or ysr.max() > 1: continue
        ng = len(np.unique(group[mm])); row = {"n": int(mm.sum()), "split": "day-grouped" if ng >= 3 else "stratified"}
        for r in reps:
            X = feats[r][mm]; Pp = np.full(mm.sum(), np.nan)
            spl = GroupKFold(min(5, ng)).split(X, ysr, group[mm]) if ng >= 3 else StratifiedKFold(5, shuffle=True, random_state=0).split(X, ysr)
            from sklearn.linear_model import LogisticRegression
            for tr, te in spl:
                if len(np.unique(ysr[tr])) < 2: continue
                a, b = A.fold_transform(X, tr, te, True)
                mdl = LogisticRegression(C=1, class_weight="balanced", max_iter=3000).fit(a, ysr[tr]); Pp[te] = mdl.predict_proba(b)[:, 1]
            ev = np.isfinite(Pp)
            row[r] = float(roc_auc_score(ysr[ev], Pp[ev])) if len(np.unique(ysr[ev])) == 2 else None
            if row[r] is not None:
                pooled[r][0].append(ysr[ev]); pooled[r][1].append(Pp[ev]); pooled[r][2].append(group[mm][ev])
        C2["sites"][si] = row
    # pooled AUC = mean of per-site AUCs; bootstrap over day-groups within sites
    def site_mean(r, idx_by_site):
        vals = []
        for (yy, pp, gg), ii in zip(zip(*pooled[r]), idx_by_site):
            yi, pi = yy[ii], pp[ii]
            if 0 < yi.sum() < len(yi): vals.append(roc_auc_score(yi, pi))
        return float(np.mean(vals)) if vals else np.nan
    base_idx = [np.arange(len(yy)) for yy in pooled["UBM_V0"][0]] if pooled.get("UBM_V0") and pooled["UBM_V0"][0] else []
    C2["pooled_mean_auc"] = {r: site_mean(r, [np.arange(len(yy)) for yy in pooled[r][0]]) for r in reps if pooled[r][0]}
    rng = np.random.default_rng(1); C2["UBM_v_minus_V0"] = {}
    if base_idx:
        bs = {r: [] for r in reps if pooled[r][0]}
        for _ in range(1000):
            idx = []
            for yy, pp, gg in zip(*pooled["UBM_V0"]):
                ug = np.unique(gg); pick = rng.choice(ug, len(ug), replace=True)
                idx.append(np.concatenate([np.where(gg == g)[0] for g in pick]))
            for r in bs: bs[r].append(site_mean(r, idx))
        for v in VARS[1:]:
            if f"UBM_{v}" not in bs: continue
            d = np.array(bs[f"UBM_{v}"]) - np.array(bs["UBM_V0"])
            C2["UBM_v_minus_V0"][v] = {"diff": C2["pooled_mean_auc"][f"UBM_{v}"] - C2["pooled_mean_auc"]["UBM_V0"],
                                       "ci": [float(np.nanpercentile(d, 2.5)), float(np.nanpercentile(d, 97.5))],
                                       "p_two_sided": float(min(1, 2 * min(np.nanmean(d <= 0), np.nanmean(d >= 0))))}
        C2["ci"] = {r: [float(np.nanpercentile(v, 2.5)), float(np.nanpercentile(v, 97.5))] for r, v in bs.items()}
    R["C2_sample_rate"] = C2
    json.dump(R, open(f"{outdir}/orca_ab.json.tmp", "w"), indent=1, default=float); os.replace(f"{outdir}/orca_ab.json.tmp", f"{outdir}/orca_ab.json")
    pd.DataFrame({a: per[a] for a in per}, index=[f"{c[0]}|{c[1]}v{c[2]}" for c in cells]).to_csv(f"{outdir}/orca_primary_per_cell.csv")
    print(json.dumps({k: R[k] for k in ["primary", "vs_V0"]}, indent=1, default=float))


if __name__ == "__main__":
    c = sys.argv[1]
    if c == "embed": embed_variant(sys.argv[2])
    elif c == "lopo": cmd_lopo(sys.argv[2])
    else: cmd_analyse(sys.argv[2])
