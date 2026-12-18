"""Shared machinery for W2 #77 (human motor probe -> macaque ECoG). See docs/preregistration.md."""
import json
import os
import re
import sys
import warnings

import numpy as np
from scipy import signal

warnings.filterwarnings("ignore")
DATA = "DATA_DIR/data"
RAW = f"{DATA}/raw"
WORK = f"{DATA}/w2work"
os.makedirs(WORK, exist_ok=True)
WIN = 2.0
SLOTS = ["FC3", "C3", "CP3", "C5", "FC5", "CP5", "FC4", "C4", "CP4", "C6", "FC6", "CP6"]
# Pre-registered macaque mapping M0 (docs/preregistration.md section 3)
M0 = [("CH13", "FC3"), ("CH06", "C3"), ("CH02", "CP3"), ("CH08", "C5"),
      ("CH29", "FC4"), ("CH22", "C4"), ("CH18", "CP4"), ("CH24", "C6")]
MAC_CH = [f"CH{i:02d}" for i in range(1, 33) if i not in (11, 27)]  # 30 non-reference contacts
HAND_TARGETS = np.array([[-38.0, -22.0, 56.0], [38.0, -22.0, 56.0]])
HAND_NAMES = ["d", "th", "mu", "beta", "lowg", "hg", "hg2", "rel_beta", "rel_hg", "logvar", "linelen",
              "hj_mob", "hj_comp", "slope"]


def atomic_save(path, **arrs):
    tmp = path + ".tmp.npz"
    np.savez(tmp, **arrs)
    os.replace(tmp, path)


def atomic_json(path, obj):
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(obj, f, indent=1, default=float)
    os.replace(tmp, path)


def slot_label(xyz):
    """Pre-registered human slot rule: hemisphere by sign of x, row by y, column by |x|."""
    x, y, z = xyz
    left = x < 0
    row = "FC" if y > -12 else ("C" if y > -32 else "CP")
    col = ("5" if abs(x) >= 50 else "3") if left else ("6" if abs(x) >= 50 else "4")
    return row + col


def hand_channel_feats(w, fs=1000.0):
    """w: (W, C, T) raw windows -> (W, C, 14) expert features + (W, C) EMG-band log power."""
    w = np.asarray(w, dtype=np.float64)
    w = w - w.mean(-1, keepdims=True)
    f, p = signal.welch(w, fs=fs, nperseg=500, noverlap=250, axis=-1)

    def bp(lo, hi, excl=None):
        m = (f >= lo) & (f < hi)
        if excl:
            m &= ~((f >= excl[0]) & (f <= excl[1]))
        return p[..., m].sum(-1) + 1e-30

    tot = bp(1, 175, (115, 125))
    feats = [np.log(bp(1, 4)), np.log(bp(4, 8)), np.log(bp(8, 13)), np.log(bp(13, 30)), np.log(bp(30, 58)),
             np.log(bp(65, 115)), np.log(bp(125, 175)), np.log(bp(13, 30) / tot), np.log(bp(65, 115) / tot),
             np.log(w.var(-1) + 1e-30), np.log(np.abs(np.diff(w, axis=-1)).mean(-1) + 1e-30)]
    d1 = np.diff(w, axis=-1)
    d2 = np.diff(d1, axis=-1)
    mob = np.sqrt(d1.var(-1) / (w.var(-1) + 1e-30))
    comp = np.sqrt(d2.var(-1) / (d1.var(-1) + 1e-30)) / (mob + 1e-30)
    feats += [mob, comp]
    m = (f >= 30) & (f <= 100) & ~((f >= 55) & (f <= 65))
    lf, lp = np.log(f[m]), np.log(p[..., m] + 1e-30)
    lfc = lf - lf.mean()
    slope = ((lp - lp.mean(-1, keepdims=True)) * lfc).sum(-1) / (lfc ** 2).sum()
    feats.append(slope)
    emg = np.log(bp(150, 300, (175, 185)))
    return np.nan_to_num(np.stack(feats, -1)).astype(np.float32), np.nan_to_num(emg).astype(np.float32)


_P = None


def processor():
    global _P
    if _P is None:
        import mne
        mne.set_log_level("ERROR")
        import logging
        logging.getLogger("neuralset").setLevel(logging.ERROR)
        from universal_brain import load_processor
        _P = load_processor("small", device="eeg")
    return _P


DUMMY = ["Fp1", "Fp2", "F7", "F3", "Fz", "F4", "F8", "T7", "C3", "Cz", "C4", "T8", "P7", "P3", "Pz", "P4", "P8",
         "O1", "O2", "AF3", "AF4", "FC5", "FC1", "FC2", "FC6", "CP5", "CP1", "CP2", "CP6", "PO3", "PO4", "Oz"]


def proc_windows(data, sfreq, starts):
    """data (C, N) volts -> processor x (W, C, 400). Channels are processed independently (checked)."""
    import mne
    C = data.shape[0]
    raw = mne.io.RawArray(np.asarray(data, np.float64), mne.create_info(DUMMY[:C], sfreq, "eeg"))
    raw.set_montage("standard_1020")
    out = processor()(raw, starts=list(starts), duration=WIN)
    return out["x"].numpy().astype(np.float32)


def slot_positions():
    """10-20 positions in the processor's own coordinate frame for every slot label."""
    path = f"{WORK}/slot_positions.json"
    if os.path.exists(path):
        return {k: np.array(v, np.float32) for k, v in json.load(open(path)).items()}
    import mne
    raw = mne.io.RawArray(np.random.randn(len(SLOTS), 60000) * 1e-5, mne.create_info(SLOTS, 1000.0, "eeg"))
    raw.set_montage("standard_1020")
    pos = processor()(raw, starts=[1.0], duration=WIN)["channel_positions"][0].numpy()
    d = {s: pos[i].tolist() for i, s in enumerate(SLOTS)}
    atomic_json(path, d)
    return {k: np.array(v, np.float32) for k, v in d.items()}


def cut(data, sfreq, starts):
    n = int(round(WIN * sfreq))
    idx = [int(round(s * sfreq)) for s in starts]
    return np.stack([data[:, i:i + n] for i in idx])


def valid_starts(starts, dur):
    return [s for s in starts if s >= 0.5 and s + WIN <= dur - 0.5]
