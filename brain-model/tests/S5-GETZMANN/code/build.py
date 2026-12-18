"""Build cached label-free features for ONE unit. Fresh process per unit; resumable; atomic; deletes raw downloads.
usage: python build.py <lab> <unit>    lab in {getz, ds004148, eyes, syn}
Unit = one person's pair of recordings (Getzmann: ses-1 acq-pre EyesClosed + EyesOpen; ds004148: ses-session1
eyesclosed + eyesopen) or one recording (ds003478 run-01, both states inside). Each FILE is filtered/processed
separately; per-unit z (in analyze.py) uses all windows of the unit.
Output WORK/<lab>/<unit>.npz: y, t, subj, unit, fileid, hand, amp, art (S2 ART, EEG only, + blink), time, filep (FILE twin),
ubm_base_{tm,ch}, ubm_base_perm_{tm,ch}. Labels are only stored (file identity / block table), never used to build.
"""
import os, shutil, sys, time
import numpy as np
from scipy import signal
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import s5lib as L

WIN = 8.0
SIZE = "base"  # frozen UBM arm = UBM-base


def embed_all(raw, starts):
    x, pos = L.ubm_inputs(raw, starts, SIZE, WIN)
    o = {}
    for perm in (False, True):
        tm, ch = L.embed(x, pos, SIZE, perm)
        tag = f"{SIZE}{'_perm' if perm else ''}"
        o[f"ubm_{tag}_tm"] = tm.astype(np.float32); o[f"ubm_{tag}_ch"] = ch.astype(np.float16)
    return o


def hp(x, fs, lo):
    sos = signal.butter(4, lo, btype="high", fs=fs, output="sos")
    return signal.sosfiltfilt(sos, x, axis=-1)


FRONT = [L.TEN20.index(c) for c in L.EYES_FRONTAL]


def file_block(raw, starts):
    """Label-free per-window features of one recording (S2 eyes_unit recipe, EEG-only ART)."""
    fs = raw.info["sfreq"]
    o = {"hand": L.hand_general(L.cut(L.hand_signal(raw), starts, WIN), L.TEN20)}
    x = raw.get_data() * 1e6
    o["amp"] = L.amp_twin(L.cut(hp(x, fs, 0.5), starts, WIN, fs), fs)
    o["art0"] = L.art_twin(L.cut(hp(x, fs, 0.3), starts, WIN, fs), fs, FRONT, None)
    v, _ = L.blink_signal(raw)
    o["_blinkcut"] = L.cut(v, starts, WIN, fs)
    o.update(embed_all(raw, starts))
    return o


def pair_unit(lab, unit, d):
    files = (L.load_getzmann if lab == "getz" else L.load_ds004148)(unit, d)
    blocks, y, t, fid, tim, fil = [], [], [], [], [], []
    for k, (raw, label, meta) in enumerate(files):
        fs = raw.info["sfreq"]; dur = raw.n_times / fs
        starts = np.arange(2.0, dur - WIN - 0.5, WIN)
        blocks.append(file_block(raw, starts))
        y.append(np.full(len(starts), label)); t.append(starts); fid.append(np.full(len(starts), k))
        tim.append(np.stack([starts / 60.0, starts / dur], 1))
        fp = L.file_props(raw, meta, files[1 - k][2]["meas"])
        fil.append(np.repeat(fp[None], len(starts), 0))
    out = {key: np.concatenate([b[key] for b in blocks]) for key in blocks[0]}
    bc = out.pop("_blinkcut"); fs = files[0][0].info["sfreq"]
    thr = 4.0 * 1.4826 * np.median(np.abs(bc - np.median(bc)))  # unit-level, all windows, label-free
    out["art"] = np.concatenate([out.pop("art0"), L.blink_feats(bc, fs, thr)], 1)
    n = len(out["hand"])
    out.update(y=np.concatenate(y).astype(np.int64), t=np.concatenate(t), fileid=np.concatenate(fid),
               unit=np.array([unit] * n), subj=np.array([unit] * n), time=np.concatenate(tim).astype(np.float32),
               filep=np.concatenate(fil).astype(np.float32))
    out["meta_fs"] = np.array(fs); out["meta_blink_thr"] = np.array(thr)
    return out


def eyes_unit(unit, d):
    raw, exg, blocks = L.load_eyes(unit, d)
    fs = raw.info["sfreq"]; dur = raw.n_times / fs
    starts = np.arange(2.0, dur - WIN - 0.5, WIN)
    y = np.full(len(starts), -1)
    for b0, b1, lab in blocks:
        m = (starts >= b0 + 2.0) & (starts + WIN <= b1)
        y[m] = lab
    out = file_block(raw, starts)
    bc = out.pop("_blinkcut")
    thr = 4.0 * 1.4826 * np.median(np.abs(bc - np.median(bc)))
    out["art"] = np.concatenate([out.pop("art0"), L.blink_feats(bc, fs, thr)], 1)
    n = len(starts)
    out.update(y=y.astype(np.int64), t=starts, fileid=np.zeros(n, int), unit=np.array([unit] * n),
               subj=np.array([unit] * n), time=np.stack([starts / 60.0, starts / dur], 1).astype(np.float32))
    out["meta_fs"] = np.array(fs); out["meta_n_blocks"] = np.array(len(blocks))
    return out


def syn_unit(unit, d):
    """Dry run on noise with a planted EC alpha (exercises the pipeline end to end)."""
    import mne
    rng = np.random.default_rng(abs(hash(unit)) % 2 ** 32)
    files = []
    for lab in (0, 1):
        fs = 1000.0; t = np.arange(int(fs * 60)) / fs
        x = rng.standard_normal((19, len(t))) * 1e-5 + (lab == 0) * 2e-5 * np.sin(2 * np.pi * 10 * t)
        raw = mne.io.RawArray(x, mne.create_info(L.TEN20, fs, "eeg"), verbose=False)
        raw.set_montage("standard_1005", verbose=False)
        files.append((raw, lab, dict(n_ch_file=19, meas=float(lab))))
    L.load_getzmann = lambda u, dd: files
    return pair_unit("getz", unit, d)


if __name__ == "__main__":
    lab, unit = sys.argv[1], sys.argv[2]
    od = f"{L.WORK}/{lab}"; os.makedirs(od, exist_ok=True)
    path = f"{od}/{unit}.npz"
    if os.path.exists(path):
        sys.exit(0)
    d = f"{L.DL}/{lab}_{unit}"; os.makedirs(d, exist_ok=True)
    t0 = time.time()
    out = {"getz": lambda: pair_unit("getz", unit, d), "ds004148": lambda: pair_unit("ds004148", unit, d),
           "eyes": lambda: eyes_unit(unit, d), "syn": lambda: syn_unit(unit, d)}[lab]()
    for k, v in out.items():
        if np.asarray(v).dtype.kind == "f":
            assert np.isfinite(np.asarray(v, np.float64)).all(), (unit, k)
    L.atomic_savez(path, **out)
    shutil.rmtree(d, ignore_errors=True)
    print(f"{lab} {unit} n={len(out['y'])} labelled={(out['y'] >= 0).sum()} {time.time() - t0:.0f}s", flush=True)
