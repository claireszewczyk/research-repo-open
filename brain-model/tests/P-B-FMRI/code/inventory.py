"""List fMRIPrep derivative files on the OpenNeuro S3 bucket and pick eligible subjects (metadata only)."""
import re, subprocess, json, sys, collections
B = "https://s3.amazonaws.com/openneuro.org"
TASKS = {"ds002790": ["restingstate", "workingmemory", "stopsignal", "emomatching"],
         "ds002785": ["anticipation", "emomatching", "gstroop", "workingmemory"]}
def ls(prefix):
    out, token = [], None
    while True:
        u = f"{B}?list-type=2&prefix={prefix}&max-keys=1000" + (f"&continuation-token={token}" if token else "")
        x = subprocess.run(["curl", "-sSf", "-G", B, "--data-urlencode", "list-type=2", "--data-urlencode", f"prefix={prefix}", "--data-urlencode", "max-keys=1000"] + (["--data-urlencode", f"continuation-token={token}"] if token else []), capture_output=True, text=True, check=True).stdout
        out += re.findall(r"<Key>([^<]+)</Key><LastModified>[^<]+</LastModified><ETag>[^<]+</ETag><Size>(\d+)", x)
        m = re.search(r"<NextContinuationToken>([^<]+)", x)
        if not m: return out
        token = m.group(1)
inv = {}
for ds, tasks in TASKS.items():
    keys = dict(ls(f"{ds}/derivatives/fmriprep/sub-"))
    raw = dict(ls(f"{ds}/sub-"))
    subs = sorted({re.search(r"(sub-\d+)", k).group(1) for k in keys})
    ok = []
    for s in subs:
        need = {}
        for t in tasks:
            base = f"{ds}/derivatives/fmriprep/{s}/func/{s}_task-{t}_acq-seq_"
            files = {"vol": base + "space-MNI152NLin2009cAsym_desc-preproc_bold.nii.gz",
                     "L": base + "space-fsaverage5_hemi-L.func.gii", "R": base + "space-fsaverage5_hemi-R.func.gii",
                     "conf": base + "desc-confounds_regressors.tsv"}
            if t != "restingstate":
                files["events"] = f"{ds}/{s}/func/{s}_task-{t}_acq-seq_events.tsv"
            if all(f in keys or f in raw for f in files.values()):
                need[t] = {k: [f, int(keys.get(f) or raw.get(f))] for k, f in files.items()}
        if len(need) == len(tasks):
            ok.append(s); inv.setdefault(ds, {})[s] = need
    print(ds, "subjects with derivatives:", len(subs), "with all", len(tasks), "runs:", len(ok))
json.dump(inv, open("results/inventory.json", "w"))
