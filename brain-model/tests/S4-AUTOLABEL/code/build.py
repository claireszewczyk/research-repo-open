"""Build cached label-free features for ONE night. Fresh process per unit; resumable; atomic; deletes raw downloads.
usage: python build.py <lab> <unit> [hmc_shard_path]    lab in {boas, surrey, zan, hmc}
Output WORK/<lab>/<unit>.npz: y (-1 = unscored, still used for z), t, unit, hand (+hand_names), amp, art (+names; EOG1
only), emg, ubm_base_{tm,ch}, ubm_base_perm_{tm,ch}, ubm_c4_{tm,ch} (UBM-base re-embedded from C4 alone).
Recipe frozen from S2/W6: every 3rd 30-s epoch fully inside the recording; epoch embedding = mean of three 8-s windows
at onset +0/11/22 s; UBM input 0.1-35 Hz; processor sees the whole night. No label is used to build anything.
"""
import os, shutil, sys, time
import numpy as np
from scipy import signal
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import s4lib as L

WIN = 8.0
SIZE = "base"


def embed_all(raw, starts, out, group, tag_prefix="ubm_base", perms=(False, True)):
    x, pos = L.ubm_inputs(raw, starts, SIZE, WIN)
    g = np.asarray(group); ug = np.unique(g)
    for perm in perms:
        tm, ch = L.embed(x, pos, SIZE, perm)
        tm = np.stack([tm[g == u].mean(0) for u in ug]); ch = np.stack([ch[g == u].mean(0) for u in ug])
        tag = f"{tag_prefix}{'_perm' if perm else ''}"
        out[f"{tag}_tm"] = tm.astype(np.float32); out[f"{tag}_ch"] = ch.astype(np.float16)


def hp(x, fs, lo):
    sos = signal.butter(4, lo, btype="high", fs=fs, output="sos")
    return signal.sosfiltfilt(sos, x, axis=-1)


def sleep_unit(lab, unit, d, shard=None):
    if lab == "boas":
        eeg, exg, fs, onsets, st = L.load_boas(unit, d)
    elif lab == "surrey":
        keys = [l.strip() for l in open(f"{L.WORK}/s3_ds005207.txt")]
        eeg, exg, fs, onsets, st = L.load_surrey(unit, d, keys)
    elif lab == "zan":
        eeg, exg, fs, onsets, st = L.load_zan(unit, d)
    elif lab == "hmc":
        eeg, exg, fs, onsets, st = L.load_hmc(unit, shard)
    if abs(fs - 256.0) > 1e-6:
        eeg = L.resample_to(eeg, fs, 256.0); exg = {k: L.resample_to(v, fs, 256.0) for k, v in exg.items()}; fs = 256.0
    T = eeg.shape[1]
    keep = np.array([(i % 3 == 0) and (o >= 0) and (int(round((o + 30) * fs)) <= T) for i, o in enumerate(onsets)])
    on, y = onsets[keep], st[keep]
    out = dict(y=y.astype(np.int64), t=on, unit=np.array([unit] * len(on)), subj=np.array([unit] * len(on)))
    H, names, ok = L.hand_sleep(eeg, fs, on)
    out["hand"] = H; out["hand_names"] = np.array(names)
    E, _ = L._epochs(L.bandpass(eeg * 1e6, fs, 0.5, 100.0), fs, on)
    out["amp"] = L.amp_twin(E, fs)
    Ea, _ = L._epochs(hp(eeg * 1e6, fs, 0.3), fs, on)
    ex = {k: L._epochs(hp(v[None] * 1e6, fs, 0.3), fs, on)[0][:, 0] for k, v in exg.items()}
    out["art"], art_names = L.art_twin(Ea, fs, [0], ex)  # frontal = F4 (index 0); EOG1 only
    out["art_names"] = np.array(art_names)
    out["emg"] = L.emg_feats(L._epochs(hp(exg["EMG"][None] * 1e6, fs, 10.0), fs, on)[0][:, 0], fs)
    lp = L.bandpass(eeg, fs, 0.1, 35.0, order=2)
    starts = np.concatenate([on + dd for dd in (0.0, 11.0, 22.0)])
    group = np.concatenate([np.arange(len(on))] * 3)
    embed_all(L.make_raw(lp, fs, L.SLEEP_EEG), starts, out, group)
    embed_all(L.make_raw(lp[[2]], fs, ["C4"]), starts, out, group, tag_prefix="ubm_c4", perms=(False,))
    out["meta_fs_native"] = np.array(fs); out["meta_n_epochs_record"] = np.array(len(onsets))
    out["meta_rec_hours"] = np.array((onsets.max() + 30 - onsets.min()) / 3600.0)
    return out


if __name__ == "__main__":
    lab, unit = sys.argv[1], sys.argv[2]
    shard = sys.argv[3] if len(sys.argv) > 3 else None
    od = f"{L.WORK}/{lab}"; os.makedirs(od, exist_ok=True)
    path = f"{od}/{unit}.npz"
    if os.path.exists(path):
        sys.exit(0)
    d = f"{L.DL}/{lab}_{unit}"; os.makedirs(d, exist_ok=True)
    t0 = time.time()
    out = sleep_unit(lab, unit, d, shard)
    for k, v in out.items():
        if np.asarray(v).dtype.kind == "f":
            assert np.isfinite(np.asarray(v, np.float64)).all(), (unit, k)
    L.atomic_savez(path, **out)
    shutil.rmtree(d, ignore_errors=True)
    print(f"{lab} {unit} n={len(out['y'])} labelled={(out['y'] >= 0).sum()} {time.time() - t0:.0f}s", flush=True)
