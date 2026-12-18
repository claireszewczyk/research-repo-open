"""Pre-flight: every unit reachable, readable, with labels. Writes results/preflight.json."""
import glob, json, os, sys
import numpy as np, pandas as pd, pyarrow.parquet as pq
D = "DATA_DIR/data"; rep = {}
# HMC
recs = {}
for p in sorted(glob.glob(f"{D}/hmc/train-*.parquet")):
    t = pq.read_table(p, columns=["recording", "stage", "n_samples"]).to_pandas()
    for r, g in t.groupby("recording"):
        recs[r] = dict(shard=os.path.basename(p), n=len(g), stages=g.stage.value_counts().to_dict(), short=int((g.n_samples < 7680).sum()))
rep["hmc"] = dict(n_units=len(recs), units=recs, schema=pq.read_schema(p).names)
# ds007181
z = {}
for f in sorted(glob.glob(f"{D}/ds007181/sub-*/eeg/*_events.tsv")):
    ev = pd.read_csv(f, sep="\t"); edf = f.replace("_events.tsv", "_eeg.edf")
    import mne
    raw = mne.io.read_raw_edf(edf, preload=False, verbose=False)
    z[f.split("/")[-3]] = dict(n=len(ev), stages=ev.stage.value_counts().to_dict(), sfreq=raw.info["sfreq"],
        dur_h=raw.n_times / raw.info["sfreq"] / 3600, last_onset_h=float(ev.onset.max()) / 3600,
        has=all(c in raw.ch_names for c in ["F4-M1", "C3-M2", "C4-M1", "O2-M1"]))
rep["zan"] = dict(n_units=len(z), units=z)
# ds004148
e = {}
for s in sorted(glob.glob(f"{D}/ds004148/sub-*")):
    u = os.path.basename(s); sizes = {}
    for t in ["eyesclosed", "eyesopen", "mathematic", "memory", "music"]:
        f = f"{s}/ses-session1/eeg/{u}_ses-session1_task-{t}_eeg.eeg"
        sizes[t] = os.path.getsize(f) if os.path.exists(f) else 0
    e[u] = sizes
rep["eyes"] = dict(n_units=len(e), units=e, bad=[u for u, v in e.items() if min(v.values()) < 1e6])
# ds004362
m = {}
for s in sorted(glob.glob(f"{D}/ds004362/sub-*")):
    u = os.path.basename(s); c = {}
    for r in (4, 8, 12):
        f = f"{s}/eeg/{u}_task-motion_run-{r}_events.tsv"
        if os.path.exists(f):
            ev = pd.read_csv(f, sep="\t"); c[r] = ev.value.value_counts().to_dict()
    m[u] = c
rep["mi"] = dict(n_units=len(m), units=m)
os.makedirs("DATA_DIR/w6/results", exist_ok=True)
json.dump(rep, open("DATA_DIR/w6/results/preflight.json", "w"), indent=1, default=str)
print("hmc", len(recs), "zan", len(z), "eyes", len(e), "bad", rep["eyes"]["bad"], "mi", len(m))
print("hmc stage totals", pd.DataFrame([v["stages"] for v in recs.values()]).sum().to_dict())
print("zan", {k: (v["sfreq"], round(v["dur_h"],1), round(v["last_onset_h"],1), v["has"], v["stages"]) for k, v in list(z.items())[:20]})
print("mi sample", list(m.items())[:2])
