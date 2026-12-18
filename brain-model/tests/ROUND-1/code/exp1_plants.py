"""Experiment 1 (H11): do frozen human-brain features read plant electrophysiology better than scrambled weights?"""
import json
import os

import numpy as np
import torch
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

import common as C
import plants_data as P

N_SHUF = 200
OUT = "DATA_DIR/ubm-discovery/results"
MODELS = {"UBM-small": ("small", None), "PERM0": ("small", 0), "PERM1": ("small", 1), "PERM2": ("small", 2),
          "HAND": (None, None), "UBM-tiny": ("tiny", None)}


def features(d, key):
    F = {}
    for m, (size, perm) in MODELS.items():
        if m == "HAND":
            F[m] = C.hand_features(d["x"])
        else:
            F[m] = C.embed({"x": torch.tensor(d["x"]), "channel_positions": torch.tensor(d["pos"])}, size, perm, cache_key=key)
    return F


def permute_within(y, groups, rng):
    y = y.copy()
    for g in np.unique(groups):
        i = np.where(groups == g)[0]
        y[i] = y[rng.permutation(i)]
    return y


PARTS = f"{OUT}/exp1_parts"
os.makedirs(PARTS, exist_ok=True)


def run_task(name, F, y, fold_groups, boot_groups, folds):
    """Checkpointed per (task, model) and per 20 null repetitions, to survive container restarts."""
    final = f"{PARTS}/{name}.json"
    if os.path.exists(final):
        r = json.load(open(final))
        p = np.load(f"{PARTS}/{name}_preds.npz")
        return r, {k: p[k] for k in p.files}
    res, preds = {"n": np.bincount(y, minlength=2).tolist()}, {}
    best_C = []
    for m in MODELS:
        ck = f"{PARTS}/{name}__{m}.npz"
        if os.path.exists(ck):
            z = np.load(ck, allow_pickle=True)
            s, per_fold, cs = z["s"], list(z["per_fold"]), list(z["cs"])
        else:
            s = np.full(len(y), np.nan)
            per_fold, cs = [], []
            for tr, te in folds:
                probe = C.make_probe(0).fit(F[m][tr], y[tr])
                s[te] = probe.predict_proba(F[m][te])[:, 1]
                cs.append(probe.best_params_["logisticregression__C"])
                per_fold.append(C.auc(y[te], s[te]) if len(set(y[te])) == 2 else np.nan)
            np.savez(ck, s=s, per_fold=np.array(per_fold, float), cs=np.array(cs))
        if m == "UBM-small":
            best_C = cs
        preds[m] = s
        res[m] = {"pooled_auc": C.auc(y, s), "per_fold_auc": [None if np.isnan(v) else float(v) for v in per_fold]}
        print(name, m, round(res[m]["pooled_auc"], 4), flush=True)
    nk = f"{PARTS}/{name}__null.npy"
    null = list(np.load(nk)) if os.path.exists(nk) else []
    while len(null) < N_SHUF:
        i = len(null)
        rng = np.random.default_rng(i)
        s = np.full(len(y), np.nan)
        for (tr, te), c in zip(folds, best_C):  # Deviation 2: C fixed to the real-label choice
            pr = make_pipeline(StandardScaler(), LogisticRegression(C=c, class_weight="balanced", max_iter=2000))
            s[te] = pr.fit(F["UBM-small"][tr], permute_within(y[tr], fold_groups[tr], rng)).predict_proba(F["UBM-small"][te])[:, 1]
        null.append(C.auc(y, s))
        if len(null) % 20 == 0:
            np.save(nk, np.array(null))
    a = res["UBM-small"]["pooled_auc"]
    res["best_C_per_fold"] = [float(c) for c in best_C]
    res["shuf"] = {"null_mean": float(np.mean(null)), "null_95": float(np.percentile(null, 95)),
                   "p": float((np.sum(np.array(null) >= a) + 1) / (N_SHUF + 1))}
    best = max(["PERM0", "PERM1", "PERM2"], key=lambda m: res[m]["pooled_auc"])
    res["best_perm"] = best
    for ctrl in [best, "HAND"]:
        d, lo, hi, p = C.cluster_bootstrap_diff(y, preds["UBM-small"], preds[ctrl], boot_groups)
        res[f"UBM-small_vs_{ctrl}"] = {"diff": d, "ci95": [lo, hi], "p_one_sided": p}
    res["direction_consistency_vs_best_perm"] = [
        (a_ is not None and b_ is not None and a_ > b_)
        for a_, b_ in zip(res["UBM-small"]["per_fold_auc"], res[best]["per_fold_auc"])]
    json.dump(res, open(final, "w"), indent=1, default=float)
    np.savez(f"{PARTS}/{name}_preds.npz", **preds)
    print(name, json.dumps(res, default=float), flush=True)
    return res, preds


def main():
    results, allpreds = {}, {}
    # 1a ivy: leave-one-plant-out
    d = P.ivy_windows()
    F = features(d, "ivy")
    for task, (mask, y) in P.ivy_labels(d).items():
        idx = np.where(mask)[0]
        plants = d["plant"][idx]
        folds = [(np.where(plants != p)[0], np.where(plants == p)[0]) for p in ["P1", "P2", "P3", "P5"]]
        boot = np.char.add(plants.astype(str), d["fname"][idx].astype(str))
        Fi = {m: F[m][idx] for m in F}
        results[task], allpreds[task] = run_task(task, Fi, y[idx], plants, boot, folds)
        results[task]["per_fold_names"] = ["P1", "P2", "P3", "P5"]
    # 1b Madariaga: GroupKFold(5) by recording directory
    d = P.madariaga_windows()
    F = features(d, "mad")
    y, g = d["y"], d["group"]
    folds = list(GroupKFold(5).split(F["HAND"], y, g))
    results["T5_response"], allpreds["T5_response"] = run_task("T5_response", F, y, g, g, folds)
    results["T5_response"]["n_groups"] = int(len(set(g)))
    results["T5_response"]["n_species"] = int(len(set(d["species"])))
    json.dump(results, open(f"{OUT}/exp1_plants.json", "w"), indent=1, default=float)
    np.savez(f"{OUT}/exp1_preds.npz", **{f"{t}__{m}": v for t, pm in allpreds.items() for m, v in pm.items()})


if __name__ == "__main__":
    main()
