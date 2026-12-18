"""Experiment 2 (H16): do frozen human-brain features classify volcano-seismic events across campaigns?"""
import json
import sys

import numpy as np
from sklearn.metrics import balanced_accuracy_score

import common as C
import volcano_data as V

TS = float(sys.argv[1]) if len(sys.argv) > 1 else 1.0  # 1.0 = pre-registered; 4.0 = exploratory
N_SHUF = 200
D = {c: V.windows(c, TS) for c in ["1995", "2009"]}


def feats(name, d):
    if name == "HAND":
        return C.hand_features(d["x"])
    size, perm = {"UBM-small": ("small", None), "UBM-tiny": ("tiny", None),
                  "PERM0": ("small", 0), "PERM1": ("small", 1), "PERM2": ("small", 2)}[name]
    import torch
    return C.embed({"x": torch.tensor(d["x"]), "channel_positions": torch.tensor(d["pos"])}, size, perm)


MODELS = ["UBM-small", "PERM0", "PERM1", "PERM2", "HAND", "UBM-tiny"]
F = {m: {c: feats(m, D[c]) for c in D} for m in MODELS}
res = {"time_scale": TS, "n": {c: np.bincount(D[c]["y"]).tolist() for c in D}, "models": {}}
pooled = {}
y_pool = np.concatenate([D["1995"]["y"], D["2009"]["y"]])
g_pool = np.concatenate([np.char.add("95_", D["1995"]["fid"].astype(str)), np.char.add("09_", D["2009"]["fid"].astype(str))])
for m in MODELS:
    r, preds = {}, {}
    for tr, te in [("2009", "1995"), ("1995", "2009")]:
        p = C.fit_predict(F[m][tr], D[tr]["y"], F[m][te])
        preds[te] = p
        r[f"{tr}->{te}"] = {"auc": C.auc(D[te]["y"], p),
                            "bal_acc": balanced_accuracy_score(D[te]["y"], p.argmax(1)),
                            "per_class_auc": [C.auc((D[te]["y"] == k).astype(int), p[:, k]) for k in range(3)]}
    r["mean_auc"] = float(np.mean([r[k]["auc"] for k in ["2009->1995", "1995->2009"]]))
    pooled[m] = np.concatenate([preds["1995"], preds["2009"]])
    r["pooled_auc"] = C.auc(y_pool, pooled[m])
    res["models"][m] = r
    print(m, json.dumps({k: (v if not isinstance(v, dict) else round(v["auc"], 3)) for k, v in r.items()}), flush=True)

# SHUF null for the pretrained model (labels permuted within the training campaign)
rng = np.random.default_rng(0)
null = {k: [] for k in ["2009->1995", "1995->2009"]}
for i in range(N_SHUF):
    for tr, te in [("2009", "1995"), ("1995", "2009")]:
        p = C.fit_predict(F["UBM-small"][tr], rng.permutation(D[tr]["y"]), F["UBM-small"][te], seed=i)
        null[f"{tr}->{te}"].append(C.auc(D[te]["y"], p))
res["shuf"] = {k: {"null_mean": float(np.mean(v)), "null_95": float(np.percentile(v, 95)),
                   "p": float((np.sum(np.array(v) >= res["models"]["UBM-small"][k]["auc"]) + 1) / (len(v) + 1))}
               for k, v in null.items()}

best_perm = max(["PERM0", "PERM1", "PERM2"], key=lambda m: res["models"][m]["pooled_auc"])
for ctrl in [best_perm, "HAND"]:
    d, lo, hi, p = C.cluster_bootstrap_diff(y_pool, pooled["UBM-small"], pooled[ctrl], g_pool)
    res[f"UBM-small_vs_{ctrl}"] = {"diff": d, "ci95": [lo, hi], "p_one_sided": p}
res["best_perm"] = best_perm
print(json.dumps({k: v for k, v in res.items() if k != "models"}, indent=1))
json.dump(res, open(f"DATA_DIR/ubm-discovery/results/exp2_volcano_ts{TS}.json", "w"), indent=1, default=float)
np.savez(f"DATA_DIR/ubm-discovery/results/exp2_preds_ts{TS}.npz", y=y_pool, g=g_pool, **pooled)
