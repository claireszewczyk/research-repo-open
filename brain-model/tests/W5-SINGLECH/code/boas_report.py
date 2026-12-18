"""boas_report.py: descriptive bonus on the BOAS (ds005555) wearable headband. Never enters the verdict.
H1 = AF7 alone (primary-style contrast + K1/K2/K4 analogues + shuffled null), H2 = AF7 + AF8."""
import glob, json, os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import boot, analyze
RES = analyze.RES  # W5_RES (+ "_dry" with --dry)
ds = "ds005555"; P = boot.PRIM
cx = boot.Ctx(RES, [ds])
out = dict(n_nights=int(len(cx.meta[ds]["units"])), n_windows=int(len(cx.meta[ds]["y"])))
out["primary_H1"] = cx.contrast(ds, ("H1", P[0]), ("H1", P[1]))
out["H2"] = None  # D2: H2 not built
out["H1_minus_H2_gain"] = None  # D2
out["K1_PERMz"] = cx.contrast(ds, ("H1", "PERMz-b+HANDz"), ("H1", P[1]))
out["S3_UBMz_vs_PERMz"] = cx.contrast(ds, ("H1", P[0]), ("H1", "PERMz-b+HANDz"))
kn = cx.per_night_kappa(ds, "H1", P[0]) - cx.per_night_kappa(ds, "H1", P[1])
order = np.argsort(-np.nan_to_num(kn, nan=-np.inf)); keep = np.ones(len(kn), bool); keep[order[:2]] = False
out["K2_drop_top2"] = dict(dropped=[str(cx.meta[ds]["units"][i]) for i in order[:2]], after=cx.contrast(ds, ("H1", P[0]), ("H1", P[1]), keep=keep),
                           share_positive=float(np.nanmean(kn > 0)), median=float(np.nanmedian(kn)))
out["K4_time"] = cx.contrast(ds, ("H1", "UBMz-b+HANDz+TIME"), ("H1", "HANDz+TIME"))
out["TIME_only_kappa"] = cx.point(ds, "H1", "TIME")
out["f1_H1"] = cx.f1_contrast(ds, ("H1", P[0]), ("H1", P[1]))
reps = [json.load(open(f)) for f in sorted(glob.glob(f"{RES}/null/{ds}_rep*.json"))]
if reps:
    nd = np.array([r["delta"] for r in reps]); obs = out["primary_H1"]["delta"]
    out["null"] = dict(reps=len(reps), null_mean=float(nd.mean()), null_sd=float(nd.std()), null_p95=float(np.percentile(nd, 95)),
                       p=float((1 + (nd >= obs).sum()) / (len(nd) + 1)))
rows = []
for _, c, a in analyze.fit_jobs():
    C = cx.conf(ds, c, a); kb = boot.kappa_from_conf(cx.boot_conf(ds, c, a)); f1 = boot.f1_from_conf(C.sum(0))
    rows.append(dict(ds=ds, cond=c, arm=a, kappa=cx.point(ds, c, a), ci_lo=float(np.percentile(kb, 2.5)), ci_hi=float(np.percentile(kb, 97.5)),
                     **{f"f1_{s}": float(f1[i]) for i, s in enumerate(boot.STAGES)}))
pd.DataFrame(rows).to_csv(f"{RES}/scores_boas.csv", index=False)
json.dump(out, open(f"{RES}/boas_summary.json", "w"), indent=1)
print(json.dumps({k: (v["delta"] if isinstance(v, dict) and "delta" in v else v) for k, v in out.items() if k != "f1_H1"}, indent=1, default=str))
