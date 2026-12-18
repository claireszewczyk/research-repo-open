"""Download-free extraction of one EEG run into a compact continuous 500 Hz, 5-channel array.

Usage: python extract_run.py <dataset> <header_path> <events_tsv_or_-> <out_npz> <kind: tms|rest|sleep>

Steps (pre-registration section 1-2):
- pick F3 F4 C3 C4 O1 (+TP9 TP10 for TMS sets), re-reference TMS sets to mean(TP9,TP10)
- tms: replace -5..+30 ms around every pulse by linear interpolation at native rate
- tms: per-pulse muscle power (30-100 Hz, +30..+80 ms, mean over montage channels)
- resample to 500 Hz (polyphase), save float32 continuous data + pulse times (s, at 500 Hz timeline)
"""
import sys, json
import numpy as np
import pandas as pd
import mne
from scipy.signal import resample_poly, butter, sosfiltfilt
from fractions import Fraction

MONT = ["F3", "F4", "C3", "C4", "O1"]
FS_OUT = 500


def find(chs, name):
    up = {c.upper().replace("PSG_", ""): c for c in chs}
    return up.get(name.upper())


def main():
    ds, hdr, ev, out, kind = sys.argv[1:6]
    if hdr.endswith(".vhdr"):
        raw = mne.io.read_raw_brainvision(hdr, preload=False, verbose="ERROR")
    elif hdr.endswith(".set"):
        raw = mne.io.read_raw_eeglab(hdr, preload=False, verbose="ERROR")
    else:
        raw = mne.io.read_raw_edf(hdr, preload=False, verbose="ERROR")
    fs = raw.info["sfreq"]
    names = [find(raw.ch_names, m) for m in MONT]
    if any(n is None for n in names):
        raise SystemExit(f"missing montage channel in {hdr}: {names}")
    refs = []
    if kind in ("tms", "rest"):
        refs = [find(raw.ch_names, r) for r in ("TP9", "TP10")]
        refs = [r for r in refs if r is not None]
    data = raw.get_data(picks=names + refs).astype(np.float64)  # volts
    info = {"dataset": ds, "file": hdr, "fs_native": fs, "kind": kind, "refs": refs}
    if refs:
        rd = data[len(names):]
        good = [i for i in range(len(refs)) if np.median(np.abs(rd[i] - np.median(rd[i]))) > 1e-8]
        info["refs_used"] = [refs[i] for i in good]
        if good:
            data = data[: len(names)] - rd[good].mean(0, keepdims=True)
        else:
            data = data[: len(names)]
    data = data[: len(names)]
    pulses = np.array([])
    muscle = np.array([])
    if kind == "tms":
        evd = pd.read_csv(ev, sep="\t")
        if "is_tms_pulse" in evd:
            sel = evd["is_tms_pulse"].astype(str).isin(["1", "True", "true"])
        else:
            sel = evd["value"].astype(str).str.strip() == "R128"
        pulses = np.sort(evd.loc[sel, "onset"].astype(float).values)
        n = data.shape[1]
        a, b = int(round(0.005 * fs)), int(round(0.030 * fs))
        for t in pulses:
            i = int(round(t * fs))
            lo, hi = i - a - 1, i + b + 1
            if lo < 0 or hi >= n:
                continue
            w = np.linspace(0, 1, hi - lo + 1)[1:-1]
            data[:, lo + 1:hi] = data[:, [lo]] * (1 - w) + data[:, [hi]] * w
        # muscle power, native rate
        sos = butter(4, [30, 100], btype="band", fs=fs, output="sos")
        muscle = np.full(len(pulses), np.nan)
        for k, t in enumerate(pulses):
            i = int(round(t * fs))
            lo, hi = i - int(fs), i + int(fs)
            if lo < 0 or hi > n:
                continue
            seg = sosfiltfilt(sos, data[:, lo:hi], axis=1)
            s0, s1 = int(fs) + int(round(0.030 * fs)), int(fs) + int(round(0.080 * fs))
            muscle[k] = np.mean(seg[:, s0:s1] ** 2)
    fr = Fraction(FS_OUT / fs).limit_denominator(1000)
    x = resample_poly(data, fr.numerator, fr.denominator, axis=1).astype(np.float32)
    info["n_samples_500"] = int(x.shape[1])
    info["dur_s"] = x.shape[1] / FS_OUT
    rsd = np.median(np.abs(x - np.median(x, 1, keepdims=True)), 1) * 1.4826
    info["robust_sd_uV"] = (rsd * 1e6).tolist()
    info["flat"] = bool((rsd < 0.1e-6).any())
    extra = {}
    if kind == "sleep":
        evd = pd.read_csv(ev, sep="\t")
        extra["epoch_onset"] = evd["onset"].astype(float).values
        extra["stage_hum"] = evd["stage_hum"].astype(int).values
    np.savez_compressed(out, x=x, pulses=pulses, muscle=muscle, info=json.dumps(info), **extra)
    print(json.dumps(info))


if __name__ == "__main__":
    main()
