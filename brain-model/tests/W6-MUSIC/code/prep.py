"""Per-subject preprocessing (fresh process per subject). Recording unit = the official per-song
session file (ses-N = song N; song starts 10.0 s into the file). Each file is processed separately
(the UBM processor's whole-recording scaling sees one file). Label-free except for the song id.
Usage: prep.py sub-001"""
import sys, os, numpy as np, pandas as pd, soundfile as sf, mne
from scipy import signal
sys.path.insert(0, os.path.dirname(__file__))
from w6lib import *
mne.set_log_level("ERROR")
sub = sys.argv[1]
OUT = f"{CACHE}/prep_{sub}.npz"
if os.path.exists(OUT): sys.exit(0)
ONSET = 10.0
wavdur = {k: sf.info(f"{DATA}/audio/{k}.wav").duration for k in range(1, 13)}

def load(path):
    r = mne.io.read_raw_eeglab(path, preload=True)
    r.rename_channels({"E129": "Cz"}); r.set_montage(mne.channels.make_standard_montage("GSN-HydroCel-129"))
    return r

acc = {k: [] for k in ["x", "starts", "wsong", "wk", "pc8", "emg8", "pc4", "ts10"]}
env, reclev, drift, erp, meta = {}, [], [], [], []
pos = pick = None
for k in range(1, 13):
    raw = load(f"{DATA}/ses/{sub}_song-{k:02d}.set"); sfs = raw.info["sfreq"]
    # K4 drift proxy (time-in-session): per-channel DC offset and 0.02-0.2 Hz power of the unfiltered file
    dc = raw.get_data() * 1e6
    f, p = signal.welch(dc - dc.mean(1, keepdims=True), fs=sfs, nperseg=int(50 * sfs), axis=-1)
    raw.set_eeg_reference("average")
    if pick is None: pick = gsn_pick32(raw)
    raw32 = raw.copy().pick(pick)
    d32 = raw32.get_data() * 1e6
    drift.append(np.concatenate([d32.mean(1) / 1000.0, np.log(p[[raw.ch_names.index(c) for c in pick]][:, (f >= 0.02) & (f < 0.2)].sum(1) + 1e-9)]))
    d = wavdur[k]; nwin = int((d - WIN) // HOP) + 1
    starts = ONSET + HOP * np.arange(nwin)
    out = processor()(raw32, starts=[float(t) for t in starts], duration=WIN)
    acc["x"].append(out["x"].numpy().astype(np.float32)); pos = out["channel_positions"][0].numpy().astype(np.float32)
    h = raw32.copy().filter(0.5, 95.0).notch_filter([50.0, 100.0] if sfs > 220 else [50.0]).resample(FS)
    H = h.get_data() * 1e6
    n8, n4 = int(WIN * FS), int(WIN * FS / 2); idx = (starts * FS).round().astype(int)
    W8 = np.stack([H[:, i:i + n8] for i in idx])
    acc["pc8"].append(per_channel(W8)); acc["emg8"].append(emg_block(W8)); acc["pc4"].append(per_channel(W8[:, :, :n4]))
    H18 = bp(H, 1, 8, FS)
    H10 = signal.resample_poly(H18, 1, 20, axis=-1)
    acc["ts10"].append(np.stack([H10[:, i // 20:i // 20 + 40] for i in idx]).astype(np.float32))
    H50 = signal.resample_poly(H18, 1, 4, axis=-1)
    env[f"env_s{k}"] = H50[:, int(ONSET * 50): int((ONSET + d) * 50)].astype(np.float32)
    j0 = int(ONSET * FS); seg = H[:, j0:j0 + int(d * FS)]
    lv = np.log(seg[:, : (seg.shape[1] // 200) * 200].reshape(32, -1, 200).var(-1) + 1e-9)
    reclev.append(np.concatenate([np.median(lv, 1), np.subtract(*np.percentile(lv, [75, 25], 1))]))
    erp.append(H18[:, j0 - int(0.5 * FS): j0 + int(0.8 * FS)])
    acc["starts"].append(starts); acc["wsong"].append(np.full(nwin, k)); acc["wk"].append(np.arange(nwin))
    meta.append(dict(song=k, sfreq=sfs, file_len=raw.n_times / sfs, wav_dur=d, nwin=nwin))
arr = {k: np.concatenate(v) for k, v in acc.items()}
atomic_savez(OUT, pos=pos, pick=np.array(pick), reclev=np.array(reclev, np.float32), drift=np.array(drift, np.float32),
             erp=np.array(erp, np.float32), **arr, **env)
atomic_json(f"{CACHE}/meta_{sub}.json", meta)
print(sub, "ok", arr["x"].shape, flush=True)
