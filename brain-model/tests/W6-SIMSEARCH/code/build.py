"""Build cached features for ONE unit (one recording / one subject) of one dataset. Fresh process per unit.
usage: python build.py <dataset> <unit>
datasets: hmc, zan (ds007181), eyes (ds004148, all 5 tasks of session 1), mi (ds004362 runs 4/8/12)
Output: WORK/<dataset>/<unit>.npz with y (dataset-native label), task, unit, subj, t (window start s),
HAND, AMP and UBM embeddings {small,base} x {real,perm} x {tm,ch}. No labels are used to build any feature.
"""
import glob, os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import w6lib as L

SIZES = ["small", "base"]
WIN = 8.0


def embed_all(raw, starts, out, group=None):
    """starts: window starts (s). group: if given, average embeddings of windows sharing a group id."""
    for size in SIZES:
        x, pos = L.ubm_inputs(raw, starts, size, WIN)
        for perm in (False, True):
            tm, ch = L.embed(x, pos, size, perm)
            if group is not None:
                g = np.asarray(group); ug = np.unique(g)
                tm = np.stack([tm[g == u].mean(0) for u in ug]); ch = np.stack([ch[g == u].mean(0) for u in ug])
            tag = f"{size}{'_perm' if perm else ''}"
            out[f"ubm_{tag}_tm"] = tm.astype(np.float32); out[f"ubm_{tag}_ch"] = ch.astype(np.float16)


def sleep_unit(ds, unit):
    from scipy import signal
    if ds == "hmc":
        shard = None
        for p in sorted(glob.glob(f"{L.DATA}/hmc/train-*.parquet")):
            import pyarrow.parquet as pq
            if unit in set(pq.read_table(p, columns=["recording"]).column(0).to_pylist()):
                shard = p; break
        eeg, fs, onsets, st = L.load_hmc(unit, shard)
    else:
        eeg, fs, onsets, st = L.load_zan(unit, f"{L.DATA}/ds007181")
    T = eeg.shape[1]
    # label-free stride: every 3rd 30-s epoch that lies fully inside the recording
    keep = np.array([(i % 3 == 0) and (o >= 0) and (int(round((o + 30) * fs)) <= T) for i, o in enumerate(onsets)])
    on, y = onsets[keep], st[keep]
    out = dict(y=y.astype(np.int64), t=on, unit=np.array([unit] * len(on)), subj=np.array([unit] * len(on)),
               task=np.array(["sleep"] * len(on)))
    H, names, ok = L.hand_sleep(eeg, fs, on)
    out["hand"] = H
    hp = L.bandpass(eeg * 1e6, fs, 0.5, 100.0) if fs > 200 else eeg * 1e6
    E, _ = L._epochs(hp, fs, on)
    out["amp"] = L.amp_twin(E, fs)
    lp = L.bandpass(eeg, fs, 0.1, 35.0, order=2)  # common 35 Hz low-pass (as W3) for UBM input
    raw = L.make_raw(lp, fs, L.SLEEP_EEG)
    starts = np.concatenate([on + d for d in (0.0, 11.0, 22.0)])
    group = np.concatenate([np.arange(len(on))] * 3)
    embed_all(raw, starts, out, group)
    return out


EYES_TASKS = ["eyesclosed", "eyesopen", "mathematic", "memory", "music"]


def eyes_unit(unit):
    import mne
    outs = []
    for k, task in enumerate(EYES_TASKS):
        f = f"{L.DATA}/ds004148/{unit}/ses-session1/eeg/{unit}_ses-session1_task-{task}_eeg.vhdr"
        raw = mne.io.read_raw_brainvision(f, preload=True, verbose=False)
        raw.pick(L.TEN20)
        dur = raw.n_times / raw.info["sfreq"]
        starts = np.arange(10.0, dur - WIN - 2.0, WIN)
        o = dict(y=np.full(len(starts), k), t=starts, unit=np.array([f"{unit}_{task}"] * len(starts)),
                 subj=np.array([unit] * len(starts)), task=np.array([task] * len(starts)))
        sig = L.hand_signal(raw)
        o["hand"] = L.hand_general(L.cut(sig, starts, WIN), L.TEN20)
        r2 = raw.copy().filter(0.5, None, verbose=False)
        fs = raw.info["sfreq"]
        o["amp"] = L.amp_twin(L.cut(r2.get_data() * 1e6, starts, WIN, fs), fs)
        embed_all(raw, starts, o)
        outs.append(o)
    return {k: np.concatenate([o[k] for o in outs]) for k in outs[0]}


def mi_unit(unit):
    import mne, pandas as pd
    outs = []
    for run in (4, 8, 12):
        base = f"{L.DATA}/ds004362/{unit}/eeg/{unit}_task-motion_run-{run}"
        raw = mne.io.read_raw_eeglab(base + "_eeg.set", preload=True, verbose=False)
        low = {c.lower().strip("."): c for c in raw.ch_names}
        raw.pick([low[c.lower()] for c in L.MI_CH])
        raw.rename_channels({low[c.lower()]: c for c in L.MI_CH})
        ev = pd.read_csv(base + "_events.tsv", sep="\t")
        dur = raw.n_times / raw.info["sfreq"]
        m = ev.value.astype(str).str.endswith(("T1", "T2")) & (ev.onset + WIN <= dur - 0.01)
        starts = ev.onset.values[m].astype(float)
        y = np.array([0 if s.endswith("T1") else 1 for s in ev.value.values[m].astype(str)])  # T1 left, T2 right
        o = dict(y=y, t=starts, unit=np.array([f"{unit}_run{run}"] * len(starts)),
                 subj=np.array([unit] * len(starts)), task=np.array([f"run{run}"] * len(starts)))
        sig = L.hand_signal(raw)
        o["hand"] = L.hand_general(L.cut(sig, starts, WIN), L.MI_CH)
        fs = raw.info["sfreq"]
        r2 = raw.copy().filter(0.5, None, verbose=False)
        o["amp"] = L.amp_twin(L.cut(r2.get_data() * 1e6, starts, WIN, fs), fs)
        embed_all(raw, starts, o)
        outs.append(o)
    return {k: np.concatenate([o[k] for o in outs]) for k in outs[0]}


def synthetic_unit(unit):
    """Dry run: random signals, random labels; exercises the whole pipeline."""
    rng = np.random.default_rng(abs(hash(unit)) % 2**32)
    fs = 256.0; x = rng.standard_normal((4, int(fs * 600))) * 2e-5
    on = np.arange(0, 560, 30.0)
    out = dict(y=rng.integers(0, 5, len(on)), t=on, unit=np.array([unit] * len(on)), subj=np.array([unit] * len(on)),
               task=np.array(["syn"] * len(on)))
    out["hand"], _, _ = L.hand_sleep(x, fs, on)
    E, _ = L._epochs(x * 1e6, fs, on); out["amp"] = L.amp_twin(E, fs)
    raw = L.make_raw(x, fs, L.SLEEP_EEG)
    embed_all(raw, np.concatenate([on + d for d in (0.0, 11.0, 22.0)]), out,
              np.concatenate([np.arange(len(on))] * 3))
    return out


if __name__ == "__main__":
    ds, unit = sys.argv[1], sys.argv[2]
    d = f"{L.WORK}/{ds}"; os.makedirs(d, exist_ok=True)
    path = f"{d}/{unit}.npz"
    if os.path.exists(path):
        sys.exit(0)
    t0 = time.time()
    out = {"hmc": lambda: sleep_unit("hmc", unit), "zan": lambda: sleep_unit("zan", unit),
           "eyes": lambda: eyes_unit(unit), "mi": lambda: mi_unit(unit), "syn": lambda: synthetic_unit(unit)}[ds]()
    L.atomic_savez(path, **out)
    print(f"{ds} {unit} n={len(out['y'])} {time.time() - t0:.0f}s", flush=True)
