"""Part B2: battery #30 A/B. Processor variants V0-V6 (+ H-cat harness swap) for UBM; PERM0-2 under V0 and V6.
Original windows, splits, probe (GroupRidgeCV), metrics (Spearman) and bootstrap clusters.
usage: battery_ab.py embed VARIANT   -> DATA_DIR/data/bab/emb_VARIANT.npz  (fresh process per variant)
       battery_ab.py analyse OUTDIR"""
import sys, os, glob, json, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
BC = "DATA_DIR/past/batt/idea30-battery-soh/code"
WIN, CACHE = "DATA_DIR/data/win", "DATA_DIR/data/bab"
os.makedirs(CACHE, exist_ok=True)
VARS = ["V0", "V1", "V2", "V3", "V4", "V5", "V6", "Hcat"]


def load_curves(lab):
    C, soh, cyc, dur, cell = [], [], [], [], []
    for f in sorted(glob.glob(os.path.join(WIN, f"{lab}_*.npz"))):
        d = np.load(f, allow_pickle=False); ok = d["ok_main"]
        C.append(d["curve_main"][ok]); soh.append(d["soh"][ok]); cyc.append(d["cycle"][ok]); dur.append(d["dur"][ok])
        cell += [str(d["cell"])] * int(ok.sum())
    return dict(C=np.concatenate(C), soh=np.concatenate(soh), cycle=np.concatenate(cyc), dur=np.concatenate(dur), cell=np.array(cell))


def upsample(C):
    sys.path.insert(0, BC); import embed as E
    return np.stack([E.to_signal(c)[E.PAD:E.PAD + E.WIN] for c in C])[:, None, :]   # (N,1,1600) unpadded


def _work(args):
    W, var, fixed = args
    import proc_lib as P
    cfg = dict(P.VARIANTS[var])
    return P.process_isolated(W, 200.0, cfg, pad_s=16.0, fixed=fixed)


def embed_variant(var):
    import proc_lib as P, torch
    from multiprocessing import Pool
    torch.set_num_threads(int(os.environ.get("NT", "2")))
    labs = {lab: load_curves(lab) for lab in ("hust", "aalborgc2")}
    Ws = {lab: upsample(d["C"]) for lab, d in labs.items()}
    fixed = None
    if var in ("V4", "V6"):   # dataset-level constants from the training lab (HUST) input, applied to both labs
        cfg = P.VARIANTS[var]; fixed = P.fixed_stats(np.concatenate(list(Ws["hust"][::5]), -1), 200.0, cfg)
    out = {}
    for lab, W in Ws.items():
        t0 = time.time()
        if var == "Hcat":
            X = P.process_concat(W, 200.0, {}, chunk=300, seed=7)
        else:
            parts = np.array_split(np.arange(len(W)), 16)
            with Pool(int(os.environ.get("NP", "2"))) as pool:
                Xs = pool.map(_work, [(W[i], var, fixed) for i in parts])
            X = np.concatenate(Xs)
        print(var, lab, "processed", X.shape, round(time.time() - t0), "s", flush=True)
        out[f"{lab}_UBM"] = P.embed(X, ["Cz"], None, batch=256, stats="mean")
        if var in ("V0", "V6", "V4"):
            for s in (0, 1, 2):
                out[f"{lab}_PERM{s}"] = P.embed(X, ["Cz"], s, batch=256, stats="mean")
        if var == "V0":
            sys.path.insert(0, BC); import embed as E
            d = labs[lab]; qgrid = np.linspace(0.10, 0.60, d["C"].shape[1])
            out[f"{lab}_HAND"] = E.hand_features(X, d["C"], qgrid, d["dur"])
        out[f"{lab}_xstd"] = X.std(-1)[:, 0]; out[f"{lab}_clampfrac"] = (np.abs(X) >= 19.99).mean((1, 2))
        print(var, lab, "embedded", round(time.time() - t0), "s", flush=True)
    tmp = f"{CACHE}/emb_{var}.tmp.npz"; np.savez(tmp, **out); os.replace(tmp, f"{CACHE}/emb_{var}.npz")


def analyse(outdir):
    sys.argv = ["x", "/nonexistent", outdir]
    sys.path.insert(0, BC); import analysis as A
    os.makedirs(outdir, exist_ok=True)
    H, Al = load_curves("hust"), load_curves("aalborgc2")
    y, cells = H["soh"], H["cell"]; ya = Al["soh"]
    ac = np.array([f"{c}_{int(r) // 6}" for c, r in zip(Al["cell"], Al["cycle"])])
    folds = A.outer_folds(cells)
    E = {v: dict(np.load(f"{CACHE}/emb_{v}.npz")) for v in VARS if os.path.exists(f"{CACHE}/emb_{v}.npz")}
    if all(os.path.exists(f"{CACHE}/off/{lab}_main.npz") for lab in ("hust", "aalborgc2")):   # D2: official-processor baseline
        E["V0off"] = {}
        for lab in ("hust", "aalborgc2"):
            z = np.load(f"{CACHE}/off/{lab}_main.npz")
            assert np.allclose(z["soh"], (H if lab == "hust" else Al)["soh"])
            for k in ("UBM", "PERM0", "PERM1", "PERM2", "HAND"): E["V0off"][f"{lab}_{k}"] = z[k]
            E["V0off"][f"{lab}_clampfrac"] = np.zeros(len(z["soh"]))

    def within(X):
        p = np.zeros(len(y))
        for m in folds:
            p[m], _ = A.GroupRidgeCV(X[~m], cells[~m]).fit_predict(y[~m], X[m])
        return p

    def cross(X, Xt):
        return A.GroupRidgeCV(X, cells).fit_predict(y, Xt)[0]

    preds = {}
    for v, e in E.items():
        for rep in [k[5:] for k in e if k.startswith("hust_") and k[5:] in ("UBM", "PERM0", "PERM1", "PERM2", "HAND")]:
            preds[(v, rep, "within")] = within(e[f"hust_{rep}"])
            preds[(v, rep, "cross")] = cross(e[f"hust_{rep}"], e[f"aalborgc2_{rep}"])
            print(v, rep, round(A.rho(y, preds[(v, rep, 'within')]), 4), round(A.rho(ya, preds[(v, rep, 'cross')]), 4), flush=True)
    for rep, X, Xt in [("LINRAW", H["C"], Al["C"]), ("DUR", H["dur"][:, None], Al["dur"][:, None])]:
        preds[("-", rep, "within")] = within(X); preds[("-", rep, "cross")] = cross(X, Xt)

    R = {"rho": {}, "vs_V0": {}, "comparisons": {}, "clamp_frac": {}, "notes": []}
    for (v, rep, sp), p in preds.items():
        R["rho"][f"{v}|{rep}|{sp}"] = A.rho(y if sp == "within" else ya, p)
    for v in E:
        R["clamp_frac"][v] = {"hust": float(E[v]["hust_clampfrac"].mean()), "aalborg": float(E[v]["aalborgc2_clampfrac"].mean())}

    def two_sided(y_, pa, pb, cl, seed=0):
        b = A.boot_diff(y_, pa, pb, cl, n=2000, seed=seed)
        rng = np.random.default_rng(seed); uc = np.unique(cl); idx = {c: np.where(cl == c)[0] for c in uc}; d = []
        for _ in range(2000):
            ii = np.concatenate([idx[c] for c in rng.choice(uc, len(uc), replace=True)]); d.append(A.rho(y_[ii], pa[ii]) - A.rho(y_[ii], pb[ii]))
        d = np.array(d); b["p_two_sided"] = float(min(1.0, 2 * min((d <= 0).mean(), (d >= 0).mean()))); return b

    fam = {}
    for v in [v for v in E if v != "V0"]:
        fam[f"HUST_within_UBM_{v}-V0"] = two_sided(y, preds[(v, "UBM", "within")], preds[("V0", "UBM", "within")], cells)
        fam[f"Aalborg_cross_UBM_{v}-V0"] = two_sided(ya, preds[(v, "UBM", "cross")], preds[("V0", "UBM", "cross")], ac)
    R["vs_V0"] = fam

    # pre-registered comparisons of the original run under each variant (PERM/HAND fixed at V0 except V6 PERM)
    for v in E:
        pw = lambda rep: preds.get((v, rep, "within"), preds.get(("V0", rep, "within")))
        pc = lambda rep: preds.get((v, rep, "cross"), preds.get(("V0", rep, "cross")))
        bpw = max(("PERM0", "PERM1", "PERM2"), key=lambda k: A.rho(y, pw(k)))
        bpc = max(("PERM0", "PERM1", "PERM2"), key=lambda k: A.rho(ya, pc(k)))
        t = {"H1_within_UBM_gt_bestPERM": A.boot_diff(y, pw("UBM"), pw(bpw), cells) | {"vs": bpw, "perm_from": v if (v, bpw, "within") in preds else "V0"},
             "H2_within_UBM_gt_HAND": A.boot_diff(y, pw("UBM"), preds[("V0", "HAND", "within")], cells),
             "H3_cross_UBM_gt_bestPERM": A.boot_diff(ya, pc("UBM"), pc(bpc), ac) | {"vs": bpc},
             "H4_cross_UBM_gt_HAND": A.boot_diff(ya, pc("UBM"), preds[("V0", "HAND", "cross")], ac)}
        adj = A.holm([x["p_one_sided"] for x in t.values()])
        for (k, x), a in zip(t.items(), adj): x["p_holm_within_run"] = float(a)
        R["comparisons"][v] = t
    json.dump(R, open(f"{outdir}/battery_ab.json.tmp", "w"), indent=1, default=float); os.replace(f"{outdir}/battery_ab.json.tmp", f"{outdir}/battery_ab.json")
    np.savez(f"{outdir}/battery_predictions.npz", **{"|".join(k): p for k, p in preds.items()})
    print(json.dumps(R["rho"], indent=0))


if __name__ == "__main__":
    if sys.argv[1] == "embed": embed_variant(sys.argv[2])
    else: analyse(sys.argv[2])
