"""package.py: make the upload copy. Packs every run's validation/test probabilities into one compact file
(probabilities quantised to uint8, p*255; row indices stored once per split), concatenates the per-run training
logs, and writes W5_light_finetuning_sleep.zip (code, docs, results without the large per-run files)."""
import glob
import json
import os
import zipfile

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = f"{ROOT}/results"
out = {}
splits = {}
for f in sorted(glob.glob(f"{R}/runs/*.npz")):
    rid = os.path.basename(f)[:-4]
    z = np.load(f)
    st, fo = rid.split("_")[:2]
    key = f"{st}_{fo}"
    if key not in splits:
        splits[key] = 1
        out[f"idx_va__{key}"] = z["va"].astype(np.int32); out[f"idx_te__{key}"] = z["te"].astype(np.int32)
    out[f"pva__{rid}"] = np.round(z["p_va"] * 255).astype(np.uint8)
    out[f"pte__{rid}"] = np.round(z["p_te"] * 255).astype(np.uint8)
    if "hist" in z.files:
        out[f"hist__{rid}"] = np.array(str(z["hist"]))
np.savez_compressed(f"{R}/oof_probs_u8.npz", **out)
with open(f"{R}/training_logs.txt", "w") as g:
    for f in sorted(glob.glob(f"{R}/logs/*.log")):
        lines = [l for l in open(f) if not ("Warning" in l or "WARNING" in l or "warn" in l)]
        g.write(f"===== {os.path.basename(f)}\n"); g.writelines(lines)
keep = ["README.md", "verdict.md", "dinner_version.md"] + sorted(glob.glob("docs/*", root_dir=ROOT)) + \
       sorted(glob.glob("code/*", root_dir=ROOT)) + \
       ["results/summary.json", "results/units.json", "results/build_log.txt", "results/oof_probs_u8.npz",
        "results/training_logs.txt", "results/s3_ds005555.tsv", "results/s3_ds007181.tsv", "results/s3_ds005207.tsv",
        "results/summary_dry.json", "results/analyze_log.txt"]
zp = f"{ROOT}/W5_light_finetuning_sleep.zip"
with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as zf:
    for k in keep:
        p = f"{ROOT}/{k}"
        if os.path.isfile(p) and "__pycache__" not in k:
            zf.write(p, f"W5_light_finetuning_sleep/{k}")
print("oof", os.path.getsize(f"{R}/oof_probs_u8.npz"), "logs", os.path.getsize(f"{R}/training_logs.txt"), "zip", os.path.getsize(zp))
