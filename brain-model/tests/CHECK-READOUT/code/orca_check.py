"""CHECK on W2 4 (orca ecotypes). usage:
  orca_check.py proc                 -> processor inputs (same label-blind order / 300-window recordings as embed.py)
  orca_check.py tokens ENC           -> tokens (small, small_perm7, base, base_perm7)
  orca_check.py lopo ARM RO          -> leave-one-provider-out P for ARM (ENC or hand / hand_full) and readout a-d
  orca_check.py summary"""
import sys, os, glob, json, numpy as np, pandas as pd
sys.path.insert(0, "DATA_DIR/orca/code"); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("ORCA_DATA", "DATA_DIR/data/orca"); os.environ.setdefault("ORCA_RES", "DATA_DIR/orca/results")
import orca_common as oc, ubmtok, readouts as R
import analysis as A   # original W2 4 analysis (lopo, cells_of, cell_aucs, boot_sites, fold_transform, CGRID)
D = "DATA_DIR/data/orca"; OUT = "DATA_DIR/data/check/orca"; RES = "DATA_DIR/check/results/orca"
os.makedirs(OUT, exist_ok=True); os.makedirs(RES, exist_ok=True)
files = sorted(glob.glob(f"{D}/feat/dclde_[0-9][0-9][0-9].npz"))

def table():
    s = pd.read_csv("DATA_DIR/orca/results/dclde_sample.csv")
    uid = np.concatenate([np.load(f, allow_pickle=True)["uid"] for f in files])
    s = s.set_index("uid").loc[uid].reset_index()
    return s, np.searchsorted(A.CLASSES, s.eco.values)

cmd = sys.argv[1]
if cmd == "proc":
    W = np.concatenate([np.load(f, allow_pickle=True)["win"] for f in files])
    order = np.random.default_rng(7).permutation(len(W)); n = len(W); bounds = list(range(0, n, 300))
    if len(bounds) > 1 and n - bounds[-1] < 20: bounds = bounds[:-1]
    bounds.append(n); xs, ps = [], []
    for a, b in zip(bounds[:-1], bounds[1:]):
        o = oc.process_windows(W[order[a:b]]); xs.append(o["x"].numpy()); ps.append(o["channel_positions"].numpy())
    Xo, Po = np.concatenate(xs), np.concatenate(ps); X = np.empty_like(Xo); P = np.empty_like(Po); X[order] = Xo; P[order] = Po
    ubmtok.atomic_savez(f"{OUT}/proc.npz", x=X, pos=P); print("proc", X.shape, flush=True)
elif cmd == "tokens":
    enc = sys.argv[2]; z = np.load(f"{OUT}/proc.npz")
    size = enc.split("_")[0]; perm = int(enc.split("perm")[1]) if "perm" in enc else None
    T = ubmtok.tokens_to_memmap(z["x"], z["pos"], f"{OUT}/tok_{enc}.npy", size, perm, batch=64); print(enc, T.shape, flush=True)
elif cmd == "lopo":
    arm, ro = sys.argv[2], sys.argv[3]; s, y = table(); prov = s.prov.values
    if arm.startswith("hand"):
        H = np.concatenate([np.load(f, allow_pickle=True)["hand"] for f in files]); X = H; pca = arm == "hand"
    else:
        T = np.load(f"{OUT}/tok_{arm}.npy", mmap_mode="r"); pl = ubmtok.pooled(T, 16)
        X = np.hstack([pl["mean"], pl["std"]]) if ro == "a" else np.hstack([pl["mean"], pl["std"], pl["max"]]); pca = True
    if ro in "ab":
        P, chosen = A.lopo(X, y, prov, pca=pca)
    else:
        P = np.zeros((len(y), 3)); chosen = []
        for pv in np.unique(prov):
            te = np.where(prov == pv)[0]; tr = np.where(prov != pv)[0]
            if ro == "d":
                f = R.fit_hgb(X[tr], y[tr]); P[te] = f(X[te])
            else:
                f = R.fit_attn(T, y, tr); P[te] = f(te)
            print(arm, ro, "fold", pv, flush=True)
    np.savez(f"{RES}/pred_{arm}_{ro}.npz", P=P, C=np.array(chosen, dtype=float))
    cells = A.cells_of(s.site.values, y)
    print(arm, ro, "primary", round(float(np.nanmean(A.cell_aucs(P, y, s.site.values, cells))), 4), "C", chosen, flush=True)
elif cmd == "summary":
    s, y = table(); site = s.site.values; cells = A.cells_of(site, y)
    preds = {os.path.basename(f)[5:-4]: np.load(f)["P"] for f in sorted(glob.glob(f"{RES}/pred_*.npz"))}
    per = {k: A.cell_aucs(P, y, site, cells) for k, P in preds.items()}
    prim = {k: float(np.nanmean(v)) for k, v in per.items()}
    hb = "hand_a" if prim["hand_a"] >= prim["hand_full_a"] else "hand_full_a"
    B = A.boot_sites(per, cells)
    def diff(a, b):
        d = B[a] - B[b]
        return {"diff": prim[a] - prim[b], "ci": [float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))], "p_one_sided": float((d <= 0).mean())}
    out = {"n_clips": int(len(y)), "n_cells": len(cells), "primary": prim, "HAND_best": hb,
           "ci": {k: [float(np.percentile(B[k], 2.5)), float(np.percentile(B[k], 97.5))] for k in per}, "H2_vs_HANDbest": {}, "H1_vs_PERM_same_readout": {}}
    for k in per:
        if k.startswith("hand"): continue
        out["H2_vs_HANDbest"][k] = diff(k, hb)
        enc, ro = k.rsplit("_", 1); pk = (enc.split("_")[0] + "_perm7_" + ro)
        if "perm" not in enc and pk in per: out["H1_vs_PERM_same_readout"][k] = diff(k, pk)
    if "hand_d" in per: out["handd_vs_HANDbest"] = diff("hand_d", hb)
    pd.DataFrame(per, index=[f"{c[0]}|{c[1]}v{c[2]}" for c in cells]).to_csv(f"{RES}/per_cell.csv")
    json.dump(out, open(f"{RES}/summary.json", "w"), indent=1, default=float); print(json.dumps(out["primary"], indent=1))
