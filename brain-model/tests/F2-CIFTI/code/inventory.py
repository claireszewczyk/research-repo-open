"""Inventory: eligible subjects and file sizes for the F2 datasets (S3 listings only, no BOLD read)."""
import json, re, urllib.request, urllib.parse
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
DER = "https://openneuro-derivatives.s3.amazonaws.com/"
RAW = "https://s3.amazonaws.com/openneuro.org/"
# dataset -> {class: [run entity strings as they appear in the fMRIPrep file names]}
SPEC = {
    "ds000009": {"balloonanalogrisktask": ["task-balloonanalogrisktask"], "discounting": ["task-discounting"],
                 "emotionalregulation": ["task-emotionalregulation_run-1", "task-emotionalregulation_run-2"],
                 "stopsignal": ["task-stopsignal_run-1", "task-stopsignal_run-2"]},
    "ds001242": {"fearlearning": ["task-fearlearning"], "ppalocalizer": ["task-ppalocalizer"],
                 "spatialdetection": [f"task-spatialdetection_run-0{i}" for i in range(1, 6)]},
    "ds001748": {"autobio": ["task-autobio"], "episodic": ["task-episodic"], "semantic": ["task-semantic"]},
}
FS5 = {"ds000009"}  # also list fsaverage5 GIFTIs (native-vs-resampled secondary)

def ls(base, prefix):
    out, tok = {}, None
    while True:
        q = {"list-type": "2", "prefix": prefix}
        if tok: q["continuation-token"] = tok
        x = urllib.request.urlopen(base + "?" + urllib.parse.urlencode(q), timeout=120).read().decode()
        for k, s in re.findall(r"<Key>([^<]*)</Key><LastModified>[^<]*</LastModified><ETag>[^<]*</ETag><Size>(\d+)", x):
            out[k] = int(s)
        m = re.search(r"<NextContinuationToken>([^<]*)", x)
        if not m: return out
        tok = m.group(1)

def raw_events_key(ds, sub, ent):
    # raw BIDS names may zero-pad runs differently from fMRIPrep's
    task = re.search(r"task-[^_]+", ent).group(0)
    run = re.search(r"run-0*(\d+)", ent)
    return task, (int(run.group(1)) if run else None)

inv = {}
for ds, classes in SPEC.items():
    der = ls(DER, f"fmriprep/{ds}-fmriprep/sub-")
    raw = {k: s for k, s in ls(RAW, f"{ds}/sub-").items() if k.endswith("_events.tsv")}
    rawidx = {}
    for k in raw:
        sub = k.split("/")[1]; t = re.search(r"task-[^_]+", k).group(0); r = re.search(r"run-0*(\d+)", k)
        rawidx[(sub, t, int(r.group(1)) if r else None)] = k
    subs = sorted({k.split("/")[2] for k in der})
    inv[ds] = {}
    for sub in subs:
        entry, ok = {}, True
        for cls, ents in classes.items():
            for ent in ents:
                base = f"fmriprep/{ds}-fmriprep/{sub}/func/{sub}_{ent}"
                f = {"cifti": base + "_space-fsLR_den-91k_bold.dtseries.nii", "conf": base + "_desc-confounds_timeseries.tsv"}
                if ds in FS5:
                    f["L"] = base + "_hemi-L_space-fsaverage5_bold.func.gii"; f["R"] = base + "_hemi-R_space-fsaverage5_bold.func.gii"
                if not all(v in der for v in f.values()):
                    ok = False; break
                t, r = raw_events_key(ds, sub, ent)
                ev = rawidx.get((sub, t, r)) or (rawidx.get((sub, t, 1)) if r is None else None)
                files = {k: [DER + v, der[v]] for k, v in f.items()}
                if ev: files["events"] = [RAW + ev, raw[ev]]
                elif ds == "ds001242" and "ppalocalizer" in ent:
                    ok = False; break  # T2 needs these events
                entry[ent] = {"class": cls, "files": files}
            if not ok: break
        if ok: inv[ds][sub] = entry
    print(ds, "derivative subjects", len(subs), "eligible", len(inv[ds]))
(ROOT / "results").mkdir(exist_ok=True)
json.dump(inv, open(ROOT / "results" / "inventory.json", "w"), indent=0)
