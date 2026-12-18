"""Merge null shards into results/analysis.json['null']."""
import glob, json, os
import numpy as np
R = "DATA_DIR/w3drowsy/results"
N = np.concatenate([np.load(f) for f in sorted(glob.glob(f"{R}/null_shard*.npy"))])
res = json.load(open(f"{R}/analysis.json"))
obs_auc = res["models"]["small+HANDz"]["mean"]; obs_d = res["comparisons"]["small+HANDz vs HANDz"]["delta"]
res["null"] = dict(n=int(len(N)), auc_mean=float(N[:, 1].mean()), auc_95=float(np.percentile(N[:, 1], 95)),
                   p_auc=float((1 + (N[:, 1] >= obs_auc).sum()) / (1 + len(N))),
                   delta_mean=float(N[:, 2].mean()), delta_sd=float(N[:, 2].std()), delta_95=float(np.percentile(N[:, 2], 95)),
                   p_delta=float((1 + (N[:, 2] >= obs_d).sum()) / (1 + len(N))))
np.save(f"{R}/null_all.npy", N)
json.dump(res, open(f"{R}/analysis.json.tmp", "w"), indent=1); os.replace(f"{R}/analysis.json.tmp", f"{R}/analysis.json")
print(json.dumps(res["null"]))
