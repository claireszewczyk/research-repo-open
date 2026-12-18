"""prep.py <lab> <unit> : one fresh process per night. Load PSG + expert stages, keep the lab's EEG montage
(HMC 4 ch F4 C4 O2 C3; ZAN 6 ch F3 F4 C3 C4 O1 O2, as in W5), resample EEG/EOG/EMG to 200 Hz, choose
N_SEL epochs evenly spaced over the scored record (label-free), cache to WORK/prep/<lab>/<unit>.npz.
EOG/EMG are kept ONLY as artefact donors for OTHER nights; no arm uses them as features.
lab SYN = synthetic night for the dry run."""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib  # noqa: E402
import mne  # noqa: E402

mne.set_log_level("ERROR")
N_SEL = 48
HMC_MAP = {"W": 0, "N1": 1, "N2": 2, "N3": 3, "R": 4}
ZAN_MAP = {"W": 0, "N1": 1, "N2": 2, "N3": 3, "REM": 4, "R": 4}


def load(lab, unit):
    if lab == "HMC":
        import pyarrow.parquet as pq
        rec = pd.read_parquet("DATA_DIR/data/hmc/recordings/train-00000-of-00001.parquet")
        i = int(np.where(rec.recording.values == unit)[0][0]); shard = i // 8
        p = f"DATA_DIR/data/hmc/data/train-{shard:05d}-of-00019.parquet"
        t = pq.read_table(p, filters=[("recording", "=", unit)]).to_pandas().sort_values("epoch")
        if len(t) == 0:
            raise RuntimeError(f"{unit} not in shard {shard}")
        r0 = t.iloc[0]
        gain = (np.array(r0.phys_max) - np.array(r0.phys_min)) / (np.array(r0.dig_max) - np.array(r0.dig_min))
        off = np.array(r0.phys_min) - gain * np.array(r0.dig_min)
        sig = np.concatenate([np.stack(list(s)).astype(np.float64) for s in t.signal], 1)
        sig = (sig * gain[:, None] + off[:, None]) * 1e-6
        chn = [c.replace("EEG ", "").replace("EOG ", "").replace("EMG ", "") for c in r0.channels]
        raw = mne.io.RawArray(sig, mne.create_info(chn, 256.0, "eeg"))
        # W5 harmonisation (two filter settings in HMC): low-pass EEG/EOG at 35 Hz, chin high-pass 1 Hz
        raw.filter(None, 35.0, picks=["F4-M1", "C4-M1", "O2-M1", "C3-M2", "E1-M2"])
        eeg_map = {"F4-M1": "F4", "C4-M1": "C4", "O2-M1": "O2", "C3-M2": "C3"}
        eog, emg = "E1-M2", "chin"
        ep = pd.DataFrame(dict(onset=t.onset_s.astype(float).values, y=t.stage.map(HMC_MAP).fillna(-1).astype(int).values))
    elif lab == "ZAN":
        eeg_map = {"F3-M2": "F3", "F4-M1": "F4", "C3-M2": "C3", "C4-M1": "C4", "O1-M2": "O1", "O2-M1": "O2"}
        eog, emg = "E1-M2", "Chin 1-Chin 2"
        raw = mne.io.read_raw_edf(f"DATA_DIR/data/zan/{unit}.edf", include=list(eeg_map) + [eog, emg], preload=True)
        ev = pd.read_csv(f"DATA_DIR/data/zan/{unit}.events.tsv", sep="\t")
        ep = pd.DataFrame(dict(onset=ev.onset.astype(float), y=ev["stage"].astype(str).str.strip().map(ZAN_MAP).fillna(-1).astype(int)))
    elif lab == "SYN":  # dry run: 3 h synthetic night with fake stage-dependent alpha/delta
        rng = np.random.default_rng(int(unit[-2:]))
        T = int(256 * 3 * 3600); n_ep = T // (256 * 30)
        y = np.repeat(rng.integers(0, 5, n_ep // 10 + 1), 10)[:n_ep]
        tt = np.arange(T) / 256
        amp_d = np.repeat(np.where(y == 3, 60, 10), 256 * 30)[:T]; amp_a = np.repeat(np.where(y == 0, 20, 4), 256 * 30)[:T]
        sig = []
        for c in range(4):
            s = rng.standard_normal(T) * 8 + amp_d * np.sin(2 * np.pi * 1.0 * tt + c) + amp_a * np.sin(2 * np.pi * 10 * tt)
            sig.append(s)
        sig += [rng.standard_normal(T) * 30, rng.standard_normal(T) * 5]
        raw = mne.io.RawArray(np.array(sig) * 1e-6, mne.create_info(["F4-M1", "C4-M1", "O2-M1", "C3-M2", "E1-M2", "chin"], 256.0, "eeg"))
        eeg_map = {"F4-M1": "F4", "C4-M1": "C4", "O2-M1": "O2", "C3-M2": "C3"}; eog, emg = "E1-M2", "chin"
        ep = pd.DataFrame(dict(onset=np.arange(n_ep) * 30.0, y=y))
    else:
        raise ValueError(lab)
    raw.resample(lib.FS)
    eeg = raw.copy().pick(list(eeg_map)).rename_channels(eeg_map)
    chs = [c for c in lib.SLEEP_CH if c in eeg.ch_names]
    eeg.reorder_channels(chs)
    exg = raw.copy().pick([eog, emg])
    exg.filter(0.3, None, picks=[eog]); exg.filter(10.0, None, picks=[emg])
    dur = eeg.n_times / lib.FS
    ep = ep[(ep.onset >= 0) & (ep.onset + 30 <= dur)].sort_values("onset").drop_duplicates("onset").reset_index(drop=True)
    return eeg, exg, ep


def prep(lab, unit):
    out = f"{lib.WORK}/prep/{lab}/{unit}.npz"
    os.makedirs(os.path.dirname(out), exist_ok=True)
    if os.path.exists(out):
        print("exists", out); return
    eeg, exg, ep = load(lab, unit)
    sc = np.where(ep.y.values >= 0)[0]
    lo, hi = sc[0], sc[-1] + 1
    sel = np.unique(np.round(np.linspace(lo, hi - 1, N_SEL)).astype(int))  # label-free, evenly spaced
    X = eeg.get_data().astype(np.float32)
    e = exg.get_data().astype(np.float32)
    lib.atomic_savez(out, X=X, ch=np.array(eeg.ch_names), eog=e[0], emg=e[1], onset=ep.onset.values[sel],
                     y=ep.y.values[sel].astype(int), frac=(ep.onset.values[sel] - ep.onset.values[lo]) /
                     (ep.onset.values[hi - 1] + 30 - ep.onset.values[lo]),
                     stage_counts=np.bincount(ep.y.values[sc], minlength=5), n_epochs=np.array(len(ep)),
                     rec_hours=np.array(X.shape[1] / lib.FS / 3600), lab=np.array(lab), unit=np.array(unit))
    print("prep", lab, unit, X.shape, "sel", len(sel), "stages", np.bincount(ep.y.values[sel][ep.y.values[sel] >= 0], minlength=5), flush=True)


if __name__ == "__main__":
    prep(sys.argv[1], sys.argv[2])
