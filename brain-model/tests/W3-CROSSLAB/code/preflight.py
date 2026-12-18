"""preflight.py: label/stage-key sanity and file integrity on one night per lab (no UBM, no model).
Prints per-stage means of 4 textbook markers so the stage key can be checked against AASM physiology."""
import glob
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import w3lib as L  # noqa: E402


def edf_check(path):
    with open(path, "rb") as f:
        h = f.read(256)
        nhdr, nrec, ns = int(h[184:192]), int(h[236:244]), int(h[252:256])
        f.seek(256 + ns * 216)
        spr = [int(f.read(8)) for _ in range(ns)]
    exp = nhdr + nrec * sum(spr) * 2
    return dict(file=os.path.basename(path), header_bytes=nhdr, n_records=nrec, expected=exp,
                actual=os.path.getsize(path), ok=exp == os.path.getsize(path))


def set_check(path):
    import mne
    r = mne.io.read_raw_eeglab(path, preload=False, verbose=False)
    exp = r.n_times * len(r.ch_names) * 4
    fdt = path.replace(".set", ".fdt")
    return dict(file=os.path.basename(fdt), expected=exp, actual=os.path.getsize(fdt), ok=exp == os.path.getsize(fdt))


out = {}
D = L.DATA
cases = [("BOAS", "sub-1", lambda: L.load_boas("sub-1", f"{D}/ds005555"), glob.glob(f"{D}/ds005555/sub-1/eeg/*psg_eeg.edf")),
         ("ZAN", "sub-02", lambda: L.load_zan("sub-02", f"{D}/ds007181"), glob.glob(f"{D}/ds007181/sub-02/eeg/*.edf")),
         ("SURREY", "sub-001", lambda: L.load_surrey("sub-001", f"{D}/ds005207"), glob.glob(f"{D}/ds005207/sub-001/ses-001/eeg/*.set")),
         ("HMC", "SN001", lambda: L.load_hmc("SN001", f"{D}/hmc/train-00000-of-00019.parquet"), [])]
for lab, unit, fn, files in cases:
    n = fn()
    integ = [edf_check(f) if f.endswith(".edf") else set_check(f) for f in files]
    X, names, ok = L.hand_features(n)
    col = {k: names.index(k) for k in ("F4_rel_delta", "O2_rel_alpha", "EMG_logpow_10_35", "EOG_logpow_rem", "C4_spindle_n", "F4_sw_n")}
    per = {}
    for s in range(5):
        m = (n.stages == s) & ok
        per[L.STAGES[s]] = dict(n=int(m.sum()), **{k: round(float(X[m, i].mean()), 3) if m.any() else None for k, i in col.items()})
    rms = {ch: round(float(np.sqrt(np.mean((n.eeg[i] * 1e6) ** 2))), 1) for i, ch in enumerate(L.EEG)}
    out[f"{lab}/{unit}"] = dict(integrity=integ, fs=n.fs, hours=round(n.eeg.shape[1] / n.fs / 3600, 2),
                                eeg_rms_uV=rms, eog_rms_uV=round(float(np.sqrt(np.mean((n.eog * 1e6) ** 2))), 1),
                                n_unscored=int((n.stages < 0).sum()), per_stage=per, meta={k: str(v)[:200] for k, v in n.meta.items()})
    print(json.dumps(out[f"{lab}/{unit}"], indent=1, default=str), flush=True)
json.dump(out, open("DATA_DIR/w3/results/preflight_one_night_per_lab.json", "w"), indent=1, default=str)
