"""analyze.py <lab> [--quick] : probes, degradation curves, bootstrap, nulls, kill tests for one lab.
Train on CLEAN training nights (GroupKFold by night = by subject), predict the test nights under every condition.
z-scoring ("z" arms) uses the 48 selected epochs of the SAME recording under the SAME condition, label-free.
Writes results/<lab>/*.csv|json."""
import json
import os
import sys
import time

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import corrupt  # noqa: E402
import lib  # noqa: E402

from sklearn.linear_model import LogisticRegression  # noqa: E402
from sklearn.model_selection import GroupKFold  # noqa: E402
from sklearn.pipeline import make_pipeline  # noqa: E402
from sklearn.preprocessing import StandardScaler  # noqa: E402

RES = "DATA_DIR/w6/results"
MARGIN = 0.02
B = 2000
N_PERM = 1000
N_SHUF = 200
ARMS = ["HAND", "HANDz", "HANDrz", "HANDrob", "UBMs", "UBMsz", "UBMs+HANDz", "UBM", "UBMz", "PERM", "PERMz",
        "UBM+HANDz", "PERM+HANDz", "UBMz+HANDz"]
TOC_ARMS = ["HANDz", "UBM+HANDz", "PERM+HANDz", "UBMz", "PERMz"]
PRIMARY = [("D1", "UBM+HANDz", "HANDz", "PERM+HANDz"), ("D2", "UBMz", "HANDz", "PERMz")]


def z(a):
    a = np.asarray(a, np.float64)
    return (a - a.mean(0)) / (a.std(0) + 1e-8)


def feats(d, arm):
    f = {"HAND": lambda: d["hand"], "HANDz": lambda: z(d["hand"]), "HANDrz": lambda: z(d["handr"]),
         "HANDrob": lambda: np.hstack([z(d["hand"]), z(d["handr"])]),
         "UBMs": lambda: d["small"], "UBMsz": lambda: z(d["small"]), "UBMs+HANDz": lambda: np.hstack([d["small"], z(d["hand"])]),
         "UBM": lambda: d["base"], "UBMz": lambda: z(d["base"]), "PERM": lambda: d["permb"], "PERMz": lambda: z(d["permb"]),
         "UBM+HANDz": lambda: np.hstack([d["base"], z(d["hand"])]),
         "PERM+HANDz": lambda: np.hstack([d["permb"], z(d["hand"])]),
         "UBMz+HANDz": lambda: np.hstack([z(d["base"]), z(d["hand"])])}[arm]
    return np.asarray(f(), np.float32)


def probe(kind, seed=0):
    if kind == "LR":
        return make_pipeline(StandardScaler(), LogisticRegression(C=0.5, max_iter=3000, class_weight="balanced"))
    import lightgbm as lgb
    return make_pipeline(StandardScaler(), lgb.LGBMClassifier(
        n_estimators=300, learning_rate=0.05, num_leaves=15, min_child_samples=10, subsample=0.8, subsample_freq=1,
        colsample_bytree=0.5, reg_lambda=1.0, class_weight="balanced", n_jobs=int(os.environ.get("LGBM_JOBS", 4)), verbose=-1, random_state=seed))


def load_lab(lab):
    units = sorted(os.listdir(f"{lib.WORK}/emb/{lab}"))
    have = lambda u, c: os.path.exists(f"{lib.WORK}/emb/{lab}/{u}/{c.replace(':', '__')}.npz")
    units = [u for u in units if all(have(u, c) for c in corrupt.MAIN)]
    conds = corrupt.MAIN + [c for c in corrupt.SECONDARY if all(have(u, c) for u in units)]
    nights = []
    for u in units:
        P = np.load(f"{lib.WORK}/prep/{lab}/{u}.npz")
        cd = {}
        for c in conds:
            E = np.load(f"{lib.WORK}/emb/{lab}/{u}/{c.replace(':', '__')}.npz")
            cd[c] = {k: E[k] for k in E.files}
        nights.append(dict(unit=u, y=P["y"], cond=cd))
    return nights, conds


def kappa_cm(cm):
    n = cm.sum(axis=(-1, -2))
    po = np.trace(cm, axis1=-2, axis2=-1) / n
    pe = (cm.sum(-1) * cm.sum(-2)).sum(-1) / n ** 2
    return (po - pe) / (1 - pe + 1e-12)


def cms(y, p):
    m = np.zeros((5, 5)); np.add.at(m, (y, p), 1); return m


def run_cv(nights, arms, probes, conds, train_conds=("clean",), shuffle_seed=None):
    """-> dict[(arm, probe)] -> array (n_nights, n_conds, 5, 5) confusion matrices."""
    groups = np.arange(len(nights))
    gkf = GroupKFold(n_splits=min(5, len(nights)))
    out = {}
    for arm in arms:
        Xc = {c: [feats(n["cond"][c], arm) for n in nights] for c in set(conds) | set(train_conds)}
        for pk in probes:
            CM = np.zeros((len(nights), len(conds), 5, 5))
            for tr, te in gkf.split(groups, groups=groups):
                Xtr = np.vstack([Xc[c][i] for c in train_conds for i in tr])
                ytr = np.concatenate([nights[i]["y"] for c in train_conds for i in tr])
                ok = ytr >= 0
                Xtr, ytr = Xtr[ok], ytr[ok]
                if shuffle_seed is not None:
                    ytr = np.random.default_rng(shuffle_seed).permutation(ytr)
                m = probe(pk).fit(Xtr, ytr)
                for i in te:
                    y = nights[i]["y"]; ok = y >= 0
                    for j, c in enumerate(conds):
                        CM[i, j] = cms(y[ok], m.predict(Xc[c][i][ok]).astype(int))
            out[(arm, pk)] = CM
    return out


def summaries(CM, conds, idx=None):
    """retention R (mean over types of mean over levels of kappa/kappa_clean), absolute A, per-type R."""
    S = CM if idx is None else CM[idx]
    S = S.sum(0)  # conds 5 5
    k = kappa_cm(S)
    kc = k[conds.index("clean")]
    per_type = {t: np.mean([k[conds.index(c)] for c in v]) for t, v in corrupt.TYPES.items()}
    R = np.mean([per_type[t] / kc for t in corrupt.TYPES])
    A = np.mean(list(per_type.values()))
    return dict(k=k, kc=kc, R=R, A=A, per_type_R={t: v / kc for t, v in per_type.items()}, per_type_A=per_type)


def R_subset(k, conds, types):
    kc = k[..., conds.index("clean")]
    return np.mean([np.mean([k[..., conds.index(c)] for c in corrupt.TYPES[t]], 0) / kc for t in types], 0)


def boot_k(CM, idxs):
    """CM (n, C, 5,5); idxs (B, n) -> kappas (B, C)"""
    S = CM[idxs].sum(1)
    return kappa_cm(S)


def main(lab, quick=False):
    t0 = time.time()
    od = f"{RES}/{lab}"; os.makedirs(od, exist_ok=True)
    nights, conds = load_lab(lab)
    n = len(nights)
    print(lab, "nights", n, flush=True)
    probes = ["LR", "LGBM"]
    cv = run_cv(nights, ARMS, probes, conds)
    # primary probe: higher clean kappa for HANDz
    clean_k = {pk: float(summaries(cv[("HANDz", pk)], conds)["kc"]) for pk in probes}
    pp = max(clean_k, key=clean_k.get)
    rng = np.random.default_rng(12345)
    idxs = rng.integers(0, n, size=(B, n))
    rows = []
    K = {}
    for (arm, pk), CM in cv.items():
        s = summaries(CM, conds)
        bk = boot_k(CM, idxs)
        K[(arm, pk)] = (s["k"], bk)
        Rb = R_subset(bk, conds, list(corrupt.TYPES))
        rows.append(dict(lab=lab, arm=arm, probe=pk, clean_kappa=s["kc"], R=s["R"], R_lo=np.percentile(Rb, 2.5),
                         R_hi=np.percentile(Rb, 97.5), A=s["A"], **{f"R_{t}": v for t, v in s["per_type_R"].items()},
                         **{f"A_{t}": v for t, v in s["per_type_A"].items()}))
    summ = pd.DataFrame(rows); summ.to_csv(f"{od}/arm_summary.csv", index=False)
    kt = pd.DataFrame({f"{a}|{p}": K[(a, p)][0] for (a, p) in K}, index=conds); kt.to_csv(f"{od}/kappa_by_condition.csv")

    def Rpt(arm, pk=pp, types=None):
        k, bk = K[(arm, pk)]
        ty = types or list(corrupt.TYPES)
        return float(R_subset(k, conds, ty)), R_subset(bk, conds, ty)

    def Apt(arm, pk=pp, cset=None):
        k, bk = K[(arm, pk)]
        ii = [conds.index(c) for c in (cset or corrupt.MAIN[1:])]
        return float(k[ii].mean()), bk[:, ii].mean(1)

    res = dict(lab=lab, conditions=conds, secondary_missing=[c for c in corrupt.SECONDARY if c not in conds], n_nights=n, units=[x["unit"] for x in nights], primary_probe=pp, clean_kappa_HANDz=clean_k,
               margin=MARGIN, B=B, contrasts={})
    for name, a, b, perm in PRIMARY:
        for pk in probes:
            ra, rab = Rpt(a, pk); rb, rbb = Rpt(b, pk); rp, rpb = Rpt(perm, pk)
            d, db = ra - rb, rab - rbb
            e, eb = ra - rp, rab - rpb
            aa, aab = Apt(a, pk); ab_, abb = Apt(b, pk)
            entry = dict(arm=a, vs=b, R_arm=ra, R_vs=rb, D=d, D_lo=float(np.percentile(db, 2.5)), D_hi=float(np.percentile(db, 97.5)),
                         D_lo90=float(np.percentile(db, 5)), p_D_le_margin=float((db <= MARGIN).mean()),
                         R_perm=rp, E_ubm_minus_perm=e, E_lo=float(np.percentile(eb, 2.5)), p_E_le_0=float((eb <= 0).mean()),
                         D_perm=rp - rb, abs_damaged_kappa_diff=aa - ab_, abs_lo=float(np.percentile(aab - abb, 2.5)),
                         abs_hi=float(np.percentile(aab - abb, 97.5)),
                         clean_diff=float(K[(a, pk)][0][0] - K[(b, pk)][0][0]))
            # per type
            entry["per_type_D"] = {}
            for t in corrupt.TYPES:
                x1, x1b = Rpt(a, pk, [t]); x2, x2b = Rpt(b, pk, [t])
                entry["per_type_D"][t] = dict(D=x1 - x2, lo=float(np.percentile(x1b - x2b, 2.5)), hi=float(np.percentile(x1b - x2b, 97.5)))
            # K3 leave-one-type-out
            entry["LOTO"] = {}
            for t in corrupt.TYPES:
                ty = [u for u in corrupt.TYPES if u != t]
                x1, x1b = Rpt(a, pk, ty); x2, x2b = Rpt(b, pk, ty)
                entry["LOTO"][t] = dict(D=x1 - x2, lo90=float(np.percentile(x1b - x2b, 5)), p=float(((x1b - x2b) <= MARGIN).mean()))
            # K2 robust HAND
            rr, rrb = Rpt("HANDrob", pk)
            entry["K2_R_HANDrob"] = rr; entry["K2_gap_arm_minus_HANDrob"] = ra - rr
            entry["K2_gap_lo"] = float(np.percentile(rab - rrb, 2.5))
            # K4 drop line type and conditions with clamp fraction > 1%
            clamp = np.array([[x["cond"][c]["clamp"] for c in conds] for x in nights]).mean(0)
            keep_c = [c for c in corrupt.MAIN[1:] if clamp[conds.index(c)] <= 0.01 and corrupt.TYPE_OF[c] != "line"]
            ty4 = [t for t in corrupt.TYPES if any(c in keep_c for c in corrupt.TYPES[t])]
            k1, b1 = K[(a, pk)]; k2, b2 = K[(b, pk)]

            def Rk(k):
                kc = k[..., conds.index("clean")]
                return np.mean([np.mean([k[..., conds.index(c)] for c in corrupt.TYPES[t] if c in keep_c], 0) / kc for t in ty4], 0)
            entry["K4"] = dict(kept_types=ty4, n_conditions=len(keep_c), D=float(Rk(k1) - Rk(k2)),
                               lo90=float(np.percentile(Rk(b1) - Rk(b2), 5)), p=float(((Rk(b1) - Rk(b2)) <= MARGIN).mean()))
            # arm-swap permutation null (per night, swap the two arms' confusion matrices for all conditions)
            CA, CB = cv[(a, pk)], cv[(b, pk)]
            prng = np.random.default_rng(777)
            null = []
            for _ in range(N_PERM):
                sw = prng.random(n) < 0.5
                A_ = np.where(sw[:, None, None, None], CB, CA); B_ = np.where(sw[:, None, None, None], CA, CB)
                null.append(R_subset(kappa_cm(A_.sum(0)), conds, list(corrupt.TYPES)) - R_subset(kappa_cm(B_.sum(0)), conds, list(corrupt.TYPES)))
            null = np.array(null)
            entry["perm_null_p"] = float((null >= d).mean()); entry["perm_null_sd"] = float(null.std())
            res["contrasts"][f"{name}|{pk}"] = entry
    res["clamp_by_condition"] = {c: float(v) for c, v in zip(conds, np.array([[x["cond"][c]["clamp"] for c in conds] for x in nights]).mean(0))}
    res["xrms_by_condition"] = {c: float(v) for c, v in zip(conds, np.array([[x["cond"][c]["xrms"] for c in conds] for x in nights]).mean(0))}
    # robust tricks (secondary): kappa change from the trick, per arm, primary probe
    tr = {}
    for arm in ["HANDz", "HANDrob", "UBM+HANDz", "UBMz", "PERM+HANDz"]:
        k = K[(arm, pp)][0]
        tr[arm] = {c: dict(kappa=float(k[conds.index(c)]), base_kappa=float(k[conds.index(c.split(":")[1])]))
                   for c in corrupt.SECONDARY if ":" in c and c in conds}
        if "white_0" in conds:
            tr[arm]["white_0"] = dict(kappa=float(k[conds.index("white_0")]))
    res["robust_tricks"] = tr
    # trained-on-corrupted (secondary): train on clean + all MAIN damaged versions of the training nights
    if not quick:
        tc = run_cv(nights, TOC_ARMS, [pp], conds, train_conds=tuple(corrupt.MAIN))  # MAIN only
        toc = {}
        for arm in TOC_ARMS:
            s = summaries(tc[(arm, pp)], conds)
            toc[arm] = dict(clean_kappa=float(s["kc"]), R=float(s["R"]), A=float(s["A"]))
        for name, a, b, perm in PRIMARY:
            ka, kb = boot_k(tc[(a, pp)], idxs), boot_k(tc[(b, pp)], idxs)
            dd = R_subset(ka, conds, list(corrupt.TYPES)) - R_subset(kb, conds, list(corrupt.TYPES))
            toc[f"{name}_D"] = dict(D=toc[a]["R"] - toc[b]["R"], lo=float(np.percentile(dd, 2.5)), hi=float(np.percentile(dd, 97.5)))
        res["trained_on_corrupted"] = toc
        # shuffled-label null (LR, clean condition, 200 reps) for HANDz and UBM+HANDz
        sh = {}
        for arm in ["HANDz", "UBM+HANDz"]:
            ks = []
            for r in range(N_SHUF):
                c = run_cv(nights, [arm], ["LR"], ["clean"], shuffle_seed=1000 + r)[(arm, "LR")]
                ks.append(float(kappa_cm(c.sum(0))[0]))
            real = float(summaries(cv[(arm, "LR")], conds)["kc"])
            sh[arm] = dict(real_clean_kappa_LR=real, null_mean=float(np.mean(ks)), null_95=float(np.percentile(ks, 95)),
                           p=float((np.array(ks) >= real).mean() + 1 / (N_SHUF + 1)))
        res["shuffled_label_null"] = sh
    json.dump(res, open(f"{od}/results.json", "w"), indent=1, default=float)
    print(lab, "done in", round(time.time() - t0), "s; primary probe", pp, flush=True)
    for k_, v in res["contrasts"].items():
        print(k_, {kk: (round(vv, 4) if isinstance(vv, float) else vv) for kk, vv in v.items() if kk in
                   ("D", "D_lo", "D_hi", "p_D_le_margin", "E_ubm_minus_perm", "p_E_le_0", "D_perm", "abs_damaged_kappa_diff", "perm_null_p")})


if __name__ == "__main__":
    main(sys.argv[1], "--quick" in sys.argv)
