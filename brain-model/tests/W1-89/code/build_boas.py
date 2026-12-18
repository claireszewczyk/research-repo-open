"""BOAS (ds005555) night -> per-window features + consensus stage. Usage: build_boas.py sub-N"""
import sys, os, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib, embed_util, mne
sub = sys.argv[1]
D = os.environ.get("BOAS_DIR", "DATA_DIR/data/boas"); C = os.environ.get("CACHE", "DATA_DIR/work/cache")
out = f"{C}/boas_{sub}.npz"
if os.path.exists(out): sys.exit(0)
raw = mne.io.read_raw_edf(f"{D}/{sub}_task-Sleep_acq-psg_eeg.edf", include=["PSG_" + c for c in lib.CH], preload=True)
raw.reorder_channels(["PSG_" + c for c in lib.CH]); raw.resample(200.0)
data = lib.car(raw.get_data() * 1e6); sf = raw.info["sfreq"]; dur = data.shape[1] / sf
ev = pd.read_csv(f"{D}/{sub}_task-Sleep_acq-psg_events.tsv", sep="\t")
# Stage key 0=W 1=N1 2=N2 3=N3 4=R (8 = unscored, dropped); verified by spectral sanity check in analysis.py
ev = ev[ev.stage_hum.isin([0, 1, 2, 3, 4])].reset_index(drop=True)
ev = ev[ev.onset + 19 <= dur]
rng = np.random.default_rng(int(sub.split("-")[1]))
cap = {0: 120, 1: 10**6, 2: 100, 3: 100, 4: 100}       # keep all N1; cap the others per night
keep = []
for st, g in ev.groupby("stage_hum"):
    idx = g.index.values
    keep += list(idx if len(idx) <= cap[st] else rng.choice(idx, cap[st], replace=False))
ev = ev.loc[sorted(keep)]
starts = (ev.onset.values + 11.0).astype(float)          # 8-s window centred in the 30-s epoch
f = embed_util.features(data, sf, starts)
pid = pd.read_csv(f"{D}/participants.tsv", sep="\t").set_index("participant_id").loc[sub, "pid"]
lib.atomic_save(out, stage=ev.stage_hum.values.astype(np.int8), t=starts.astype(np.float32),
                pid=np.array(int(pid)), **f)
print(sub, len(starts), np.bincount(ev.stage_hum.values, minlength=5))
