"""Per recording: departure/control pairs -> UBM processor windows (4 x 8 s per 30-s segment) +
reference windows (one 8-s window per 30-s tile, label-free) + HAND per segment and per tile.
Also an EOG-regressed copy of the windows (kill test K1a). One fresh process per recording.
usage: build_win.py <rec_id> <events.tsv path>
"""
import os, sys, json
import numpy as np
from scipy import signal
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from w3lib import *  # noqa
from events import select, read_events, PRE

rid, evp = sys.argv[1], sys.argv[2]
out = f"{WIN}/{rid}.npz"
if os.path.exists(out):
    print("exists", rid); sys.exit(0)
z = np.load(f"{REC}/{rid}.npz", allow_pickle=False)
info = json.loads(str(z["info"]))
names = info["targets"]
eeg = z["eeg"].astype(np.float64)          # (C, T) µV, avg-ref, 200 Hz
veog, heog = z["veog"].astype(np.float64), z["heog"].astype(np.float64)
veh = {c: z[c].astype(np.float64) for c in VEH}
Tn = eeg.shape[1]

sel = select(evp)
on, val = read_events(evp)
pert = np.sort(on[[v in ("1111", "1121") for v in val]])
pairs = sel["pairs"]
ends = [p[0] for p in pairs] + [p[1] for p in pairs]
labels = [1] * len(pairs) + [0] * len(pairs)
pair_id = list(range(len(pairs))) * 2
tiles = np.arange(sel["t0"] + 60 + PRE, sel["t1"], PRE)  # reference tile ends (label-free)
tiles = tiles[tiles * FS <= Tn]

# ---------- HAND signals
sos_hp = signal.butter(4, 0.5, "hp", fs=FS, output="sos")
eeg_h = signal.sosfiltfilt(sos_hp, eeg, axis=-1)
b, a = signal.iirnotch(60.0, 30.0, fs=FS)
eeg_h = signal.filtfilt(b, a, eeg_h, axis=-1)
sos_eog = signal.butter(2, [0.1, 10.0], "bp", fs=FS, output="sos")
ve = signal.sosfiltfilt(sos_eog, veog); he = signal.sosfiltfilt(sos_eog, heog)
from scipy import stats
# D1 (03_deviations.md): polarity fixed by electrode convention (UVEOG-LVEOG, blinks positive);
# the pre-registered skewness rule flipped the sign when large eye-movement artefacts dominated (sub-01).
mad = np.median(np.abs(ve - np.median(ve))) * 1.4826
veog_thr = float(np.median(ve) + 4 * mad)

def seg_hand(e):
    i0, i1 = int(round((e - PRE) * FS)), int(round(e * FS))
    seg = dict(eeg=eeg_h[:, i0:i1], veog=ve[i0:i1], heog=he[i0:i1], **{c: veh[c][i0:i1] for c in VEH})
    prev = pert[pert < e]
    n_p = int(((pert >= e - PRE) & (pert < e)).sum())
    since = float(min(60.0, e - prev[-1])) if len(prev) else 60.0
    return hand_segment(seg, names, veog_thr, (e - sel["t0"]) / 60.0, n_p, since)

H = np.stack([seg_hand(e) for e in ends]) if ends else np.zeros((0, len(HAND_NAMES)))
Href = np.stack([seg_hand(e) for e in tiles])
# EOG activity per segment for gating (K1b): VEOG+HEOG 0.1-10 Hz RMS
def eog_act(e):
    i0, i1 = int(round((e - PRE) * FS)), int(round(e * FS))
    return float(np.sqrt((ve[i0:i1] ** 2).mean() + (he[i0:i1] ** 2).mean()))
eog_seg = np.array([eog_act(e) for e in ends]); eog_ref = np.array([eog_act(e) for e in tiles])

# ---------- UBM processor windows
import mne
mne.set_log_level("ERROR")
def make_raw(x):
    raw = mne.io.RawArray(x * 1e-6, mne.create_info(list(names), FS, "eeg"))
    raw.set_montage("standard_1020")
    return raw
offs = [-30.0, -22.0, -14.0, -8.0]
w_starts = [e + o for e in ends for o in offs]
r_starts = [e - PRE for e in tiles]
proc = processor("small")
def windows(x):
    out = proc(make_raw(x), starts=w_starts + r_starts, duration=8.0)
    return out["x"].numpy().astype(np.float16), out["channel_positions"][0].numpy().astype(np.float32)
X, pos = windows(eeg)
# EOG-regressed EEG (per-recording least squares on high-passed signals)
R = np.vstack([signal.sosfiltfilt(sos_hp, veog), signal.sosfiltfilt(sos_hp, heog)])
beta = np.linalg.lstsq(R.T, eeg_h.T, rcond=None)[0]           # (2, C)
Xreg, _ = windows(eeg - (beta.T @ R))
nseg = len(ends)
atomic_savez(out, X=X, Xreg=Xreg, pos=pos, n_seg_win=nseg * 4, H=H, Href=Href, labels=np.array(labels),
             pair_id=np.array(pair_id), ends=np.array(ends), tiles=tiles, eog_seg=eog_seg, eog_ref=eog_ref,
             names=np.array(names), veog_thr=veog_thr)
print(json.dumps(dict(rid=rid, n_pairs=len(pairs), n_tiles=len(tiles), X=list(X.shape), nan=int(np.isnan(X.astype(np.float32)).sum()))))
