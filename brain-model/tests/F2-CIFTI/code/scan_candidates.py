"""Pre-flight: scan openneuro-derivatives fMRIPrep datasets for subject count, tasks and CIFTI-91k availability."""
import re, sys, json, urllib.request, urllib.parse
from concurrent.futures import ThreadPoolExecutor
B = "https://openneuro-derivatives.s3.amazonaws.com/"
def ls(prefix, delim="/"):
    keys, pre, tok = [], [], None
    while True:
        q = {"list-type": "2", "prefix": prefix}
        if delim: q["delimiter"] = delim
        if tok: q["continuation-token"] = tok
        x = urllib.request.urlopen(B + "?" + urllib.parse.urlencode(q), timeout=60).read().decode()
        keys += re.findall(r"<Key>([^<]*)</Key><LastModified>[^<]*</LastModified><ETag>[^<]*</ETag><Size>(\d+)", x)
        pre += re.findall(r"<Prefix>([^<]*/)</Prefix>", x)
        m = re.search(r"<NextContinuationToken>([^<]*)", x)
        if not m: break
        tok = m.group(1)
    return keys, [p for p in pre if p != prefix]
def one(ds):
    try:
        root = f"fmriprep/{ds}-fmriprep/"
        _, pre = ls(root)
        subs = [p for p in pre if re.search(r"/sub-[^/]+/$", p)]
        if not subs: return ds, dict(n=0)
        s = subs[len(subs) // 2]
        keys, pre2 = ls(s, delim=None)
        dts = [k for k, _ in keys if k.endswith("dtseries.nii")]
        fs5 = [k for k, _ in keys if "fsaverage5" in k and k.endswith(".func.gii")]
        tasks = sorted({re.search(r"task-([^_]+)", k).group(1) for k, _ in keys if "desc-preproc_bold.nii.gz" in k and "task-" in k})
        nruns = len({re.sub(r"_space-.*", "", k) for k, _ in keys if "desc-preproc_bold.nii.gz" in k})
        return ds, dict(n=len(subs), tasks=tasks, runs_sub=nruns, cifti=len(dts), fs5=len(fs5) // 2, sample=s)
    except Exception as e:
        return ds, dict(err=str(e))
dss = [l.strip().split("/")[1].replace("-fmriprep", "") for l in open(sys.argv[1]) if l.count("/") == 2]
with ThreadPoolExecutor(16) as ex:
    res = dict(ex.map(one, dss))
json.dump(res, open(sys.argv[2], "w"), indent=1)
for ds, r in sorted(res.items()):
    if r.get("n", 0) >= 10 and len(r.get("tasks", [])) >= 3:
        print(ds, r["n"], r["runs_sub"], "cifti", r["cifti"], "fs5", r["fs5"], ",".join(r["tasks"]))
