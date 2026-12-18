"""Build seizure / non-seizure single-channel windows for one subject (run as a fresh process per subject).
usage: build_real.py <ds003029|ds004100> <sub-xxx>   -> DATA_DIR/data/work/<ds>/<sub>.npz"""
import os
import shutil
import subprocess
import sys
import zlib

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib  # noqa: E402
import soz  # noqa: E402

B = "https://s3.amazonaws.com/openneuro.org"
ds, sub = sys.argv[1], sys.argv[2]
OUT = f"{lib.WORK}/{ds}/{sub}.npz"
if os.path.exists(OUT):
    print("exists", OUT)
    sys.exit(0)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
RAW = f"{lib.DATA}/raw/{ds}/{sub}"
os.makedirs(RAW, exist_ok=True)

surv = pd.read_csv(f"{lib.W2}/results/label_survey.tsv", sep="\t")
surv = surv[(surv.ds == ds) & (surv["sub"] == sub)].sort_values("run")
keys = pd.read_csv(f"{lib.W2}/results/{ds}_keys.tsv", sep="\t", header=None, names=["key", "size"])
pkey = soz.sub_key(sub)
centre = "HUP" if ds == "ds004100" else {"jh": "JHH", "pt": "NIH", "umf": "UMF", "ummc": "UMMC"}[
    "".join(c for c in pkey if c.isalpha())]
table = soz.soz_ds003029() if ds == "ds003029" else None

if ds == "ds003029":
    runs = surv[(surv.task == "ictal") & surv.onset.notna()]
else:
    runs = pd.concat([surv[(surv.task == "ictal") & surv.onset.notna()].head(3), surv[surv.task == "interictal"].head(2)])

log = []
rows = dict(x=[], y=[], kind=[], run=[], start=[], ch=[], win=[])
for r in runs.itertuples():
    base_meta = f"{lib.DATA}/meta/{ds}/{sub}/ses-presurgery/ieeg/{r.run}"
    ch_df = pd.read_csv(base_meta + "_channels.tsv", sep="\t")
    chans = sorted(soz.soz_channels(ds, sub, ch_df, table))
    if not chans:
        log.append(f"{r.run}: no SOZ channels"); continue
    rng = np.random.default_rng(zlib.crc32(pkey.encode()))
    if len(chans) > 10:
        chans = sorted(rng.choice(chans, 10, replace=False).tolist())
    dur = float(r.dur)
    starts, ys, kinds = [], [], []
    if r.task == "ictal":
        on = float(r.onset)
        end = min(float(r.offset) if pd.notna(r.offset) else on + 30.0, on + 60.0, dur)
        s = np.arange(on, end - 8.0 + 1e-6, 4.0)
        starts += s.tolist(); ys += [1] * len(s); kinds += ["ictal"] * len(s)
        if ds == "ds003029":
            s = np.arange(0.0, on - 23.0 + 1e-6, 4.0)
            starts += s.tolist(); ys += [0] * len(s); kinds += ["preictal"] * len(s)
    else:
        s = np.arange(0.0, dur - 8.0 + 1e-6, 16.0)[:18]
        starts += s.tolist(); ys += [0] * len(s); kinds += ["interictal"] * len(s)
    if not starts:
        log.append(f"{r.run}: no windows"); continue
    # download signal files for this run
    want = keys[keys.key.str.contains(r.run + "_ieeg.") & ~keys.key.str.endswith(".json")]
    files = []
    for k, size in zip(want.key, want["size"]):
        dst = f"{RAW}/{os.path.basename(k)}"
        for attempt in range(4):
            subprocess.run(["curl", "-s", "--retry", "3", "-o", dst, f"{B}/{k}"], check=False)
            if os.path.exists(dst) and os.path.getsize(dst) == size:
                break
        else:
            log.append(f"{r.run}: download failed {k}")
        files.append(dst)
    import mne
    mne.set_log_level("ERROR")
    try:
        vh = [f for f in files if f.endswith(".vhdr")]
        ed = [f for f in files if f.endswith(".edf")]
        raw = mne.io.read_raw_brainvision(vh[0], preload=False) if vh else mne.io.read_raw_edf(ed[0], preload=False)
        missing = [c for c in chans if c not in raw.ch_names]
        chans = [c for c in chans if c in raw.ch_names]
        if missing:
            log.append(f"{r.run}: channels missing in file {missing}")
        raw.pick(chans).load_data()
        data = raw.get_data()
        sf = raw.info["sfreq"]
        flat = data.std(1) == 0
        if flat.any():
            log.append(f"{r.run}: flat channels dropped {np.array(chans)[flat].tolist()}")
            data, chans = data[~flat], [c for c, f in zip(chans, flat) if not f]
        info = mne.create_info(lib.DUMMY[:len(chans)], sf, "eeg")
        raw2 = mne.io.RawArray(data, info, verbose=False)
        raw2.set_montage("standard_1020")
        tmax = raw2.times[-1]
        keep = [i for i, s in enumerate(starts) if s + 8.0 <= tmax]
        starts, ys, kinds = [starts[i] for i in keep], [ys[i] for i in keep], [kinds[i] for i in keep]
        x = lib.preprocess(raw2, starts)  # (W, C, 1600)
    except Exception as e:  # noqa: BLE001
        log.append(f"{r.run}: read/preprocess failed {e!r}")
        continue
    finally:
        for f in files:
            if os.path.exists(f):
                os.remove(f)
    W, Cn, _ = x.shape
    rows["x"].append(x.reshape(W * Cn, -1))
    rows["y"] += np.repeat(ys, Cn).tolist()
    rows["kind"] += np.repeat(kinds, Cn).tolist()
    rows["run"] += [r.run] * (W * Cn)
    rows["start"] += np.repeat(starts, Cn).tolist()
    rows["ch"] += list(chans) * W
    rows["win"] += np.repeat([f"{r.run}@{s:.2f}" for s in starts], Cn).tolist()
    log.append(f"{r.run}: {W} windows x {Cn} ch, seizure={sum(ys)} sf={sf}")

shutil.rmtree(RAW, ignore_errors=True)
if rows["x"]:
    lib.atomic_savez(OUT, x=np.concatenate(rows["x"]).astype(np.float32), y=np.array(rows["y"], np.int8),
                     kind=np.array(rows["kind"]), run=np.array(rows["run"]), start=np.array(rows["start"]),
                     ch=np.array(rows["ch"]), win=np.array(rows["win"]), patient=np.array(pkey),
                     centre=np.array(centre), log=np.array(log))
else:
    lib.atomic_savez(OUT, x=np.zeros((0, 1600), np.float32), y=np.zeros(0, np.int8), kind=np.array([]),
                     run=np.array([]), start=np.array([]), ch=np.array([]), win=np.array([]),
                     patient=np.array(pkey), centre=np.array(centre), log=np.array(log))
print(sub, "\n  " + "\n  ".join(log), flush=True)
