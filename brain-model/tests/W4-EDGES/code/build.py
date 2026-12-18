"""build.py <ds> <sub>: one fresh process per recording.
Reads the PSG EDF + expert stages, computes HAND/EXG on every scored epoch (for per-recording z-scoring),
samples epochs per class (seeded by recording name), embeds the sampled epochs with UBM small/base and their
PERM twins (two 8-s windows at epoch onset+7 s and +15 s, averaged, as in CHECK home-turf), saves npz atomically."""
import glob, os, sys, time, zlib
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib  # noqa
import mne  # noqa
mne.set_log_level("ERROR")

NPER = 30  # max sampled epochs per class (W_pre, W_waso, N1, N2, N3, R)
STAGE_MAP_BOAS = {0: 0, 1: 1, 2: 2, 3: 3, 4: 4}
STAGE_MAP_ZAN = {"W": 0, "N1": 1, "N2": 2, "N3": 3, "REM": 4}


def load(ds, sub):
    if ds == "ds005555":
        stem = f"{lib.RAW}/{ds}/{sub}/eeg/{sub}_task-Sleep_acq-psg"
        raw = mne.io.read_raw_edf(stem + "_eeg.edf", preload=False)
        eeg = {"PSG_" + c: c for c in lib.SLEEP_CH}
        exg = {"PSG_EOG": "EOG", "PSG_EMG": "EMG"}
        if "PSG_EOG" not in raw.ch_names and "PSG_EOGL" in raw.ch_names:  # some nights have EOGL/EOGR (D8)
            exg = {"PSG_EOGL": "EOG", "PSG_EMG": "EMG"}
        raw = raw.pick(list(eeg) + list(exg)).load_data()
        ev = pd.read_csv(stem + "_events.tsv", sep="\t")
        st = ev.stage_hum.map(STAGE_MAP_BOAS)
    else:
        stem = f"{lib.RAW}/{ds}/{sub}/eeg/{sub}_task-sleep_acq-PSG"
        raw = mne.io.read_raw_edf(stem + "_eeg.edf", preload=False)
        low = {c.lower().replace(" ", ""): c for c in raw.ch_names}
        def find(n):
            return low[n.lower().replace(" ", "")]
        eeg = {find(f"{c}-M{'2' if c[-1] in '13' else '1'}"): c for c in lib.SLEEP_CH}
        exg = {find("E1-M2"): "EOG1", find("E2-M2"): "EOG2", find("Chin 1-Chin 2"): "EMG"}
        # memory: 1024 Hz x 24 ch nights do not fit; pick the 9 used channels, load, resample to 256 Hz (D6)
        raw = raw.pick(list(eeg) + list(exg)).load_data()
        if raw.info["sfreq"] > 256:
            raw.resample(256.0, npad="auto", verbose=False)
        ev = pd.read_csv(stem + "_events.tsv", sep="\t")
        st = ev["stage"].astype(str).str.strip().map(STAGE_MAP_ZAN)
    ev = ev.assign(y=st)
    dur = raw.n_times / raw.info["sfreq"]
    ev = ev[ev.y.notna() & (ev.onset >= 0) & (ev.onset + 30 <= dur)].copy()
    ev["y"] = ev.y.astype(int)
    r_eeg = raw.copy().pick(list(eeg)).rename_channels(eeg)
    r_eeg.reorder_channels(lib.SLEEP_CH)
    r_eeg.set_channel_types({c: "eeg" for c in lib.SLEEP_CH})
    r_eeg.set_montage("standard_1005")
    r_exg = raw.copy().pick(list(exg)).rename_channels(exg)
    r_exg.set_channel_types({c: "eeg" for c in r_exg.ch_names})
    return r_eeg, r_exg, ev.reset_index(drop=True), dur


def build(ds, sub):
    out = f"{lib.WORK}/{ds}_{sub}.npz"
    os.makedirs(lib.WORK, exist_ok=True)
    if os.path.exists(out):
        print("exists", out); return
    t0 = time.time()
    r_eeg, r_exg, ev, dur = load(ds, sub)
    y_all = ev.y.values
    on_all = ev.onset.values.astype(float)
    sleep_idx = np.where(y_all > 0)[0]
    if len(sleep_idx) == 0:
        raise RuntimeError("no sleep epochs")
    so_t, last_t = on_all[sleep_idx[0]], on_all[sleep_idx[-1]]
    waso = (y_all == 0) & (on_all > so_t) & (on_all < last_t)
    post = (on_all >= so_t) & (on_all <= last_t)
    # HAND / EXG on all scored epochs (z-score statistics from all epochs, label-free)
    sig = lib.hand_signal(r_eeg)
    xs = lib.hand_signal(r_exg)
    H, X = [], []
    for i in range(0, len(on_all), 64):
        xe = lib.cut(sig, on_all[i:i + 64], 30.0)
        h, hn = lib.hand_sleep(xe, lib.SLEEP_CH); H.append(h)
        xx = lib.cut(xs, on_all[i:i + 64], 30.0)
        e, en = lib.exg_features(xx, r_exg.ch_names); X.append(e)
    H, X = np.concatenate(H), np.concatenate(X)
    Hz = (H - H.mean(0)) / (H.std(0) + 1e-6)
    Xz = (X - X.mean(0)) / (X.std(0) + 1e-6)
    # sample epochs: classes W_pre(0) W_waso(5) N1 N2 N3 R
    cls = y_all.copy(); cls[waso] = 5
    rng = np.random.default_rng(zlib.crc32(f"{ds}_{sub}".encode()))
    keep = []
    for c in range(6):
        idx = np.where(cls == c)[0]
        idx = idx[(on_all[idx] + 7 >= 0) & (on_all[idx] + 23 <= dur)]
        if len(idx):
            keep += list(rng.choice(idx, min(NPER, len(idx)), replace=False))
    keep = np.array(sorted(keep))
    on = on_all[keep]
    res = dict(y=y_all[keep], waso=waso[keep].astype(np.int8), post=post[keep].astype(np.int8), onset=on,
               t_rec=on / 3600.0, t_so=(on - so_t) / 3600.0,
               hand=H[keep], handz=Hz[keep], exg=X[keep], exgz=Xz[keep],
               hand_names=np.array(hn), exg_names=np.array(en),
               n_epochs_all=np.array(len(on_all)), stage_counts_all=np.bincount(y_all, minlength=5),
               waso_all=np.array(int(waso.sum())))
    starts = np.concatenate([on + 7.0, on + 15.0])
    n = len(on)
    for size in ("small", "base"):
        x, pos = lib.ubm_inputs(r_eeg, starts, 8.0, size)
        for perm in (False, True):
            e = lib.embed(x, pos, size, perm)
            res[f"{size}{'_perm' if perm else ''}"] = ((e[:n] + e[n:]) / 2).astype(np.float32)
    res["secs"] = np.array(time.time() - t0)
    lib.atomic_savez(out, **res)
    print("saved", ds, sub, n, {k: res[k].shape for k in ("hand", "small", "base")}, f"{time.time()-t0:.0f}s", flush=True)


if __name__ == "__main__":
    build(sys.argv[1], sys.argv[2])
