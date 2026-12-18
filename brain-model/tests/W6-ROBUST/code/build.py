"""build.py <lab> <unit> <donor_unit> : one fresh process per night. For every condition in corrupt.ALL:
damage the whole-night EEG (same damaged array for every arm), then
  HAND  : lib.hand_sleep on 30-s epochs (0.3 Hz HP + 50/60 Hz notch inside lib.hand_signal)
  HANDr : lib.hand_robust (median/IQR band powers; kill test K2)
  UBM   : universal_brain processor (its own filter/notch/robust-scale/clamp 20) on the damaged recording,
          one 8-s window centred in each 30-s epoch (onset+11 s), token-mean embeddings from small, base and
          PERM-base (weights permuted within each tensor, seed 7)
  clamp : fraction of processor output samples at |x| >= 19.99 (kill test K4)
Writes WORK/emb/<lab>/<unit>/<cond>.npz (resumable, atomic)."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import corrupt  # noqa: E402
import lib  # noqa: E402
import mne  # noqa: E402

mne.set_log_level("ERROR")


def build(lab, unit, donor_unit, conds=None):
    P = np.load(f"{lib.WORK}/prep/{lab}/{unit}.npz")
    D = np.load(f"{lib.WORK}/prep/{lab}/{donor_unit}.npz")
    assert donor_unit != unit
    donor = dict(eog=D["eog"].astype(np.float64), emg=D["emg"].astype(np.float64))
    ch = [str(c) for c in P["ch"]]
    on = P["onset"]
    odir = f"{lib.WORK}/emb/{lab}/{unit}"
    os.makedirs(odir, exist_ok=True)
    info = mne.create_info(ch, lib.FS, "eeg")
    for cond in (conds or corrupt.ALL):
        out = f"{odir}/{cond.replace(':', '__')}.npz"
        if os.path.exists(out):
            continue
        X = corrupt.apply(P["X"].astype(np.float64), cond, ch, lab, unit, donor)
        raw = mne.io.RawArray(X, info.copy()); raw.set_montage("standard_1005")
        sig = lib.hand_signal(raw)
        ep = lib.cut(sig, on, 30.0)
        H, hn = lib.hand_sleep(ep, ch)
        Hr, hrn = lib.hand_robust(ep, ch)
        del sig, ep
        x, pos = lib.ubm_inputs(raw, on + 11.0, 8.0, "small")
        res = dict(hand=H, handr=Hr, clamp=np.array(float((np.abs(x) >= 19.99).mean())),
                   xrms=np.array(float(np.sqrt((x ** 2).mean()))))
        res["small"] = lib.embed(x, pos, "small", False).astype(np.float32)
        res["base"] = lib.embed(x, pos, "base", False).astype(np.float32)
        res["permb"] = lib.embed(x, pos, "base", True).astype(np.float32)
        for k, v in res.items():
            assert np.isfinite(v).all(), (unit, cond, k)
        lib.atomic_savez(out, **res)
        print(lab, unit, cond, "clamp", round(float(res["clamp"]), 5), flush=True)
    print("DONE", lab, unit, flush=True)


if __name__ == "__main__":
    phase = sys.argv[4] if len(sys.argv) > 4 else "all"
    build(sys.argv[1], sys.argv[2], sys.argv[3],
          {"main": corrupt.MAIN, "secondary": corrupt.SECONDARY, "all": None}[phase])
