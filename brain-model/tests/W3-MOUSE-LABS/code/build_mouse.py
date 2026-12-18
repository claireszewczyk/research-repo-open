"""Build one mouse (fresh process per mouse): sample 8-s windows, UBM-preprocess per real recording, HAND inputs.
Usage: build_mouse.py sub-001   (or --synthetic for the dry run). Writes $WORK/mouse_parts/<sub>.npz atomically."""
import glob, json, os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from w3lib import DATA, WORK, POS_PRIMARY, POS_EMG, preprocess

NWIN = 600            # windows per mouse, uniform random over all eligible windows (natural class mix)
KEY = {1: 0, 2: 1, 3: 2}   # MSSV stage key decoded in round 2: 1=W, 2=NREM, 3=REM; 4 and anything else dropped
SF = 128.0


def windows_from_labels(st):
    """Eligible 8-s windows = epoch pairs (2k, 2k+1) with the same valid label.
    trans = 1 if the epoch just before or just after the pair has a different code (incl. 4/unscored)."""
    out = []
    for k in range(len(st) // 2):
        a, b = 2 * k, 2 * k + 1
        if st[a] in KEY and st[a] == st[b]:
            prev = st[a - 1] if a > 0 else st[a]; nxt = st[b + 1] if b + 1 < len(st) else st[b]
            out.append((a, KEY[st[a]], int(prev != st[a] or nxt != st[b])))
    return out


def build(sub, runs, lab, seed, outp):
    """runs: list of (eeg_volts, emg_volts, stage_codes)."""
    cand = []
    for ri, (eeg, emg, st) in enumerate(runs):
        n_ep = min(len(st), len(eeg) // int(4 * SF))
        for a, c, tr in windows_from_labels(np.asarray(st[:n_ep])):
            if (a * 4 + 8) * SF <= len(eeg): cand.append((ri, a * 4.0, c, tr))
    rng = np.random.default_rng(seed)
    idx = np.sort(rng.choice(len(cand), min(NWIN, len(cand)), replace=False))
    sel = [cand[i] for i in idx]
    X1, X2, ER, MR, Y, TR, RUN, T0 = [], [], [], [], [], [], [], []
    for ri, (eeg, emg, st) in enumerate(runs):
        ss = [s for s in sel if s[0] == ri]
        if not ss: continue
        starts = [s[1] for s in ss]
        x1, _ = preprocess(eeg[None], SF, starts, [POS_PRIMARY])
        x2, _ = preprocess(np.stack([eeg, emg]), SF, starts, [POS_PRIMARY, POS_EMG])
        X1.append(x1); X2.append(x2)
        for s in ss:
            i0 = int(s[1] * SF); ER.append(eeg[i0:i0 + int(8 * SF)] * 1e6); MR.append(emg[i0:i0 + int(8 * SF)] * 1e6)
            Y.append(s[2]); TR.append(s[3]); RUN.append(ri); T0.append(s[1])
    np.savez(outp + ".tmp.npz", x1=np.concatenate(X1), x2=np.concatenate(X2), eeg_raw=np.array(ER, np.float32),
             emg_raw=np.array(MR, np.float32), y=np.array(Y), trans=np.array(TR), run=np.array(RUN), t0=np.array(T0),
             sub=np.array([sub] * len(Y)), lab=np.array([lab] * len(Y)), n_candidates=len(cand))
    os.replace(outp + ".tmp.npz", outp)
    from collections import Counter
    print(sub, lab, "cand", len(cand), "sel", Counter(Y), "trans", int(np.sum(TR)), flush=True)


def main():
    import mne
    mne.set_log_level("ERROR")
    os.makedirs(f"{WORK}/mouse_parts", exist_ok=True)
    if sys.argv[1] == "--synthetic":
        rng = np.random.default_rng(0); n_ep = 3000
        st = np.repeat(rng.choice([1, 2, 3, 4], n_ep // 10, p=[.45, .45, .07, .03]), 10)
        t = np.arange(n_ep * 4 * int(SF)) / SF
        eeg = rng.standard_normal(len(t)) * 50e-6 + np.sin(2 * np.pi * 2 * t) * 30e-6
        emg = rng.standard_normal(len(t)) * 20e-6
        build("sub-SYN", [(eeg, emg, st), (eeg[::-1].copy(), emg, st[::-1].copy())], "lab_syn", 999, f"{WORK}/mouse_parts/sub-SYN.npz")
        return
    sub = sys.argv[1]; outp = f"{WORK}/mouse_parts/{sub}.npz"
    if os.path.exists(outp): print("exists", sub); return
    labs = pd.read_csv(f"{DATA}/ds006366/participants.tsv", sep="\t").set_index("participant_id")["lab"].to_dict()
    runs = []
    for edf in sorted(glob.glob(f"{DATA}/ds006366/{sub}/eeg/*_eeg.edf")):
        raw = mne.io.read_raw_edf(edf, preload=True)
        assert abs(raw.info["sfreq"] - SF) < 1e-6, raw.info["sfreq"]
        eeg = raw.get_data(picks=["EEG1"])[0]; emg = raw.get_data(picks=["EMG"])[0]; del raw
        st = pd.read_csv(edf.replace("_eeg.edf", "_events.tsv"), sep="\t")["stage"].astype(int).values
        runs.append((eeg, emg, st))
    build(sub, runs, labs[sub], int(sub[-3:]), outp)


if __name__ == "__main__":
    main()
