"""Reachability + inventory of the two pre-flighted datasets (S3 listings only)."""
import json, re, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
RAW = "https://s3.amazonaws.com/openneuro.org"
DER = "https://openneuro-derivatives.s3.amazonaws.com"

def listing(base, prefix):
    keys, token = {}, None
    while True:
        url = f"{base}/?list-type=2&prefix={prefix}" + (f"&continuation-token={token}" if token else "")
        t = subprocess.run(["curl", "-sS", "-G", f"{base}/", "--data-urlencode", "list-type=2",
                            "--data-urlencode", f"prefix={prefix}"] +
                           (["--data-urlencode", f"continuation-token={token}"] if token else []),
                           capture_output=True, text=True).stdout
        for k, s in zip(re.findall("<Key>([^<]*)</Key>", t), re.findall("<Size>([^<]*)</Size>", t)):
            keys[k] = int(s)
        m = re.findall("<NextContinuationToken>([^<]*)<", t)
        if not m: return keys
        token = m[0]

def rennes():
    inv = {}
    for ds in ("ds002336", "ds002338"):
        der = listing(RAW, f"{ds}/derivatives/")
        fp = listing(DER, f"fmriprep/{ds}-fmriprep/")
        for k in der:
            m = re.match(rf"{ds}/derivatives/(sub-xp\d+)/eeg_pp/d?_?sub-xp\d+_task-(\w+?)(?:_run-0?(\d))?_eeg_pp\.vhdr", k)
            if not m: continue
            sub, task, run = m.group(1), m.group(2), m.group(3)
            rn = f"_run-{run}" if run else ""
            stem = f"fmriprep/{ds}-fmriprep/{sub}/func/{sub}_task-{task}{rn}"
            dts, conf = f"{stem}_space-fsLR_den-91k_bold.dtseries.nii", f"{stem}_desc-confounds_timeseries.tsv"
            if dts not in fp or conf not in fp: continue
            base = k[:-5]
            files = {e: (base + "." + e, der[base + "." + e]) for e in ("vhdr", "vmrk", "dat") if base + "." + e in der}
            if len(files) < 3: continue
            files["dts"] = (dts, fp[dts]); files["conf"] = (conf, fp[conf])
            files["bold_json"] = (f"{ds}/task-{task}_bold.json", 0)
            inv.setdefault(f"{ds}:{sub}", {})[f"{task}{rn}"] = files
    return inv

def pennstate(max_sleep=2):
    ds = "ds003768"
    raw = listing(RAW, f"{ds}/sub-"); fp = listing(DER, f"fmriprep/{ds}-fmriprep/sub-")
    inv = {}
    for k in raw:
        m = re.match(rf"{ds}/(sub-\d+)/eeg/sub-\d+_task-(rest|sleep)_run-(\d)_eeg\.vhdr", k)
        if not m: continue
        sub, task, run = m.groups()
        if task == "sleep" and int(run) > max_sleep: continue
        stem = f"fmriprep/{ds}-fmriprep/{sub}/func/{sub}_task-{task}_run-{run}"
        dts, conf = f"{stem}_space-fsLR_den-91k_bold.dtseries.nii", f"{stem}_desc-confounds_timeseries.tsv"
        if dts not in fp or conf not in fp: continue
        base = k[:-5]
        files = {e: (base + "." + e, raw[base + "." + e]) for e in ("vhdr", "vmrk", "eeg") if base + "." + e in raw}
        if len(files) < 3: continue
        files["dts"] = (dts, fp[dts]); files["conf"] = (conf, fp[conf])
        files["bold_json"] = (f"{ds}/{sub}/func/{sub}_task-{task}_run-{run}_bold.json", raw.get(f"{ds}/{sub}/func/{sub}_task-{task}_run-{run}_bold.json", 0))
        inv.setdefault(f"{ds}:{sub}", {})[f"{task}_run-{run}"] = files
    stages = {k: v for k, v in raw.items() if "stage" in k.lower() or "sleep_stag" in k.lower()}
    return inv, stages

if __name__ == "__main__":
    out = {"rennes": rennes()}
    ps, stages = pennstate()
    out["pennstate"] = ps
    out["pennstate_stage_files"] = stages
    if not stages:
        out["pennstate_stage_files"] = {k: v for k, v in listing(RAW, "ds003768/sourcedata/").items() if k.endswith(".tsv")}
    (ROOT / "results").mkdir(exist_ok=True)
    json.dump(out, open(ROOT / "results" / "inventory.json", "w"), indent=0)
    for d in ("rennes", "pennstate"):
        inv = out[d]
        print(d, "people", len(inv), "runs", sum(len(v) for v in inv.values()),
              "GB", round(sum(s for r in inv.values() for f in r.values() for _, s in f.values()) / 1e9, 1))
    print("stage files", len(out["pennstate_stage_files"]), list(out["pennstate_stage_files"])[:3])
