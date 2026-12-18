"""W6 BCI few-trial calibration: per-subject feature builder.

Usage: python build.py <dataset> <subject>      (dataset in ds004362, ds007221, ds006593, synth_mi, synth_erp)
One fresh process per subject. Writes cache/<dataset>/<subject>.npz atomically.

Per trial it stores
  MI : label (0=left,1=right), run index, band covariances (10 bands, lwf) on [0.5,4.0] s post-cue,
       EOG/EMG log-variance (ds007221 only, boring twin), UBM readouts.
  ERP: label (1=target), inquiry index, 0-0.8 s epoch at 100 Hz (0.5-20 Hz), UBM readouts.
UBM readouts for each of {small, base} x {real, perm} on the full montage, plus {small, base} real on the
'kill' montage (frontal + temporal channels removed):
  tm = mean over all channels and the readout time tokens   (D)
  ch = per-channel mean over readout time tokens for 7 pre-specified channels (7*D)
  tt = per-time-token channel mean, concatenated over readout tokens (n_tok*D)
Token map: 200 Hz, 0.5-s patches, 16 tokens per 8-s window, channel-major (C x 16).
The processor (resample 200 Hz, notch, 0.1 Hz HP, robust scaling) is applied to each run (= recording)
separately; PERM uses exactly the same processed inputs.
"""
import copy
import logging
import os
import re
import shutil
import sys
import tempfile
import urllib.request
import warnings

import numpy as np
from scipy import signal

warnings.filterwarnings("ignore")
logging.getLogger("neuralset").setLevel(logging.ERROR)
logging.getLogger("mne").setLevel(logging.ERROR)
os.environ.setdefault("LOGURU_LEVEL", "ERROR")

W6 = "DATA_DIR/w6"
S3 = "https://s3.amazonaws.com/openneuro.org"
PERM_SEED = 7

MI_MONT = ["Fp1", "Fp2", "F7", "F3", "Fz", "F4", "F8", "FC3", "FCz", "FC4", "T7", "C5", "C3", "C1", "Cz",
           "C2", "C4", "C6", "T8", "CP3", "CPz", "CP4", "P3", "Pz", "P4"]
MI_KILL = ["FC3", "FCz", "FC4", "C5", "C3", "C1", "Cz", "C2", "C4", "C6", "CP3", "CPz", "CP4", "P3", "Pz", "P4"]
MI_CH7 = ["FC3", "FC4", "C3", "Cz", "C4", "CP3", "CP4"]
ERP_MONT = ["Fp1", "Fp2", "F7", "F3", "Fz", "F4", "F8", "T7", "C3", "Cz", "C4", "T8", "P7", "P3", "Pz", "P4",
            "P8", "O1", "O2"]
ERP_KILL = ["C3", "Cz", "C4", "P3", "Pz", "P4", "O1", "O2"]
ERP_CH7 = ["Fz", "Cz", "Pz", "P3", "P4", "O1", "O2"]
FB = [(4, 8), (8, 12), (12, 16), (16, 20), (20, 24), (24, 28), (28, 32), (32, 36), (36, 40), (8, 30)]


def norm(n):
    n = n.strip().rstrip(".").replace(" ", "")
    return {"T3": "T7", "T4": "T8", "T5": "P7", "T6": "P8"}.get(n.upper(), n).upper()


def pick_rename(raw, names):
    """Pick channels by normalised name; rename to standard casing in `names` order."""
    lut = {norm(c): c for c in raw.ch_names}
    missing = [n for n in names if n.upper() not in lut]
    if missing:
        raise RuntimeError(f"missing {missing}")
    src = [lut[n.upper()] for n in names]
    raw = raw.copy().pick(src)
    raw.reorder_channels(src)
    raw.rename_channels(dict(zip(src, names)))
    raw.set_channel_types({n: "eeg" for n in names})
    raw.set_montage("standard_1005", on_missing="raise")
    return raw


def fetch(url, dst):
    for attempt in range(4):
        try:
            tmp = dst + ".part"
            with urllib.request.urlopen(url, timeout=120) as r, open(tmp, "wb") as f:
                shutil.copyfileobj(r, f, 1 << 22)
            os.replace(tmp, dst)
            return dst
        except Exception as e:  # noqa
            if attempt == 3:
                raise
            import time
            time.sleep(2 ** attempt)


# ------------------------------------------------------------------ loaders
def load_ds004362(sub, tmp):
    """Runs 4, 8, 12 = imagined left (T1) / right (T2) fist. Returns list of (raw, events) per run."""
    import mne
    import pandas as pd
    out = []
    for ri, run in enumerate([4, 8, 12]):
        base = f"{S3}/ds004362/{sub}/eeg/{sub}_task-motion_run-{run}"
        f = fetch(base + "_eeg.set", f"{tmp}/r{run}.set")
        ev = pd.read_csv(fetch(base + "_events.tsv", f"{tmp}/r{run}.tsv"), sep="\t")
        raw = mne.io.read_raw_eeglab(f, preload=True, verbose=False)
        lab = {"TASK2T1": 0, "TASK2T2": 1}
        e = [(float(o), lab[v]) for o, v in zip(ev.onset, ev.value) if v in lab]
        out.append((raw, e, ri))
    return out


def load_ds007221(sub, tmp):
    import mne
    import pandas as pd
    sys.path.insert(0, f"{W6}/code")
    from s3ls import ls
    keys = [k for k, _ in ls(f"ds007221/{sub}/") if "task-graz" in k]
    runs = sorted({re.search(r"(ses-\d+)/eeg/.*_run-(\d+)_", k).groups() for k in keys if "_run-" in k},
                  key=lambda x: (x[0], int(x[1])))
    out = []
    for ri, (ses, run) in enumerate(runs):
        base = f"{S3}/ds007221/{sub}/{ses}/eeg/{sub}_{ses}_task-graz_run-{run}"
        for ext in ("_eeg.vhdr", "_eeg.vmrk", "_eeg.eeg"):
            fetch(base + ext, f"{tmp}/{sub}_{ses}_task-graz_run-{run}{ext}")
        ev = pd.read_csv(fetch(base + "_events.tsv", f"{tmp}/r{ri}.tsv"), sep="\t")
        raw = mne.io.read_raw_brainvision(f"{tmp}/{sub}_{ses}_task-graz_run-{run}_eeg.vhdr", preload=True,
                                          verbose=False)
        os.remove(f"{tmp}/{sub}_{ses}_task-graz_run-{run}_eeg.eeg")
        lab = {"left_hand": 0, "right_hand": 1}
        e = [(float(o), lab[t]) for o, t in zip(ev.onset, ev.trial_type) if t in lab]
        out.append((raw, e, ri))
    return out


def load_ds006593(sub, tmp):
    import mne
    import pandas as pd
    base = f"{S3}/ds006593/{sub}/ses-01/eeg/{sub}_ses-01_task-MatrixCalibration_run-01"
    for ext in ("_eeg.vhdr", "_eeg.vmrk", "_eeg.eeg"):
        fetch(base + ext, f"{tmp}/{sub}_ses-01_task-MatrixCalibration_run-01{ext}")
    ev = pd.read_csv(fetch(base + "_events.tsv", f"{tmp}/ev.tsv"), sep="\t")
    raw = mne.io.read_raw_brainvision(f"{tmp}/{sub}_ses-01_task-MatrixCalibration_run-01_eeg.vhdr",
                                      preload=True, verbose=False)
    ev = ev[ev.trial_type.isin(["target", "nontarget"])]
    e = [(float(o), int(t == "target")) for o, t in zip(ev.onset, ev.trial_type)]
    return [(raw, e, 0)]


def load_synth(kind, sub, tmp):
    """Synthetic recording with a planted effect, for dry runs (no real data)."""
    import mne
    rng = np.random.default_rng(abs(hash(sub)) % 2 ** 31)
    fs = 250.0
    names = MI_MONT if kind == "mi" else ERP_MONT
    out = []
    for ri in range(2 if kind == "mi" else 1):
        T = int((200 if kind == "mi" else 340) * fs)
        x = rng.standard_normal((len(names), T)) * 10e-6
        e = []
        if kind == "mi":
            t = np.arange(T) / fs
            for k, on in enumerate(np.arange(6, 190, 8.0)):
                y = int(rng.integers(2))
                m = (t >= on) & (t < on + 4)
                ch = names.index("C3" if y == 0 else "C4")
                x[ch, m] *= 0.5  # ERD
                e.append((float(on), y))
        else:
            ons = []
            for q in range(100):
                t0 = 4 + q * 3.3
                tgt = int(rng.integers(10)) if q % 10 else -1
                for s in range(10):
                    on = t0 + s * 0.3
                    y = int(s == tgt)
                    if y:
                        i = int((on + 0.3) * fs)
                        x[names.index("Pz"), i:i + int(0.2 * fs)] += 8e-6
                    e.append((float(on), y))
        raw = mne.io.RawArray(x, mne.create_info(names, fs, "eeg"), verbose=False)
        out.append((raw, e, ri))
    return out


# ------------------------------------------------------------------ UBM
_ENC = {}


def encoders():
    import torch
    import universal_brain as ub
    torch.set_num_threads(int(os.environ.get("NTHREADS", "4")))
    if not _ENC:
        for size in ("small", "base"):
            e = ub.load_encoder(size, device="eeg", progress=False).eval()
            _ENC[(size, "real")] = e
            p = copy.deepcopy(e)
            g = torch.Generator().manual_seed(PERM_SEED)
            with torch.no_grad():
                for prm in p.parameters():
                    flat = prm.data.view(-1)
                    prm.data.copy_(flat[torch.randperm(flat.numel(), generator=g)].view_as(prm))
            _ENC[(size, "perm")] = p.eval()
        _ENC["proc"] = ub.load_processor("small", device="eeg")
    return _ENC


def embed_readouts(x, pos, groups, tok_idx, ch_idx, enc, batch=16):
    """x (W,C,1600) unique processed windows; item i reads window groups[i] at time tokens tok_idx[i].
    Each unique window is embedded once. Returns dict tm (N,D), ch (N,7D), tt (N,n_tok*D)."""
    import torch
    W, C = x.shape[:2]
    ys = []
    with torch.no_grad():
        for i in range(0, W, batch):
            xb = torch.as_tensor(x[i:i + batch], dtype=torch.float32)
            pb = torch.as_tensor(np.broadcast_to(pos, (len(xb),) + pos.shape).copy())
            y = enc(x=xb, channel_positions=pb).float().numpy()  # (B, C*16, D) channel-major
            ys.append(y.reshape(len(xb), C, 16, -1).astype(np.float32))
    Y = np.concatenate(ys)
    tm, ch, tt = [], [], []
    for g, ti in zip(groups, tok_idx):
        blk = Y[g][:, ti, :]  # (C, n_tok, D)
        tm.append(blk.mean((0, 1)))
        ch.append(blk[ch_idx].mean(1).reshape(-1))
        tt.append(blk.mean(0).reshape(-1))
    return {"tm": np.stack(tm).astype(np.float16), "ch": np.stack(ch).astype(np.float16),
            "tt": np.stack(tt).astype(np.float16)}


def process_windows(raw, starts):
    E = encoders()
    out = E["proc"](raw, starts=[float(s) for s in starts], duration=8.0)
    return out["x"].numpy().astype(np.float32), out["channel_positions"][0].numpy().astype(np.float32)


# ------------------------------------------------------------------ HAND
def bp(x, fs, lo, hi, order=4):
    sos = signal.butter(order, [lo, hi], btype="band", fs=fs, output="sos")
    return signal.sosfiltfilt(sos, x, axis=-1)


def lwf_cov(X):
    from pyriemann.estimation import Covariances
    return Covariances("lwf").fit_transform(X)


# ------------------------------------------------------------------ main
def build(ds, sub):
    kind = "erp" if ds in ("ds006593", "synth_erp") else "mi"
    mont = MI_MONT if kind == "mi" else ERP_MONT
    kill = MI_KILL if kind == "mi" else ERP_KILL
    ch7 = MI_CH7 if kind == "mi" else ERP_CH7
    tmp = tempfile.mkdtemp(dir=f"{W6}/data")
    try:
        if ds == "ds004362":
            runs = load_ds004362(sub, tmp)
        elif ds == "ds007221":
            runs = load_ds007221(sub, tmp)
        elif ds == "ds006593":
            runs = load_ds006593(sub, tmp)
        else:
            runs = load_synth(kind, sub, tmp)
        E = encoders()
        rec = {k: [] for k in ("y", "run", "onset", "cov", "twin", "ep", "inq")}
        ubm = {}
        meta = {"runs": len(runs), "sfreq": [], "dropped": 0}
        for raw0, events, ri in runs:
            fs = raw0.info["sfreq"]
            meta["sfreq"].append(fs)
            dur = raw0.n_times / fs
            raw = pick_rename(raw0, mont)
            rawk = pick_rename(raw0, kill)
            # ---------- trials and UBM windows
            if kind == "mi":
                ev = [(o, y) for o, y in events if o + 4.0 <= dur - 0.01 and o >= 0]
                meta["dropped"] += len(events) - len(ev)
                ons = np.array([o for o, _ in ev])
                ws = np.clip(ons - 2.0, 0, dur - 8.0 - 1e-3)
                j0 = np.round((ons + 0.5 - ws) / 0.5).astype(int)
                tok = np.stack([np.clip(j0 + i, 0, 15) for i in range(7)], 1)
                groups = np.arange(len(ev))
            else:
                ev = [(o, y) for o, y in events if 2.0 <= o <= dur - 6.0]
                meta["dropped"] += len(events) - len(ev)
                ons = np.array([o for o, _ in ev])
                gap = np.diff(ons, prepend=-10) > 0.45
                inq = np.cumsum(gap) - 1  # inquiry index (group of 10 stimuli)
                # one 8-s window per inquiry and shift (0, 0.25 s); each stimulus read from the shift where its
                # onset lies closest to a token boundary; tokens j, j+1 cover [onset, onset+1 s] (+-0.125 s)
                firsts = np.array([ons[inq == q].min() for q in range(inq.max() + 1)])
                cand = []
                for sh in (0.0, 0.25):
                    w = np.clip(firsts - 2.0 + sh, 0, dur - 8.0 - 1e-3)
                    cand.append(w)
                cand = np.stack(cand, 1)  # (Q, 2)
                wsel, tok = [], []
                for o, q in zip(ons, inq):
                    off = (o - cand[q]) / 0.5
                    err = np.abs(off - np.round(off))
                    s = int(np.argmin(err))
                    j = int(np.round(off[s]))
                    wsel.append(q * 2 + s)
                    tok.append([min(j, 15), min(j + 1, 15)])
                tok = np.array(tok)
                ws = cand.reshape(-1)
                groups = np.array(wsel)
                rec["inq"] += list(inq + 1000 * ri)
            y = np.array([yy for _, yy in ev])
            rec["y"] += list(y)
            rec["run"] += [ri] * len(ev)
            rec["onset"] += list(ons)
            # UBM: full montage (real+perm, small+base) and kill montage (real, small+base)
            for mname, r, chn in (("full", raw, mont), ("kill", rawk, kill)):
                xw, pos = process_windows(r, ws)
                cidx = [chn.index(c) for c in ch7 if c in chn]
                for size in ("small", "base"):
                    for wt in (("real", "perm") if mname == "full" else ("real",)):
                        d = embed_readouts(xw, pos, groups, tok, cidx, E[(size, wt)])
                        for ro, v in d.items():
                            ubm.setdefault(f"{mname}_{size}_{wt}_{ro}", []).append(v)
            # ---------- HAND
            X = raw.get_data()  # V
            if kind == "mi":
                covs = []
                for lo, hi in FB:
                    xf = bp(X, fs, lo, hi)
                    ep = np.stack([xf[:, int((o + 0.5) * fs):int((o + 0.5) * fs) + int(3.5 * fs)] for o in ons])
                    covs.append(lwf_cov(ep * 1e6))
                rec["cov"] += list(np.stack(covs, 1))  # (n, 10, C, C)
                twin = []
                if ds == "ds007221":
                    aux = raw0.copy().pick(["HEO", "VEO", "EMG"]).get_data()
                    a1 = bp(aux[:2], fs, 0.5, 10.0)
                    a2 = bp(aux[2:], fs, 20.0, 200.0)
                    a = np.concatenate([a1, a2])
                    for o in ons:
                        s0 = int((o + 0.5) * fs)
                        twin.append(np.log(a[:, s0:s0 + int(3.5 * fs)].var(-1) + 1e-20))
                else:
                    twin = [np.zeros(3)] * len(ons)
                rec["twin"] += twin
            else:
                xf = bp(X, fs, 0.5, 20.0, order=2)
                from fractions import Fraction
                fr = Fraction(100.0 / fs).limit_denominator(100)
                xf = signal.resample_poly(xf, fr.numerator, fr.denominator, axis=-1)
                rec["ep"] += [xf[:, int(round(o * 100)):int(round(o * 100)) + 80] * 1e6 for o in ons]
        out = {k: np.array(v) for k, v in rec.items() if len(v)}
        for k, v in ubm.items():
            out["ubm_" + k] = np.concatenate(v)
        out["meta"] = np.array(repr(meta))
        os.makedirs(f"{W6}/cache/{ds}", exist_ok=True)
        dst = f"{W6}/cache/{ds}/{sub}.npz"
        np.savez_compressed(dst + ".tmp.npz", **out)
        os.replace(dst + ".tmp.npz", dst)
        print("OK", ds, sub, {k: v.shape for k, v in out.items() if k in ("y", "cov", "ep")}, meta, flush=True)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    build(sys.argv[1], sys.argv[2])
