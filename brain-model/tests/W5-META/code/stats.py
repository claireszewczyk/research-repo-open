"""stats.py [--dry]: per-lab subject bootstrap, random-effects meta (DL + HKSJ), secondaries with Holm, kills,
concentration, leave-one-lab-out, null p, mechanical verdict, forest plot. Reads results/oof, writes results/*."""
import argparse, glob, json, os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from meta import dl
from sklearn.metrics import cohen_kappa_score, f1_score
from itertools import combinations

LABS = ["BOAS", "ZAN", "SURREY", "HMC", "EESM19"]
STG = ["W", "N1", "N2", "N3", "REM"]
NBOOT, SESOI = 2000, 0.015


def kappa(y, p):
    return cohen_kappa_score(y, p, labels=[0, 1, 2, 3, 4])


def f1s(y, p):
    return f1_score(y, p, labels=[0, 1, 2, 3, 4], average=None, zero_division=0)


def load(oof, lab, arm):
    f = f"{oof}/{lab}_{arm}.npz"
    if not os.path.exists(f):
        return None
    d = np.load(f); return d["y"], d["P"].argmax(1), d["person"]


def boot_contrast(y, pa, pb, person, fn, rng, nboot=NBOOT):
    """paired subject bootstrap of fn(y,pa)-fn(y,pb). fn returns scalar or vector."""
    ps = np.unique(person); idx = {p: np.where(person == p)[0] for p in ps}
    est = fn(y, pa) - fn(y, pb); bs = []
    for _ in range(nboot):
        ii = np.concatenate([idx[p] for p in rng.choice(ps, len(ps), replace=True)])
        bs.append(fn(y[ii], pa[ii]) - fn(y[ii], pb[ii]))
    bs = np.array(bs)
    return est, bs.std(0, ddof=1), np.percentile(bs, 2.5, 0), np.percentile(bs, 97.5, 0)


def pool(rows, key="d", var="v"):
    y = [r[key] for r in rows]; v = [r[var] for r in rows]
    m = dl(y, v); m90 = dl(y, v, level=0.90)
    m["ci_hk90"] = m90["ci_hk"]; m["labs"] = [r["lab"] for r in rows]
    return m


def holm(ps):
    ps = np.asarray(ps); o = np.argsort(ps); adj = np.empty_like(ps); run = 0
    for r, i in enumerate(o):
        run = max(run, (len(ps) - r) * ps[i]); adj[i] = min(1.0, run)
    return adj


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--dry", action="store_true"); a = ap.parse_args()
    base = "DATA_DIR/w5m/work/dry_results" if a.dry else "DATA_DIR/w5m/results"
    oof = f"{base}/oof"; rng = np.random.default_rng(7)
    labs = [l for l in LABS if os.path.exists(f"{oof}/{l}_A0.npz")]
    S = dict(labs=labs, n_labs=len(labs))
    # ---- per-lab scores for every arm
    arms = ["A0", "A1", "A2", "A3", "A4", "A5", "A6", "A7", "A8", "E0", "E1", "T0", "T1", "G0", "G1"]
    score_rows = []
    for lab in labs:
        for arm in arms:
            r = load(oof, lab, arm)
            if r is None: continue
            y, p, person = r; f = f1s(y, p)
            score_rows.append(dict(lab=lab, arm=arm, n_people=len(np.unique(person)), n_epochs=len(y), kappa=kappa(y, p),
                                   bal_acc=float(np.mean([(p[y == c] == c).mean() for c in range(5) if (y == c).any()])),
                                   **{f"F1_{s}": f[i] for i, s in enumerate(STG)}, **{f"n_{s}": int((y == i).sum()) for i, s in enumerate(STG)}))
    scores = pd.DataFrame(score_rows); scores.to_csv(f"{base}/scores.csv", index=False)
    # ---- contrasts per lab (bootstrap) and pooled
    contrasts = {"P1_A1-A0": ("A1", "A0"), "P2_A1-A3": ("A1", "A3"), "PERMb_A3-A0": ("A3", "A0"),
                 "S4_G1-G0": ("G1", "G0"), "S5_A2-A1": ("A2", "A1"), "S6_A1-A5": ("A1", "A5"), "S7_A5-A0": ("A5", "A0"),
                 "S8_A2-A0": ("A2", "A0"), "PERMzb_A4-A0": ("A4", "A0"), "UBMzs_A6-A0": ("A6", "A0"), "PERMs_A7-A0": ("A7", "A0"),
                 "PERMzs_A8-A0": ("A8", "A0"), "K4_E1-E0": ("E1", "E0"), "K5_T1-T0": ("T1", "T0"),
                 "G0-A0": ("G0", "A0"), "G1-A1": ("G1", "A1"), "E0-A0": ("E0", "A0"), "A2-A4": ("A2", "A4")}
    per_lab, pooled = [], {}
    for name, (x, b) in contrasts.items():
        rows = []
        for lab in labs:
            ra, rb = load(oof, lab, x), load(oof, lab, b)
            if ra is None or rb is None: continue
            y, pa, person = ra; _, pb, _ = rb
            est, se, lo, hi = boot_contrast(y, pa, pb, person, kappa, rng)
            rows.append(dict(contrast=name, lab=lab, d=est, v=se ** 2, se=se, lo=lo, hi=hi, n_people=len(np.unique(person))))
        per_lab += rows
        if len(rows) >= 2:
            pooled[name] = pool(rows)
    # per-stage F1 contrasts A1-A0 (S1-S3 + W, N2)
    for si, s in enumerate(STG):
        rows = []
        for lab in labs:
            y, pa, person = load(oof, lab, "A1"); _, pb, _ = load(oof, lab, "A0")
            est, se, lo, hi = boot_contrast(y, pa, pb, person, lambda yy, pp: f1s(yy, pp)[si], rng, nboot=1000)
            rows.append(dict(contrast=f"F1_{s}_A1-A0", lab=lab, d=est, v=se ** 2, se=se, lo=lo, hi=hi))
        per_lab += rows; pooled[f"F1_{s}_A1-A0"] = pool(rows)
    pd.DataFrame(per_lab).to_csv(f"{base}/per_lab_contrasts.csv", index=False)
    S["pooled"] = pooled
    P = pooled["P1_A1-A0"]; dP = P["mu"]
    # ---- primary
    p1 = P["ci_hk"][0] > 0; p2 = pooled["P2_A1-A3"]["ci_hk"][0] > 0
    S["primary"] = dict(P1_pass=bool(p1), P1_pass_DLz=bool(P["ci_dl"][0] > 0), P2_pass=bool(p2), pooled=dP, ci_hk=P["ci_hk"], ci_dl=P["ci_dl"],
                        ci_hk90=P["ci_hk90"], I2=P["I2"], tau2=P["tau2"], Q=P["Q"],
                        equivalence=dict(practically_zero=bool(P["ci_hk90"][0] > -SESOI and P["ci_hk90"][1] < SESOI),
                                         at_least_sesoi=bool(P["ci_hk"][0] > SESOI), smaller_than_sesoi=bool(P["ci_hk90"][1] < SESOI)))
    # ---- secondaries + Holm
    sec = ["F1_N1_A1-A0", "F1_N3_A1-A0", "F1_REM_A1-A0", "S4_G1-G0", "S5_A2-A1", "S6_A1-A5", "S7_A5-A0", "S8_A2-A0"]
    sec = [s for s in sec if s in pooled]
    adj = holm([pooled[s]["p_hk"] for s in sec])
    S["secondary"] = {s: dict(mu=pooled[s]["mu"], ci_hk=pooled[s]["ci_hk"], p_hk=pooled[s]["p_hk"], p_holm=float(adj[i]), I2=pooled[s]["I2"]) for i, s in enumerate(sec)}
    # ---- concentration: per-person kappa, leave-top-two-out, all pairs
    conc, ltt_rows, pp_rows = {}, [], []
    for lab in labs:
        y, p1_, person = load(oof, lab, "A1"); _, p0_, _ = load(oof, lab, "A0")
        ps = np.unique(person); dpp = []
        for q in ps:
            m = person == q
            if len(np.unique(y[m])) >= 2:
                k0, k1 = kappa(y[m], p0_[m]), kappa(y[m], p1_[m]); dpp.append((q, k1 - k0)); pp_rows.append(dict(lab=lab, person=int(q), k_A0=k0, k_A1=k1, d=k1 - k0))
        dpp = sorted(dpp, key=lambda t: -t[1]); top2 = [q for q, _ in dpp[:2]]
        keep = ~np.isin(person, top2)
        est, se, lo, hi = boot_contrast(y[keep], p1_[keep], p0_[keep], person[keep], kappa, rng, nboot=1000)
        ltt_rows.append(dict(lab=lab, d=est, v=se ** 2))
        pair_min = min(kappa(y[~np.isin(person, pr)], p1_[~np.isin(person, pr)]) - kappa(y[~np.isin(person, pr)], p0_[~np.isin(person, pr)]) for pr in combinations(ps, 2))
        dv = np.array([d for _, d in dpp])
        conc[lab] = dict(median_person_d=float(np.median(dv)), iqr=[float(np.percentile(dv, 25)), float(np.percentile(dv, 75))], frac_pos=float((dv > 0).mean()),
                         top2_people=[int(q) for q in top2], top2_d=[float(d) for _, d in dpp[:2]], lab_d_without_top2=est, min_over_all_pairs=float(pair_min))
    pd.DataFrame(pp_rows).to_csv(f"{base}/per_person_kappa.csv", index=False)
    S["concentration"] = conc; S["leave_top2_pooled"] = pool(ltt_rows)
    # ---- leave one lab out
    rows = [r for r in per_lab if r["contrast"] == "P1_A1-A0"]
    S["lolo"] = {r["lab"]: pool([q for q in rows if q["lab"] != r["lab"]]) for r in rows} if len(rows) >= 3 else {}
    # ---- null
    null = {}
    for lab in labs:
        fs = sorted(glob.glob(f"{base}/null/{lab}_fast_*.json"))  # D9: reduced pipeline; observed = row rep -1
        if not fs: continue
        allr = [r for f in fs for r in json.load(open(f))]
        dn = np.array([r[3] for r in allr if r[0] >= 0]); obs_r = [r for r in allr if r[0] == -1]
        obs = obs_r[0][3] if obs_r else np.nan
        null[lab] = dict(reps=len(dn), mean=float(dn.mean()), sd=float(dn.std()), q95=float(np.percentile(dn, 95)), obs_reduced_pipeline=obs,
                         obs_kappas_reduced=obs_r[0][1:3] if obs_r else None, p=float((1 + (dn >= obs).sum()) / (1 + len(dn))))
    S["null"] = null
    # ---- kills
    half = 0.5 * dP
    f1g = {s: pooled[f"F1_{s}_A1-A0"]["mu"] for s in STG}
    k = {}
    k["K1_perm"] = bool(not p2 or pooled["PERMb_A3-A0"]["mu"] >= dP)
    k["K2_tunedGBM"] = bool("S4_G1-G0" in pooled and pooled["S4_G1-G0"]["mu"] < half)
    k["K3_N3_few_people"] = bool(max(f1g, key=f1g.get) == "N3" and S["leave_top2_pooled"]["mu"] < half)
    k["K4_EXG"] = bool(pooled["K4_E1-E0"]["mu"] < half)
    k["K5_time"] = bool(pooled["K5_T1-T0"]["mu"] < half)
    k["K6_one_lab"] = bool(any(v["mu"] < half or v["mu"] < 0 for v in S["lolo"].values()))
    S["kills"] = k; S["kill_values"] = dict(half_primary=half, S4=pooled.get("S4_G1-G0", {}).get("mu"), K4=pooled["K4_E1-E0"]["mu"], K5=pooled["K5_T1-T0"]["mu"],
                                           leave_top2=S["leave_top2_pooled"]["mu"], F1_gains=f1g, lolo={l: v["mu"] for l, v in S["lolo"].items()})
    if len(labs) < 3: v = "BLOCKED"
    elif not p1: v = "NULL"
    elif any(k.values()): v = "KILLED"
    elif dP >= SESOI: v = "STRONG"
    else: v = "WEAK"
    S["verdict_mechanical"] = v
    json.dump(S, open(f"{base}/summary.json", "w"), indent=1, default=float)
    print(json.dumps(dict(verdict=v, primary=S["primary"], kills=k, kill_values=S["kill_values"]), indent=1, default=float))
    forest(base, per_lab, pooled, labs)


def forest(base, per_lab, pooled, labs):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    show = [("P1_A1-A0", "UBM-base"), ("S8_A2-A0", "UBMz-base"), ("PERMb_A3-A0", "PERM-base"), ("PERMzb_A4-A0", "PERMz-base"),
            ("S7_A5-A0", "UBM-small"), ("UBMzs_A6-A0", "UBMz-small"), ("PERMs_A7-A0", "PERM-small")]
    show = [s for s in show if s[0] in pooled]
    fig, axes = plt.subplots(1, len(show), figsize=(2.6 * len(show), 3.6), sharey=True)
    cols = {"UBM": "#2a6fdb", "PERM": "#9a9a9a"}
    for ax, (name, title) in zip(np.atleast_1d(axes), show):
        rows = [r for r in per_lab if r["contrast"] == name]
        c = cols["PERM"] if "PERM" in title else cols["UBM"]
        for i, r in enumerate(rows):
            ax.errorbar(r["d"], i, xerr=[[r["d"] - r["lo"]], [r["hi"] - r["d"]]], fmt="s", color=c, ms=4, capsize=2, lw=1)
        m = pooled[name]; yv = len(rows) + 0.6
        ax.errorbar(m["mu"], yv, xerr=[[m["mu"] - m["ci_hk"][0]], [m["ci_hk"][1] - m["mu"]]], fmt="D", color="black", ms=6, capsize=3, lw=1.5)
        ax.axvline(0, color="#444", lw=0.8); ax.axvline(SESOI, color="#c0392b", lw=0.8, ls=":")
        ax.set_title(f"{title}\n{m['mu']:+.3f} [{m['ci_hk'][0]:+.3f}, {m['ci_hk'][1]:+.3f}]", fontsize=8)
        ax.set_yticks(list(range(len(rows))) + [yv]); ax.set_yticklabels([f"{r['lab']} (n={r['n_people']})" for r in rows] + ["pooled (HKSJ)"], fontsize=7)
        ax.tick_params(axis="x", labelsize=7); ax.set_xlabel("Δκ vs HAND+HANDz", fontsize=7)
    fig.suptitle("Within-lab Δκ over HAND+HANDz (±2-epoch context, LR C=0.1); dotted = SESOI +0.015", fontsize=9)
    fig.tight_layout(); fig.savefig(f"{base}/forest_plot.png", dpi=150); plt.close(fig)


if __name__ == "__main__":
    main()
