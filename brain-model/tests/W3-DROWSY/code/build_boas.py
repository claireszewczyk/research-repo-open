"""Sleep-probe training data (ds005555 BOAS PSG, human stages). One fresh process per person.
6 channels F3 F4 C3 C4 O1 O2, common average over the 6, 8-s windows at epoch onset + 11 s,
caps W 120 / N1 all / N2 100 / N3 100 / REM 100 (as CHECK #89). Stage codes 0 W, 1 N1, 2 N2, 3 N3, 4 REM.
usage: build_boas.py sub-N"""
import os, sys, json, subprocess
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from w3lib import *  # noqa
import mne
mne.set_log_level("ERROR")
sub = sys.argv[1]; out = f"{EMB}/boas_{sub}.npz"
if os.path.exists(out): sys.exit(0)
d = f"{DATA}/boas"; os.makedirs(d, exist_ok=True)
for f in (f"{sub}_task-Sleep_acq-psg_eeg.edf", f"{sub}_task-Sleep_acq-psg_events.tsv"):
    if not os.path.exists(f"{d}/{f}"):
        subprocess.run(["curl", "-s", "-f", "--retry", "3", "-o", f"{d}/{f}", f"{S3}/ds005555/{sub}/eeg/{f}"], check=True)
raw = mne.io.read_raw_edf(f"{d}/{sub}_task-Sleep_acq-psg_eeg.edf", include=["PSG_" + c for c in SLEEP_CH], preload=True)
raw.reorder_channels(["PSG_" + c for c in SLEEP_CH]).rename_channels({"PSG_" + c: c for c in SLEEP_CH})
raw.resample(FS)
x = raw.get_data(); x = x - x.mean(0, keepdims=True)
raw = mne.io.RawArray(x, mne.create_info(SLEEP_CH, FS, "eeg")); raw.set_montage("standard_1020")
dur = x.shape[1] / FS
ev = pd.read_csv(f"{d}/{sub}_task-Sleep_acq-psg_events.tsv", sep="\t")
ev = ev[ev.stage_hum.isin([0, 1, 2, 3, 4]) & (ev.onset + 19 <= dur)]
rng = np.random.default_rng(int(sub.split("-")[1])); cap = {0: 120, 1: 10 ** 6, 2: 100, 3: 100, 4: 100}; keep = []
for st, g in ev.groupby("stage_hum"):
    idx = g.index.values; keep += list(idx if len(idx) <= cap[st] else rng.choice(idx, cap[st], replace=False))
ev = ev.loc[sorted(keep)]
inp = processor("small")(raw, starts=list(ev.onset.values + 11.0), duration=8.0)
X = inp["x"].numpy(); pos = inp["channel_positions"][0].numpy()
mu, _ = embed(X, pos, "small", False)
# label sanity: relative delta (1-4 Hz) per stage from the same windows
from scipy import signal as sg
f_, p_ = sg.welch(X, fs=FS, nperseg=400, axis=-1); rel = (p_[..., (f_ >= 1) & (f_ < 4)].sum(-1) / p_[..., (f_ >= 1) & (f_ < 30)].sum(-1)).mean(1)
atomic_savez(out, mu=mu.astype(np.float32), stage=ev.stage_hum.values.astype(np.int8), reldelta=rel.astype(np.float32))
for f in os.listdir(d):
    if f.startswith(sub + "_"): os.remove(f"{d}/{f}")
print(sub, len(ev), np.bincount(ev.stage_hum.values, minlength=5).tolist())
