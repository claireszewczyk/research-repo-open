"""build.py <lab> <unit> [--dry]: one fresh process per night.
Loads one night, picks epochs (every 3rd scored epoch, per-night offset, cap 400), computes
HAND (35 Hz LP, primary), HAND_u (no common LP, kill test), UBM + PERM (35 Hz LP) and UBM_u (no LP),
each with token-mean and per-channel readouts. Writes WORK/<lab>/<unit>.npz atomically."""
import os
import sys
import time
import zlib

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import w3lib as L  # noqa: E402

D = L.DATA
LOADERS = {"BOAS": (L.load_boas, f"{D}/ds005555"), "ZAN": (L.load_zan, f"{D}/ds007181"),
           "SURREY": (L.load_surrey, f"{D}/ds005207"), "HMC": (L.load_hmc, None)}
MAXEP = 400


def select_epochs(night):
    n = len(night.onsets)
    dur = night.eeg.shape[1] / night.fs
    scored = (night.stages >= 0) & (night.onsets >= 0) & (night.onsets + 30 <= dur)
    off = zlib.crc32(f"{night.lab}/{night.unit}".encode()) % 3
    idx = np.array([i for i in range(n) if scored[i] and i % 3 == off])
    if len(idx) > MAXEP:
        idx = idx[np.linspace(0, len(idx) - 1, MAXEP).round().astype(int)]
    return idx, scored


def build(lab, unit, src=None, dry=False):
    t0 = time.time()
    out = f"{L.WORK}/{lab}/{unit}.npz"
    os.makedirs(os.path.dirname(out), exist_ok=True)
    if os.path.exists(out) and not dry:
        print("exists", out); return
    fn, pdir = LOADERS[lab]
    night = fn(unit, src if lab == "HMC" else pdir)
    idx, scored = select_epochs(night)
    if dry:
        idx = idx[:: max(1, len(idx) // 12)][:12]
    res = {}
    for tag, lp in (("", True), ("_u", False)):
        X, names, ok = L.hand_features(night, lowpass=lp)
        H, hn = L.hand_full(X, names, scored & ok)
        res["hand" + tag] = H[idx]
    res["hand_names"] = np.array(hn)
    on = night.onsets[idx]
    starts = np.concatenate([on + 7.0, on + 15.0])
    n = len(idx)
    for tag, lp in (("", True), ("_u", False)):
        x, pos = L.ubm_inputs(night.eeg, night.fs, starts, 8.0, lowpass=lp)
        tm, pc = L.embed(x, pos)
        res["ubm" + tag] = (tm[:n] + tm[n:]) / 2
        res["ubmpc" + tag] = (pc[:n] + pc[n:]) / 2
        if lp:
            tm, pc = L.embed(x, pos, perm=True)
            res["perm"] = (tm[:n] + tm[n:]) / 2
            res["permpc"] = (pc[:n] + pc[n:]) / 2
            # signal-level sanity record: processor input RMS per channel (should be ~1 after robust scaling)
            res["proc_rms"] = np.sqrt((x ** 2).mean(-1)).reshape(2, n, -1).mean(0)
    first = night.onsets[scored].min(); last = night.onsets[scored].max() + 30
    res.update(y=night.stages[idx], onset=on, t_hours=(on - first) / 3600.0, t_frac=(on - first) / max(last - first, 1),
               epoch_idx=idx, lab=np.array(lab), unit=np.array(unit),
               n_scored=np.array(int(scored.sum())), stage_counts_night=np.bincount(night.stages[scored], minlength=5),
               hmc_lp=np.array(night.meta.get("hmc_lp", "na")), sfreq=np.array(night.meta["sfreq"]),
               eog_kind=np.array(night.meta["eog_kind"]))
    for k, v in res.items():
        if np.asarray(v).dtype.kind == "f" and not np.isfinite(v).all():
            raise RuntimeError(f"non-finite {k}")
    if dry:
        for k, v in res.items():
            print(k, getattr(v, "shape", v))
        print("y", res["y"], "time", round(time.time() - t0, 1))
        return res
    L.atomic_savez(out, **res)
    print("saved", lab, unit, res["ubm"].shape, np.bincount(res["y"], minlength=5), f"{time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    lab, unit = sys.argv[1], sys.argv[2]
    src = sys.argv[3] if len(sys.argv) > 3 and not sys.argv[3].startswith("--") else None
    build(lab, unit, src, dry="--dry" in sys.argv)
