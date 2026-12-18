"""Build cached label-free features for ONE unit (S2 build.py, extended to the S3 labs).
Fresh process per unit; resumable; atomic; deletes raw downloads.
usage: python build.py <lab> <unit>   lab in {hmc, zan, eesm, france, cuba, syn}
Output WORK/<lab>/<unit>.npz: y (-1 = unlabelled/unscored, still used for z), t, subj, unit, hand, amp, art,
emg (sleep), time, ubm_base_{tm,ch}, ubm_base_perm_{tm,ch}. No label is used to build anything.
"""
import os, shutil, sys, time
import numpy as np
from scipy import signal
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import s3lib as L

WIN = 8.0
SIZE = "base"          # frozen UBM arm = UBM-base
REST_STEP = 4.0        # rest labs: 8-s windows every 4 s (pre-registered; blocks are only 15-35 s long)


def embed_all(raw, starts, out, group=None):
    x, pos = L.ubm_inputs(raw, starts, SIZE, WIN)
    for perm in (False, True):
        tm, ch = L.embed(x, pos, SIZE, perm)
        if group is not None:
            g = np.asarray(group); ug = np.unique(g)
            tm = np.stack([tm[g == u].mean(0) for u in ug]); ch = np.stack([ch[g == u].mean(0) for u in ug])
        tag = f"{SIZE}{'_perm' if perm else ''}"
        out[f"ubm_{tag}_tm"] = tm.astype(np.float32); out[f"ubm_{tag}_ch"] = ch.astype(np.float16)


def hp(x, fs, lo):
    sos = signal.butter(4, lo, btype="high", fs=fs, output="sos")
    return signal.sosfiltfilt(sos, x, axis=-1)


def sleep_unit(lab, unit, d):
    if lab == "hmc":
        eeg, exg, fs, onsets, st = L.load_hmc(unit, L.hmc_shard(unit))
    elif lab == "zan":
        eeg, exg, fs, onsets, st = L.load_zan(unit, d)
    else:
        eeg, exg, fs, onsets, st = L.load_eesm(unit, d)
    if abs(fs - 256.0) > 1e-6:
        eeg = L.resample_to(eeg, fs, 256.0); exg = {k: L.resample_to(v, fs, 256.0) for k, v in exg.items()}; fs = 256.0
    T = eeg.shape[1]
    # W6/S2 label-free stride: every 3rd 30-s epoch lying fully inside the recording
    keep = np.array([(i % 3 == 0) and (o >= 0) and (int(round((o + 30) * fs)) <= T) for i, o in enumerate(onsets)])
    on, y = onsets[keep], st[keep]
    out = dict(y=y.astype(np.int64), t=on, unit=np.array([unit] * len(on)), subj=np.array([unit] * len(on)),
               task=np.array(["sleep"] * len(on)))
    H, names, ok = L.hand_sleep(eeg, fs, on)
    out["hand"] = H
    E, _ = L._epochs(L.bandpass(eeg * 1e6, fs, 0.5, 100.0), fs, on)
    out["amp"] = L.amp_twin(E, fs)
    Ea, _ = L._epochs(hp(eeg * 1e6, fs, 0.3), fs, on)
    ex = {k: L._epochs(hp(v[None] * 1e6, fs, 0.3), fs, on)[0][:, 0] for k, v in exg.items()}
    out["art"], art_names = L.art_twin(Ea, fs, [0], ex)      # frontal = F4 (index 0)
    out["art_names"] = np.array(art_names)
    if "EMG" in exg:
        out["emg"] = L.emg_feats(L._epochs(hp(exg["EMG"][None] * 1e6, fs, 10.0), fs, on)[0][:, 0], fs)
    t0, t1 = onsets.min(), onsets.max() + 30
    out["time"] = np.stack([(on - t0) / 3600.0, (on - t0) / (t1 - t0)], 1).astype(np.float32)
    lp = L.bandpass(eeg, fs, 0.1, 35.0, order=2)               # W6: common 35 Hz low-pass for UBM input
    raw = L.make_raw(lp, fs, L.SLEEP_EEG)
    starts = np.concatenate([on + dd for dd in (0.0, 11.0, 22.0)])
    group = np.concatenate([np.arange(len(on))] * 3)
    embed_all(raw, starts, out, group)
    out["meta_fs"] = np.array(fs); out["meta_n_epochs_record"] = np.array(len(onsets))
    out["meta_rec_hours"] = np.array((t1 - t0) / 3600.0)
    return out


def rest_unit(lab, unit, d):
    raw, exg, blocks = (L.load_france if lab == "france" else L.load_cuba)(unit, d)
    fs = raw.info["sfreq"]; dur = raw.n_times / fs
    starts = np.arange(2.0, dur - WIN - 0.5, REST_STEP)     # tile the whole recording (z uses all windows)
    y = np.full(len(starts), -1)
    for b0, b1, lab_ in blocks:
        m = (starts >= b0 + 2.0) & (starts + WIN <= b1)
        y[m] = lab_
    out = dict(y=y.astype(np.int64), t=starts, unit=np.array([unit] * len(starts)),
               subj=np.array([unit] * len(starts)), task=np.array(["rest"] * len(starts)))
    out["hand"] = L.hand_general(L.cut(L.hand_signal(raw), starts, WIN), L.TEN20)
    x = raw.get_data() * 1e6
    out["amp"] = L.amp_twin(L.cut(hp(x, fs, 0.5), starts, WIN, fs), fs)
    ex = {k: L.cut(hp(v * 1e6, fs, 0.3), starts, WIN, fs) for k, v in exg.items()}
    out["art"], art_names = L.art_twin(L.cut(hp(x, fs, 0.3), starts, WIN, fs), fs,
                                       [L.TEN20.index(c) for c in L.EYES_FRONTAL], ex)
    out["art_names"] = np.array(art_names)
    out["time"] = np.stack([starts / 60.0, starts / dur], 1).astype(np.float32)
    embed_all(raw, starts, out)
    out["meta_fs"] = np.array(fs); out["meta_n_blocks"] = np.array(len(blocks))
    out["meta_rec_hours"] = np.array(dur / 3600.0)
    return out


def syn_unit(unit, d):
    """Dry run on random noise (exercises the pipeline end-to-end)."""
    rng = np.random.default_rng(abs(hash(unit)) % 2 ** 32)
    fs = 256.0; x = rng.standard_normal((4, int(fs * 600))) * 2e-5
    on = np.arange(0, 560, 30.0)
    out = dict(y=rng.integers(0, 5, len(on)), t=on, unit=np.array([unit] * len(on)), subj=np.array([unit] * len(on)))
    out["hand"], _, _ = L.hand_sleep(x, fs, on)
    E, _ = L._epochs(x * 1e6, fs, on); out["amp"] = L.amp_twin(E, fs)
    out["art"], _ = L.art_twin(E, fs, [0], {"EOG1": E[:, 0]})
    out["time"] = np.stack([on / 3600.0, on / 600.0], 1).astype(np.float32)
    embed_all(L.make_raw(x, fs, L.SLEEP_EEG), np.concatenate([on + dd for dd in (0.0, 11.0, 22.0)]), out,
              np.concatenate([np.arange(len(on))] * 3))
    return out


if __name__ == "__main__":
    lab, unit = sys.argv[1], sys.argv[2]
    od = f"{L.WORK}/{lab}"; os.makedirs(od, exist_ok=True)
    path = f"{od}/{unit}.npz"
    if os.path.exists(path):
        sys.exit(0)
    d = f"{L.DL}/{lab}_{unit}"; os.makedirs(d, exist_ok=True)
    t0 = time.time()
    if lab in ("hmc", "zan", "eesm"):
        out = sleep_unit(lab, unit, d)
    elif lab in ("france", "cuba"):
        out = rest_unit(lab, unit, d)
    else:
        out = syn_unit(unit, d)
    for k, v in out.items():
        if np.asarray(v).dtype.kind == "f":
            assert np.isfinite(np.asarray(v, np.float64)).all(), (unit, k)
    L.atomic_savez(path, **out)
    shutil.rmtree(d, ignore_errors=True)
    print(f"{lab} {unit} n={len(out['y'])} labelled={(out['y'] >= 0).sum()} {time.time() - t0:.0f}s", flush=True)
