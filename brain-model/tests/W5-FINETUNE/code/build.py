"""build.py <lab> <unit> [hmc_shard]: one fresh process per night (W5 light fine-tuning sleep).
Loads one night with W3's loader, computes W3 HAND+HANDz (+-2 context) on all epochs (35 Hz common LP),
selects epochs by the pre-registered stage-stratified rule, and stores the UBM processor windows
(two 8-s windows per 30-s epoch, at onset+7 s and onset+15 s, 35 Hz LP, whole night through the processor).
No model is fitted and no score is computed here."""
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import w3lib as L  # noqa: E402

D = L.DATA
LOADERS = {"BOAS": (L.load_boas, f"{D}/ds005555"), "ZAN": (L.load_zan, f"{D}/ds007181"),
           "SURREY": (L.load_surrey, f"{D}/ds005207"), "HMC": (L.load_hmc, None)}
PER_STAGE = 15  # pre-registered: at most 15 epochs per stage per night (cap 75)


def select_epochs(night):
    """Stage-stratified rule (pre-registered): among scored epochs fully inside the recording, for each stage take
    min(n_stage, 15) epochs evenly spaced in time over that stage's epochs (deterministic, no RNG)."""
    dur = night.eeg.shape[1] / night.fs
    scored = (night.stages >= 0) & (night.onsets >= 0) & (night.onsets + 30 <= dur)
    pick = []
    for s in range(5):
        ii = np.where(scored & (night.stages == s))[0]
        if len(ii) == 0:
            continue
        if len(ii) > PER_STAGE:
            ii = ii[np.linspace(0, len(ii) - 1, PER_STAGE).round().astype(int)]
        pick.append(ii)
    return np.sort(np.concatenate(pick)), scored


def build(lab, unit, src=None):
    t0 = time.time()
    out = f"{L.WORK}/{lab}/{unit}.npz"
    os.makedirs(os.path.dirname(out), exist_ok=True)
    if os.path.exists(out):
        print("exists", out); return
    fn, pdir = LOADERS[lab]
    night = fn(unit, src if lab == "HMC" else pdir)
    idx, scored = select_epochs(night)
    X, names, ok = L.hand_features(night, lowpass=True)
    H, hn = L.hand_full(X, names, scored & ok)
    on = night.onsets[idx]
    n = len(idx)
    starts = np.concatenate([on + 7.0, on + 15.0])
    x, pos = L.ubm_inputs(night.eeg, night.fs, starts, 8.0, lowpass=True)
    x = x.reshape(2, n, *x.shape[1:]).transpose(1, 0, 2, 3)  # (n, 2 windows, C, T)
    first = night.onsets[scored].min(); last = night.onsets[scored].max() + 30
    res = dict(hand=H[idx].astype(np.float32), hand_names=np.array(hn), x=x.astype(np.float16), pos=pos,
               y=night.stages[idx], onset=on, t_frac=(on - first) / max(last - first, 1), epoch_idx=idx,
               lab=np.array(lab), unit=np.array(unit), n_scored=np.array(int(scored.sum())),
               stage_counts_night=np.bincount(night.stages[scored], minlength=5),
               hmc_lp=np.array(night.meta.get("hmc_lp", "na")), sfreq=np.array(night.meta["sfreq"]),
               proc_rms=np.sqrt((x.astype(np.float32) ** 2).mean(-1)).mean((0, 1)))
    for k in ("hand", "x"):
        if not np.isfinite(res[k].astype(np.float32)).all():
            raise RuntimeError(f"non-finite {k}")
    L.atomic_savez(out, **res)
    print("saved", lab, unit, x.shape, np.bincount(res["y"], minlength=5), f"{time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    lab, unit = sys.argv[1], sys.argv[2]
    build(lab, unit, sys.argv[3] if len(sys.argv) > 3 else None)
