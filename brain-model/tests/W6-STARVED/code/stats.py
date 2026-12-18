"""stats.py -> results/summary.json, results/tables.md, results/curves_long.csv
Reads OUT/<lab>_curves_<probe>.npz, OUT/<lab>_null_<probe>.npy, OUT/probe_decision.json, OUT/<lab>_meta.json."""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from analyze import kappa, NS  # noqa: E402
OUT = os.environ.get("W6_OUT", "DATA_DIR/w6/out")
RES = os.environ.get("W6_RES", "DATA_DIR/w6_label_starved/results")
LABS = os.environ.get("LABS", "hmc,ds003768,ds003574").split(",")
NB = 2000
os.makedirs(RES, exist_ok=True)
SMALL = [0, 1, 2]  # indices of N 1, 3, 5


def f1s(C):
    tp = np.diagonal(C, axis1=-2, axis2=-1).astype(float)
    pr = tp / np.maximum(C.sum(-2), 1); rc = tp / np.maximum(C.sum(-1), 1)
    return 2 * pr * rc / np.maximum(pr + rc, 1e-12), rc


def load_curves(lab, probe):
    d = np.load(f"{OUT}/{lab}_curves_{probe}.npz")
    return d["C"], list(d["arms"])


def boot_weights(n_persons, seed):
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, n_persons, (NB, n_persons))
    W = np.zeros((NB, n_persons))
    for b in range(NB):
        np.add.at(W[b], idx[b], 1)
    return W


def kappas_w(Carm, W=None):
    """Carm (N, D, P, K, K) -> kappa (N, D) or with weights W (B, P) -> (B, N, D)."""
    if W is None:
        return kappa(Carm.sum(2))
    Cw = np.einsum("bp,ndpij->bndij", W, Carm)
    return kappa(Cw)


def contrast(C, arms, a, b, W, ns=SMALL):
    ka, kb = kappas_w(C[arms.index(a)]), kappas_w(C[arms.index(b)])
    d = (ka - kb)[ns].mean()
    kaw, kbw = kappas_w(C[arms.index(a)], W), kappas_w(C[arms.index(b)], W)
    bd = np.nanmean((kaw - kbw)[:, ns], axis=(1, 2))
    return dict(delta=float(d), ci=[float(np.nanpercentile(bd, 2.5)), float(np.nanpercentile(bd, 97.5))],
                p_one_sided=float((np.sum(bd <= 0) + 1) / (len(bd) + 1)),
                by_N={int(NS[j]): float((ka - kb)[j].mean()) for j in range(len(NS))})


def holm(ps):
    ps = np.asarray(ps, float); o = np.argsort(ps); m = len(ps); adj = np.empty(m); run = 0
    for r, i in enumerate(o):
        run = max(run, (m - r) * ps[i]); adj[i] = min(1.0, run)
    return adj.tolist()


def main():
    dec = json.load(open(f"{OUT}/probe_decision.json"))
    prim = dec["primary_probe"]
    S = dict(primary_probe=prim, probe_decision={k: dec[k]["mean"] for k in ["LR", "LGBM"]}, labs={})
    rows = []
    for lab in LABS:
        meta = json.load(open(f"{OUT}/{lab}_meta.json"))
        L = dict(meta={k: meta[k] for k in ["n_rec", "n_persons", "tests", "classes", "class_counts", "n_test_epochs",
                                           "n_unscored", "redraw_skips"]})
        for probe in ["LR", "LGBM"]:
            if not os.path.exists(f"{OUT}/{lab}_curves_{probe}.npz"):
                continue
            C, arms = load_curves(lab, probe)
            W = boot_weights(C.shape[3], seed=7)
            K = C.shape[-1]
            # learning-curve table: kappa mean over draws per arm x N
            curve = {}
            for a, arm in enumerate(arms):
                k = kappas_w(C[a])
                curve[arm] = {int(NS[j]): float(k[j].mean()) for j in range(len(NS))}
                f1, rc = f1s(C[a].sum(2))          # (N, D, K)
                for j in range(len(NS)):
                    rows.append(dict(lab=lab, probe=probe, arm=arm, N=int(NS[j]), kappa=float(k[j].mean()),
                                     kappa_sd=float(k[j].std()), macroF1=float(f1[j].mean()),
                                     **{f"F1_c{c}": float(f1[j, :, i].mean()) for i, c in enumerate(meta["classes"])},
                                     **{f"recall_c{c}": float(rc[j, :, i].mean()) for i, c in enumerate(meta["classes"])}))
            P = dict(curve=curve)
            def con(a, b):
                return contrast(C, arms, a, b, W) if a in arms and b in arms else None
            P["primary"] = con("UBMz-b+HANDz", "HANDz")
            P["perm_check"] = con("UBMz-b+HANDz", "PERMz-b+HANDz")
            P["K1_perm_gain"] = con("PERMz-b+HANDz", "HANDz")
            P["K2_rp_gain"] = con("RPz+HANDz", "HANDz")
            P["K4_time_gain"] = con("TIMEz+HANDz", "HANDz")
            P["K5_montage"] = con("UBMz-b+HANDz+EXGz", "HANDz+EXGz")
            P["EXG_gain"] = con("HANDz+EXGz", "HANDz")
            P["S5_small"] = con("UBMz-s+HANDz", "HANDz")
            P["S6_z_helps_ubm_b"] = con("UBMz-b", "UBM-b")
            P["S6_z_helps_ubm_s"] = con("UBMz-s", "UBM-s")
            P["S7_handz_vs_hand"] = con("HANDz", "HAND")
            P["UBMz_b_vs_PERMz_b_alone"] = con("UBMz-b", "PERMz-b")
            P["UBMz_b_alone_vs_HANDz"] = con("UBMz-b", "HANDz")
            # per-class F1 gain (K3) and N1 recall (S2), N 1-3-5
            if "UBMz-b+HANDz" in arms:
                fa, ra = f1s(C[arms.index("UBMz-b+HANDz")].sum(2)); fb, rb = f1s(C[arms.index("HANDz")].sum(2))
                g = (fa - fb)[SMALL].mean((0, 1))
                P["perclass_F1_gain"] = {int(c): float(g[i]) for i, c in enumerate(meta["classes"])}
                pos = np.clip(g, 0, None)
                P["K3_max_stage_share"] = float(pos.max() / pos.sum()) if pos.sum() > 0 else None
                if 1 in meta["classes"]:
                    i1 = meta["classes"].index(1)
                    P["S2_N1_recall_gain"] = {int(NS[j]): float((ra - rb)[j, :, i1].mean()) for j in range(len(NS))}
                d = (kappas_w(C[arms.index("UBMz-b+HANDz")]) - kappas_w(C[arms.index("HANDz")])).mean(1)
                P["S1_catchup_N"] = next((int(NS[j]) for j in range(len(NS)) if d[j] < 0.01), None)
            import glob as _g
            nfs = _g.glob(f"{OUT}/{lab}_null_{probe}.npy") + _g.glob(f"{OUT}/{lab}_null_{probe}_s*of*.npy")
            if nfs and P["primary"]:
                nd = np.concatenate([np.load(f) for f in nfs])
                P["null"] = dict(reps=int(len(nd)), mean=float(nd.mean()), sd=float(nd.std()), q95=float(np.percentile(nd, 95)),
                                 p=float((1 + np.sum(nd >= P["primary"]["delta"])) / (1 + len(nd))))
            L[probe] = P
        S["labs"][lab] = L
    # primary family: Holm over labs with the primary probe
    labs_ok = [l for l in LABS if prim in S["labs"][l]]
    adj = holm([S["labs"][l][prim]["primary"]["p_one_sided"] for l in labs_ok])
    passes = {}
    for l, a in zip(labs_ok, adj):
        P = S["labs"][l][prim]; P["primary"]["holm_p"] = a
        crit = dict(a_delta=P["primary"]["delta"] >= 0.02, b_holm=a < 0.05,
                    c_null=bool(P.get("null") and P["null"]["p"] < 0.05),
                    d_perm=P["perm_check"]["delta"] > 0 and P["perm_check"]["p_one_sided"] < 0.05)
        P["criteria"] = crit; passes[l] = all(crit.values())
        g = P["primary"]["delta"]
        P["kills"] = dict(K1=P["K1_perm_gain"]["delta"] >= g - 0.01,
                          K2=(P["K2_rp_gain"] or {"delta": -9})["delta"] >= 0.5 * g,
                          K4=(P["K4_time_gain"] or {"delta": -9})["delta"] >= 0.5 * g,
                          K3_stage=bool(P.get("K3_max_stage_share") and P["K3_max_stage_share"] >= 0.7),
                          K5=(P["K5_montage"] or {"delta": 9})["delta"] < 0.01)
    S["passes"] = passes
    S["H1_supported"] = sum(passes.values()) >= 2
    json.dump(S, open(f"{RES}/summary.json", "w"), indent=1)
    import csv
    with open(f"{RES}/curves_long.csv", "w", newline="") as fh:
        keys = sorted({k for r in rows for k in r}, key=lambda k: (k not in ("lab", "probe", "arm", "N"), k))
        w = csv.DictWriter(fh, keys); w.writeheader(); [w.writerow(r) for r in rows]
    print(json.dumps(dict(primary_probe=prim, passes=passes, H1=S["H1_supported"],
                          primary={l: S["labs"][l][prim]["primary"] for l in labs_ok}), indent=1))


if __name__ == "__main__":
    main()
