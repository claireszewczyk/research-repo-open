"""Build one ds003570 subject: download, screen, window, embed (UBM + PERM), HAND, nuisance, behaviour.
Never reads participants.tsv (labels are joined only in analysis.py).
Usage: python build_subject.py sub-005 [--synthetic]
"""
import json, os, subprocess, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
import mne
import pandas as pd
from scipy import signal

MONT = ["Fp1", "Fp2", "F3", "Fz", "F4", "C3", "Cz", "C4", "P3", "Pz", "P4", "O1", "O2"]
REG = {"front": [0, 1, 2, 3, 4], "cent": [5, 6, 7], "par": [8, 9, 10], "occ": [11, 12]}
BANDS = [(1, 4), (4, 8), (8, 13), (13, 30), (30, 75)]
NWIN, WLEN, START0 = 150, 8.0, 10.0
B = "https://s3.amazonaws.com/openneuro.org/ds003570"
DATA = "DATA_DIR/data/ds003570"
OUT = "DATA_DIR/w2_76/results/subjects"


def fetch(url, dst):
    subprocess.run(["curl", "-s", "--retry", "4", "-o", dst + ".part", url], check=True)
    os.replace(dst + ".part", dst)


def slope(f, p):
    m = (f >= 2) & (f <= 40) & ~((f >= 7) & (f <= 14))
    lf, lp = np.log10(f[m]), np.log10(p[..., m] + 1e-30)
    A = np.vstack([lf, np.ones_like(lf)]).T
    coef = np.linalg.lstsq(A, lp.reshape(-1, lp.shape[-1]).T, rcond=None)[0]
    return coef[0].reshape(lp.shape[:-1])


def hand(x, sf=200.0):
    """x (W, 13, T) -> (W, 40)."""
    f, p = signal.welch(x, fs=sf, nperseg=400, axis=-1)
    tot = p[..., (f >= 1) & (f <= 75)].sum(-1) + 1e-30
    bp = {b: p[..., (f >= lo) & (f < hi)].sum(-1) for b, (lo, hi) in enumerate(BANDS)}
    feats, names = [], []
    for b in range(5):
        rel = np.log(bp[b] / tot + 1e-12)
        for r, idx in REG.items():
            feats.append(rel[:, idx].mean(1)); names.append(f"relpow_{BANDS[b][0]}-{BANDS[b][1]}_{r}")
    fr = REG["front"]
    feats.append(np.log(bp[1][:, fr].mean(1) / (bp[2][:, fr].mean(1) + 1e-30))); names.append("front_theta_alpha")
    feats.append(np.log(bp[2][:, 4] + 1e-30) - np.log(bp[2][:, 2] + 1e-30)); names.append("front_alpha_asym_F4-F3")
    fpd = p[:, :2][..., (f >= 0.5) & (f < 3)].sum(-1).mean(1) / tot[:, :2].mean(1)
    feats.append(np.log(fpd + 1e-12)); names.append("Fp_delta_blink")
    sl = slope(f, p)
    for r, idx in REG.items():
        feats.append(sl[:, idx].mean(1)); names.append(f"slope_{r}")
    d1, d2 = np.diff(x, axis=-1), np.diff(x, n=2, axis=-1)
    v0, v1, v2 = x.var(-1) + 1e-30, d1.var(-1) + 1e-30, d2.var(-1) + 1e-30
    mob = np.sqrt(v1 / v0); comp = np.sqrt(v2 / v1) / mob
    feats += [mob.mean(1), comp.mean(1), np.log(np.abs(d1).mean(-1) + 1e-30).mean(1), np.log(v0).mean(1)]
    names += ["hjorth_mob", "hjorth_comp", "line_length", "log_var"]
    return np.nan_to_num(np.stack(feats, -1)), names


def load(sub, synthetic):
    if synthetic:
        sf, dur = 512.0, 900.0
        rng = np.random.default_rng(0)
        data = np.cumsum(rng.standard_normal((13, int(sf * dur))), 1) * 1e-7
        data += 1e-5 * np.sin(2 * np.pi * 10 * np.arange(data.shape[1]) / sf)
        info = mne.create_info(MONT, sf, "eeg")
        return mne.io.RawArray(data, info), {"n_flat_all": 0}, pd.DataFrame({"value": ["Correct - Function!", "x_deviantF"]})
    os.makedirs(DATA, exist_ok=True)
    stem = f"{sub}_task-AuditoryOddballChords"
    for ext in ["eeg.set", "eeg.fdt", "events.tsv"]:
        dst = f"{DATA}/{stem}_{ext}"
        if not os.path.exists(dst):
            fetch(f"{B}/{sub}/eeg/{stem}_{ext}", dst)
    # Direct EEGLAB reader: several uploads have a .fdt shorter than the header says, so read the
    # complete samples that exist (column-major float32, channels fastest) and record the truncation.
    import scipy.io as sio
    E = sio.loadmat(f"{DATA}/{stem}_eeg.set", squeeze_me=True, struct_as_record=False, variable_names=["EEG"])["EEG"]
    labels = [c.labels for c in E.chanlocs]
    nb, pnts, sf = int(E.nbchan), int(E.pnts), float(E.srate)
    fsz = os.path.getsize(f"{DATA}/{stem}_eeg.fdt")
    ns = min(pnts, fsz // (nb * 4))
    mm = np.memmap(f"{DATA}/{stem}_eeg.fdt", dtype="<f4", mode="r", shape=(ns, nb))
    missing = [c for c in MONT if c not in labels]
    keep = [c for c in MONT if c in labels]
    data = np.stack([np.asarray(mm[:, labels.index(c)], dtype=np.float64) for c in keep]) * 1e-6  # uV -> V
    del mm
    raw = mne.io.RawArray(data, mne.create_info(keep, sf, "eeg"))
    ev = pd.read_csv(f"{DATA}/{stem}_events.tsv", sep="\t")
    meta = {"orig_nchan": nb, "missing": missing, "header_pnts": pnts, "read_pnts": int(ns),
            "truncated_frac": float(1 - ns / pnts)}
    return raw, meta, ev


def main(sub, synthetic=False):
    t0 = time.time()
    os.makedirs(OUT, exist_ok=True)
    try:
        raw, meta, ev = load(sub, synthetic)
    except Exception as e:  # unreadable/truncated file -> excluded by screening rule
        meta = {"include": False, "load_error": repr(e)[:300], "secs": time.time() - t0}
        tmp = f"{OUT}/{sub}.tmp.npz"; np.savez(tmp, meta=json.dumps(meta)); os.replace(tmp, f"{OUT}/{sub}.npz")
        for ext in ["eeg.set", "eeg.fdt"]:
            fp = f"{DATA}/{sub}_task-AuditoryOddballChords_{ext}"
            if os.path.exists(fp): os.remove(fp)
        print(sub, json.dumps(meta)); return
    sf, dur = raw.info["sfreq"], raw.times[-1]
    X = raw.get_data()
    std = X.std(1)
    flat = int((std < 1e-7).sum()); railed = int((np.abs(X).max(1) > 0.5).sum())
    meta.update(sfreq=sf, duration=float(dur), n_flat=flat, n_railed=railed, n_present=len(raw.ch_names))
    ok = sf >= 200 and dur >= 600 and (len(raw.ch_names) - flat - railed) >= 10 and not meta.get("missing")
    meta["include"] = bool(ok)
    # nuisance (raw, pre-processor)
    f, p = signal.welch(X[:, : int(min(dur, 300) * sf)], fs=sf, nperseg=int(sf * 2), axis=-1)
    line = p[:, (f >= 59) & (f <= 61)].sum(-1) / (p[:, (f >= 1) & (f <= 100)].sum(-1) + 1e-30)
    meta.update(line60=float(np.log(np.median(line) + 1e-12)), logvar_raw=float(np.log(np.median(X.var(1)) + 1e-30)))
    # behaviour
    vals = ev[ev.columns[-1]].astype(str)
    ndev = int(vals.str.contains("deviant").sum()); ncor = int(vals.str.startswith("Correct").sum())
    meta.update(n_deviant_events=ndev, n_correct=ncor, behav_rate=float(ncor / max(ndev, 1)),
                n_correct_func=int((vals == "Correct - Function!").sum()), n_correct_exem=int((vals == "Correct - Exemplar!").sum()))
    res = {"meta": meta}
    if ok:
        if flat or railed:  # zero bad channels rather than drop (keeps montage fixed)
            bad = (std < 1e-7) | (np.abs(X).max(1) > 0.5)
            raw._data[bad] = 0.0
        last = dur - WLEN - 1
        starts = np.linspace(START0, last, NWIN)
        raw.set_montage("standard_1020", on_missing="ignore")
        inp = C.preprocess(raw, starts)
        x = inp["x"].numpy() if hasattr(inp["x"], "numpy") else np.asarray(inp["x"])
        ubm = C.embed(inp, perm=None); prm = C.embed(inp, perm=0)
        hf, hn = hand(x)
        res.update(ubm=ubm, perm=prm, hand=hf, starts=starts, frac=starts / dur)
        meta["hand_names"] = hn; meta["x_shape"] = list(x.shape)
    meta["secs"] = time.time() - t0
    tmp = f"{OUT}/{sub}.tmp.npz"
    np.savez(tmp, meta=json.dumps(meta), **{k: v for k, v in res.items() if k != "meta"})
    os.replace(tmp, f"{OUT}/{sub}.npz")
    if not synthetic:
        for ext in ["eeg.set", "eeg.fdt"]:
            fp = f"{DATA}/{sub}_task-AuditoryOddballChords_{ext}"
            if os.path.exists(fp): os.remove(fp)
    print(sub, json.dumps({k: v for k, v in meta.items() if k != "hand_names"}))


if __name__ == "__main__":
    main(sys.argv[1], "--synthetic" in sys.argv)
