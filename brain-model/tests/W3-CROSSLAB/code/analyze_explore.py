"""analyze_explore.py [b|c|a|all]: EXPLORATORY analyses requested after pre-registration (deviations.md D5).
E-b level-free HANDz (night-z + rolling z features only) LOLO: UBM+HANDz vs HANDz.
E-c within-lab (5-fold by night inside each lab) vs cross-lab (LOLO) gain, HAND/UBM+HAND and HANDz/UBM+HANDz.
E-a UBM-base / PERM-base on the <=60-epoch/night subset, LOLO. E-d lab-ID probe on base vs HAND vs small UBM.
Reuses analyze.py's models, tuning and statistics unchanged. Writes results/explore_summary.json."""
import glob
import json
import multiprocessing as mp
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import analyze as A  # noqa: E402

RES = "DATA_DIR/w3/results"
OUT = f"{RES}/explore_summary.json"
WB = "DATA_DIR/data/work_w3_base"
D = None


def load():
    d = A.load_real()
    d["handz"] = d["hand"][:, 130:].copy()   # z_ + zroll5_ blocks (130 each); raw absolute-level block dropped
    return d


def fit_job(args):
    kind, parts, rows_tr, rows_te, choice, seed = args
    X = A.X_of(D, parts)
    y = D["y"]
    sc = None
    if choice is None:
        choice, sc = A.tune(X, y, D["lab"], D["night"], rows_tr, seed)
    m = A.make(choice).fit(X[rows_tr], y[rows_tr])
    return kind, choice, rows_te, A.predict_proba_full(m, X[rows_te])


def run(jobs, workers=3):
    ctx = mp.get_context("fork")
    with ProcessPoolExecutor(workers, mp_context=ctx) as ex:
        for r in ex.map(fit_job, jobs):
            print(time.strftime("%H:%M:%S"), "fit", r[0], r[1], flush=True)
            yield r


def stats_pair(y, pA, pB, ncode, nn, lab_of_night, rng, mask_nights=None):
    cA, cB = A.night_cms(y, pA, ncode, nn), A.night_cms(y, pB, ncode, nn)
    if mask_nights is not None:
        cA, cB, lon = cA[mask_nights], cB[mask_nights], lab_of_night[mask_nights]
    else:
        lon = lab_of_night
    r = A.paired(cA, cB, lon, rng, nboot=1000, nperm=1000)
    r.pop("boot")
    return r


def main(which):
    global D
    S = json.load(open(OUT)) if os.path.exists(OUT) else {}
    D = load()
    y = D["y"]
    nights, ncode = np.unique(D["night"], return_inverse=True)
    lon = np.array([n.split("/")[0] for n in nights])
    nn = len(nights)
    rng = np.random.default_rng(77)
    ch = json.load(open(f"{RES}/model_choices.json"))["choices"]
    choice = {tuple(k.split("|")): tuple(v) for k, v in ch.items()}
    allrows = np.arange(len(y))
    oof_p = f"{RES}/explore_oof.npz"
    P = dict(np.load(oof_p)) if os.path.exists(oof_p) else {}
    # ---------------- E-b
    if which in ("b", "all") and "Eb" not in S:
        jobs = []
        for arm, parts, parent in (("HANDz", ["handz"], "HAND"), ("UBM+HANDz", ["ubm", "handz"], "UBM+HAND")):
            for L_ in A.LABS:  # D8: reuse the parent arm's per-fold choice (no re-tuning)
                jobs.append(((arm, L_), parts, allrows[D["lab"] != L_], allrows[D["lab"] == L_], choice[(parent, L_)], 0))
        pr = {a: np.zeros((len(y), 5), np.float32) for a in ("HANDz", "UBM+HANDz")}
        chz = {}
        for (arm, L_), c, te, p in run(jobs):
            pr[arm][te] = p; chz[f"{arm}|{L_}"] = list(c)
        P.update({f"LOLO_{k}": v for k, v in pr.items()})
        pa, pb = pr["UBM+HANDz"].argmax(1), pr["HANDz"].argmax(1)
        S["Eb"] = dict(choices=chz,
                       kappa={"HANDz": A.kappa(y, pb), "UBM+HANDz": A.kappa(y, pa)},
                       kappa_by_lab={a: {l: A.kappa(y[D["lab"] == l], p[D["lab"] == l]) for l in A.LABS}
                                     for a, p in (("HANDz", pb), ("UBM+HANDz", pa))},
                       delta=stats_pair(y, pa, pb, ncode, nn, lon, rng),
                       per_lab={l: stats_pair(y, pa, pb, ncode, nn, lon, rng, lon == l) for l in A.LABS})
        np.savez_compressed(oof_p, **P); json.dump(A.jsonable(S), open(OUT, "w"), indent=1)
    # ---------------- E-c
    if which in ("c", "all") and "Ec" not in S:
        from sklearn.model_selection import GroupKFold
        chz = {tuple(k.split("|")): tuple(v) for k, v in S["Eb"]["choices"].items()}
        arms = {"HAND": (["hand"], choice), "UBM+HAND": (["ubm", "hand"], choice),
                "HANDz": (["handz"], chz), "UBM+HANDz": (["ubm", "handz"], chz)}
        jobs = []
        for L_ in A.LABS:
            idx = allrows[D["lab"] == L_]
            for k, (tr, te) in enumerate(GroupKFold(3).split(idx, groups=D["night"][idx])):
                for arm, (parts, cdict) in arms.items():
                    jobs.append(((arm, L_, k), parts, idx[tr], idx[te], cdict[(arm, L_)], 0))
        pr = {a: np.zeros((len(y), 5), np.float32) for a in arms}
        for (arm, L_, k), c, te, p in run(jobs):
            pr[arm][te] = p
        P.update({f"WITHIN_{k}": v for k, v in pr.items()})
        z = np.load(f"{RES}/oof_predictions.npz")
        cross = {"HAND": z["P_HAND"], "UBM+HAND": z["P_UBM+HAND"], "HANDz": P["LOLO_HANDz"], "UBM+HANDz": P["LOLO_UBM+HANDz"]}
        out = {}
        for base, plus in (("HAND", "UBM+HAND"), ("HANDz", "UBM+HANDz")):
            wa, wb = pr[plus].argmax(1), pr[base].argmax(1)
            ca, cb = cross[plus].argmax(1), cross[base].argmax(1)
            res = dict(within_pooled=stats_pair(y, wa, wb, ncode, nn, lon, rng),
                       cross_pooled=stats_pair(y, ca, cb, ncode, nn, lon, rng), per_lab={})
            for l in A.LABS:
                m = lon == l
                res["per_lab"][l] = dict(within=stats_pair(y, wa, wb, ncode, nn, lon, rng, m),
                                         cross=stats_pair(y, ca, cb, ncode, nn, lon, rng, m))
            # bootstrap of (within delta - cross delta), shared night resamples
            cms = {k: A.night_cms(y, v, ncode, nn) for k, v in (("wa", wa), ("wb", wb), ("ca", ca), ("cb", cb))}
            groups = [np.where(lon == l)[0] for l in A.LABS]
            bs = []
            for _ in range(1000):
                w = np.zeros(nn)
                for g in groups:
                    np.add.at(w, rng.choice(g, len(g)), 1)
                k_ = {k: A.kappa_cm(np.tensordot(w, v, 1)) for k, v in cms.items()}
                bs.append((k_["wa"] - k_["wb"]) - (k_["ca"] - k_["cb"]))
            res["within_minus_cross"] = dict(diff=res["within_pooled"]["diff"] - res["cross_pooled"]["diff"],
                                             ci95=[float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))])
            res["kappa_within"] = {base: A.kappa(y, wb), plus: A.kappa(y, wa)}
            out[f"{plus}_vs_{base}"] = res
        S["Ec"] = out
        np.savez_compressed(oof_p, **P); json.dump(A.jsonable(S), open(OUT, "w"), indent=1)
    # ---------------- E-a / E-d
    if which in ("a", "all") and "Ea" not in S:
        files = sorted(glob.glob(f"{WB}/*/*.npz"))
        # map cached rows -> global row index
        start = {}
        pos = 0
        for f in sorted(glob.glob(f"{A.WORK}/*/*.npz")):
            key = "/".join(f.split("/")[-2:])
            start[key] = pos; pos += len(np.load(f)["y"])
        rows, base, pbase = [], [], []
        for f in files:
            key = "/".join(f.split("/")[-2:]); z = np.load(f)
            rows.append(start[key] + z["rows"]); base.append(z["base"]); pbase.append(z["permbase"])
            assert (y[start[key] + z["rows"]] == z["y"]).all()
        rows = np.concatenate(rows)
        D["base"] = np.zeros((len(y), base[0].shape[1]), np.float32); D["base"][rows] = np.concatenate(base)
        D["permbase"] = np.zeros_like(D["base"]); D["permbase"][rows] = np.concatenate(pbase)
        arms = {"HAND": ["hand"], "UBM": ["ubm"], "UBM+HAND": ["ubm", "hand"], "BASE": ["base"],
                "PERMBASE": ["permbase"], "BASE+HAND": ["base", "hand"], "PERMBASE+HAND": ["permbase", "hand"]}
        jobs = []
        for arm, parts in arms.items():
            for L_ in A.LABS:
                jobs.append(((arm, L_), parts, rows[D["lab"][rows] != L_], rows[D["lab"][rows] == L_], None, 0))
        pr = {a: np.zeros((len(y), 5), np.float32) for a in arms}
        cha = {}
        for (arm, L_), c, te, p in run(jobs):
            pr[arm][te] = p; cha[f"{arm}|{L_}"] = list(c)
        P.update({f"SUBSET_{k}": v[rows] for k, v in pr.items()}); P["SUBSET_rows"] = rows
        ys = y[rows]
        pred = {a: v[rows].argmax(1) for a, v in pr.items()}
        nsub, ncs = np.unique(D["night"][rows], return_inverse=True)
        lsub = np.array([n.split("/")[0] for n in nsub])
        def pair(a, b):
            return stats_pair(ys, pred[a], pred[b], ncs, len(nsub), lsub, rng)
        S["Ea"] = dict(n_rows=int(len(rows)), n_nights=int(len(nsub)), choices=cha,
                       kappa={a: A.kappa(ys, p) for a, p in pred.items()},
                       kappa_by_lab={a: {l: A.kappa(ys[D["lab"][rows] == l], p[D["lab"][rows] == l]) for l in A.LABS} for a, p in pred.items()},
                       f1_by_stage={a: dict(zip(A.STAGES, A.f1s(ys, p).round(4).tolist())) for a, p in pred.items()},
                       tests={"BASE+HAND_vs_HAND": pair("BASE+HAND", "HAND"), "BASE_vs_UBM": pair("BASE", "UBM"),
                              "BASE+HAND_vs_UBM+HAND": pair("BASE+HAND", "UBM+HAND"), "BASE_vs_PERMBASE": pair("BASE", "PERMBASE"),
                              "PERMBASE+HAND_vs_HAND": pair("PERMBASE+HAND", "HAND"), "UBM+HAND_vs_HAND(subset)": pair("UBM+HAND", "HAND"),
                              "BASE_vs_HAND": pair("BASE", "HAND")})
        m = np.zeros(len(y), bool); m[rows] = True
        S["Ed"] = {f: A.lab_id_probe(D, f, m) for f in ("base", "permbase", "ubm", "hand", "handz")}
        np.savez_compressed(oof_p, **P); json.dump(A.jsonable(S), open(OUT, "w"), indent=1)
    print(json.dumps(A.jsonable({k: (v.get("delta") or v.get("kappa") or v) for k, v in S.items() if k in ("Eb", "Ea", "Ed")}), indent=1)[:3000])


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "all")
