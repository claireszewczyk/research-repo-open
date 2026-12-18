"""s4lib: shared machinery for S4 cross-lab auto-labelling of sleep.

Copied from S2 s2lib.py (itself W6 w6lib.py) with definitions UNCHANGED (frozen choices): sleep HAND (EEG only),
AMP twin, ART twin, EMG feats, UBM processor/encoder/embedding (token-mean + per-channel pool), PERM recipe (permute
every tensor, torch generator seed 7), unit_z, global_std, l2n.
New here: loaders for ZAN ds007181 and HMC (HF mirror dronefreak/HMC-Sleep-Staging); ART harmonised to ONE EOG channel
(the left/E1 EOG) in every lab so that the artifact block has the same columns across labs.
"""
import copy, logging, os, re, subprocess, warnings, datetime as dt
import numpy as np
from scipy import signal, stats

warnings.filterwarnings("ignore")
logging.getLogger("neuralset").setLevel(logging.ERROR)
os.environ.setdefault("LOGURU_LEVEL", "ERROR")

DATA = "DATA_DIR/data"
WORK = f"{DATA}/work_s4"
DL = f"{DATA}/dl_s4"
S3 = "https://s3.amazonaws.com/openneuro.org"
HF = "https://huggingface.co/datasets/dronefreak/HMC-Sleep-Staging/resolve/main"
PERM_SEED = 7
os.makedirs(WORK, exist_ok=True); os.makedirs(DL, exist_ok=True)

SLEEP_EEG = ["F4", "C3", "C4", "O2"]
STAGE_MAP = {"W": 0, "WAKE": 0, "N1": 1, "N2": 2, "N3": 3, "N4": 3, "R": 4, "REM": 4}


def atomic_savez(path, **kw):
    tmp = path + ".tmp.npz"
    np.savez(tmp, **kw)
    os.replace(tmp, path)


def fetch(url_or_key, dest):
    url = url_or_key if url_or_key.startswith("http") else f"{S3}/{url_or_key.replace(' ', '%20')}"
    if not os.path.exists(dest):
        subprocess.run(["curl", "-sfSL", "--retry", "4", "-o", dest + ".part", url], check=True)
        os.replace(dest + ".part", dest)
    return dest


def s3_list(prefix):
    import urllib.parse
    out, tok = [], None
    while True:
        url = f"{S3}?list-type=2&prefix={urllib.parse.quote(prefix)}"
        if tok:
            url += f"&continuation-token={urllib.parse.quote(tok)}"
        x = subprocess.run(["curl", "-sfS", "--retry", "4", url], capture_output=True, text=True, check=True).stdout
        out += re.findall(r"<Key>([^<]*)</Key>", x)
        m = re.search(r"<NextContinuationToken>([^<]*)</NextContinuationToken>", x)
        if not m:
            return out
        tok = m.group(1)


def resample_to(x, fs, target):
    if abs(fs - target) < 1e-6:
        return x
    from fractions import Fraction
    fr = Fraction(target / fs).limit_denominator(1000)
    return signal.resample_poly(x, fr.numerator, fr.denominator, axis=-1)


def bandpass(x, fs, lo, hi, order=4):
    sos = signal.butter(order, [lo, hi], btype="band", fs=fs, output="sos")
    return signal.sosfiltfilt(sos, x, axis=-1)


# ============================ loaders: all return eeg (4,T) in V [F4,C3,C4,O2], exg dict, fs, onsets, stages
SURREY_MAP = {"Wake": 0, "N1": 1, "N2": 2, "N3": 3, "N4": 3, "REM": 4}


def load_boas(unit, d):
    import mne, pandas as pd
    stem = f"ds005555/{unit}/eeg/{unit}_task-Sleep_acq-psg"
    raw = mne.io.read_raw_edf(fetch(stem + "_eeg.edf", f"{d}/psg.edf"), preload=False, verbose=False)
    ev = pd.read_csv(fetch(stem + "_events.tsv", f"{d}/ev.tsv"), sep="\t")
    eog = "PSG_EOG" if "PSG_EOG" in raw.ch_names else "PSG_EOGL"
    names = ["PSG_" + c for c in SLEEP_EEG]
    raw.pick(names + [eog, "PSG_EMG"]).load_data(verbose=False)
    fs = raw.info["sfreq"]; x = raw.get_data()
    st = ev.stage_hum.map({0: 0, 1: 1, 2: 2, 3: 3, 4: 4}).fillna(-1).astype(int).values
    return x[:4], {"EOG1": x[4], "EMG": x[5]}, fs, ev.onset.values.astype(float), st


def load_surrey(unit, d, keys):
    import mne
    ke = [k for k in keys if re.search(rf"sourcedata/{unit}/ses-001/VAL\d+_psg\.edf$", k)][0]
    kp = [k for k in keys if k.startswith(f"ds005207/sourcedata/{unit}/") and k.endswith("_Sleep profile_psg.txt")][0]
    edf = fetch(ke, f"{d}/psg.edf"); prof = open(fetch(kp, f"{d}/profile.txt"), errors="replace").read().splitlines()
    eeg_names = ["F4:A1", "C3:A2", "C4:A1", "O2:A1"]
    exg_names = {"EOG1:A2": "EOG1", "EMG1:EMG3": "EMG"}  # S4: left EOG only (harmonised ART)
    hdr = mne.io.read_raw_edf(edf, preload=False, verbose=False).ch_names
    if "F4:A1" not in hdr and "F4:M1" in hdr:  # W5/W4 fix: some nights use M1/M2 names
        ren = {a.replace("A1", "M1").replace("A2", "M2"): a for a in eeg_names}
        ren.update({"E1:M2": "EOG1:A2"})
        raw = mne.io.read_raw_edf(edf, include=list(ren) + ["EMG1:EMG3"], preload=True, verbose=False)
        raw.rename_channels(ren)
    else:
        raw = mne.io.read_raw_edf(edf, include=eeg_names + list(exg_names), preload=True, verbose=False)
    fs = raw.info["sfreq"]
    if fs > 256.0:
        raw.resample(256.0, verbose=False); fs = 256.0
    x = raw.get_data(picks=eeg_names)
    exg = {v: raw.get_data(picks=[k])[0] for k, v in exg_names.items() if k in raw.ch_names}
    t0 = raw.info["meas_date"].replace(tzinfo=None)
    d0 = dt.datetime.strptime([l for l in prof if l.startswith("Start Time:")][0].split(": ", 1)[1].strip(),
                              "%d/%m/%Y %H:%M:%S")
    on, st, prev = [], [], None
    for line in prof:
        m = re.match(r"(\d\d\.\d\d\.\d{4} \d\d:\d\d:\d\d),000; ?(.+)$", line.strip())
        m2 = re.match(r"(\d\d:\d\d:\d\d),000; ?(.+)$", line.strip())
        if m or m2:
            if m:
                t = dt.datetime.strptime(m.group(1), "%d.%m.%Y %H:%M:%S")
            else:
                m = m2; t = dt.datetime.combine(d0.date(), dt.datetime.strptime(m.group(1), "%H:%M:%S").time())
            while prev is not None and t < prev:
                t += dt.timedelta(days=1)
            prev = t
            on.append((t - t0).total_seconds()); st.append(SURREY_MAP.get(m.group(2).strip(), -1))
    return x, exg, fs, np.array(on, float), np.array(st, int)


def load_zan(unit, d):
    """ds007181 (CC0): 19-ch mastoid-referenced PSG; stages = 3-scorer majority (events.tsv 'stage')."""
    import mne, pandas as pd
    stem = f"ds007181/{unit}/eeg/{unit}_task-sleep_acq-PSG"
    names = ["F4-M1", "C3-M2", "C4-M1", "O2-M1"]
    raw = mne.io.read_raw_edf(fetch(stem + "_eeg.edf", f"{d}/psg.edf"), include=names + ["E1-M2", "Chin 1-Chin 2"],
                              preload=True, verbose=False)
    ev = pd.read_csv(fetch(stem + "_events.tsv", f"{d}/ev.tsv"), sep="\t")
    fs = raw.info["sfreq"]
    x = raw.get_data(picks=names)
    exg = {"EOG1": raw.get_data(picks=["E1-M2"])[0], "EMG": raw.get_data(picks=["Chin 1-Chin 2"])[0]}
    st = ev.stage.astype(str).str.strip().str.upper().map(STAGE_MAP).fillna(-1).astype(int).values
    return x, exg, fs, ev.onset.values.astype(float), st


def load_hmc(unit, shard_path):
    """HMC via HF parquet mirror (CC BY 4.0): one row per 30-s epoch, int16 + phys/dig scaling, 256 Hz.
    Epochs are contiguous from onset 0; the continuous signal is their concatenation (short tail epoch dropped)."""
    import pyarrow.parquet as pq, pyarrow.compute as pc
    t = pq.read_table(shard_path, filters=[("recording", "=", unit)]).to_pandas().sort_values("epoch")
    t = t[t.n_samples == 7680]
    on = t.onset_s.values.astype(float)
    assert np.all(np.diff(on) == 30), (unit, "non-contiguous epochs")
    ch = [c.replace("EEG ", "").replace("EOG ", "").replace("EMG ", "") for c in t.channels.iloc[0]]
    pmin, pmax = np.asarray(t.phys_min.iloc[0]), np.asarray(t.phys_max.iloc[0])
    dmin, dmax = np.asarray(t.dig_min.iloc[0]), np.asarray(t.dig_max.iloc[0])
    sig = np.concatenate([np.stack(list(s)).astype(np.float64) for s in t.signal.values], axis=1)  # (C, T)
    sig = ((sig - dmin[:, None]) * ((pmax - pmin) / (dmax - dmin))[:, None] + pmin[:, None]) * 1e-6  # uV -> V
    idx = {c: i for i, c in enumerate(ch)}
    x = sig[[idx["F4-M1"], idx["C3-M2"], idx["C4-M1"], idx["O2-M1"]]]
    exg = {"EOG1": sig[idx["E1-M2"]], "EMG": sig[idx["chin"]]}
    st = t.stage.astype(str).str.strip().str.upper().map(STAGE_MAP).fillna(-1).astype(int).values
    return x, exg, 256.0, on - on[0], st


# ============================ UBM (w6lib, unchanged)
_PROC, _ENC = {}, {}


def processor(size):
    if size not in _PROC:
        import universal_brain as ub
        _PROC[size] = ub.load_processor(size, device="eeg")
    return _PROC[size]


def encoder(size, perm=False):
    import torch, universal_brain as ub
    torch.set_num_threads(int(os.environ.get("NTHREADS", "4")))
    if (size, False) not in _ENC:
        _ENC[(size, False)] = ub.load_encoder(size, device="eeg", progress=False).eval()
    if perm and (size, True) not in _ENC:
        e = copy.deepcopy(_ENC[(size, False)]); g = torch.Generator().manual_seed(PERM_SEED)
        with torch.no_grad():
            for p in e.parameters():
                flat = p.data.view(-1); p.data.copy_(flat[torch.randperm(flat.numel(), generator=g)].view_as(p))
        _ENC[(size, True)] = e.eval()
    return _ENC[(size, perm)]


def make_raw(x, fs, ch):
    import mne
    raw = mne.io.RawArray(np.asarray(x, np.float64), mne.create_info(list(ch), fs, "eeg"), verbose=False)
    raw.set_montage("standard_1005", verbose=False)
    return raw


def ubm_inputs(raw, starts, size, duration=8.0):
    out = processor(size)(raw, starts=[float(s) for s in starts], duration=duration)
    return out["x"].numpy().astype(np.float32), out["channel_positions"][0].numpy().astype(np.float32)


def embed(x, pos, size, perm=False, batch=32):
    import torch
    enc = encoder(size, perm)
    tm, pc = [], []
    C = x.shape[1]
    with torch.no_grad():
        for i in range(0, len(x), batch):
            xb = torch.tensor(np.asarray(x[i:i + batch], np.float32))
            pb = torch.tensor(np.broadcast_to(pos, (len(xb),) + pos.shape).copy())
            y = enc(x=xb, channel_positions=pb).float()
            tm.append(y.mean(1).numpy())
            pc.append(y.reshape(len(xb), C, -1, y.shape[-1]).mean(2).reshape(len(xb), -1).numpy())
    return np.concatenate(tm), np.concatenate(pc)


# ============================ HAND: sleep (w6lib, unchanged)
SBANDS = {"so": (0.5, 1.0), "delta": (1.0, 4.0), "theta": (4.0, 8.0), "alpha": (8.0, 12.0),
          "sigma": (12.0, 16.0), "beta": (16.0, 30.0)}
HFS = 100.0


def _epochs(x, fs, onsets, dur=30.0):
    n = int(round(dur * fs)); T = x.shape[-1]
    idx = [int(round(o * fs)) for o in onsets]
    out = np.zeros(x.shape[:-1] + (len(idx), n)); ok = np.zeros(len(idx), bool)
    for k, i in enumerate(idx):
        if i >= 0 and i + n <= T:
            out[..., k, :] = x[..., i:i + n]; ok[k] = True
    return np.moveaxis(out, -2, 0), ok


def spindle_counts(xe, thr, fs=HFS):
    w = int(0.3 * fs)
    env = np.sqrt(signal.convolve(xe ** 2, np.ones((1, w)) / w, mode="same"))
    above = env > thr; cnt = np.zeros(len(xe))
    for i in range(len(xe)):
        d = np.diff(np.concatenate([[0], above[i].astype(int), [0]]))
        s, e = np.where(d == 1)[0], np.where(d == -1)[0]
        L = (e - s) / fs; cnt[i] = ((L >= 0.5) & (L <= 2.0)).sum()
    return cnt


def slow_waves(xe, fs=HFS):
    cnt, amp = np.zeros(len(xe)), np.zeros(len(xe))
    for i, x in enumerate(xe):
        zc = np.where(np.diff(np.sign(x)) != 0)[0]; p2ps = []
        for a, b, c in zip(zc[:-2], zc[1:-1], zc[2:]):
            seg = x[a:b + 1]
            if seg.mean() < 0 and 0.3 <= (b - a) / fs <= 1.5:
                neg = seg.min(); pos = x[b:c + 1].max()
                if neg < -40 and pos - neg > 75:
                    p2ps.append(pos - neg)
        cnt[i] = len(p2ps); amp[i] = np.mean(p2ps) if p2ps else 0.0
    return cnt, amp


def spectral_block(xe, fs=HFS):
    f, p = signal.welch(xe, fs=fs, nperseg=int(4 * fs), axis=-1)
    df = f[1] - f[0]; tm = (f >= 0.5) & (f <= 30)
    tot = p[:, tm].sum(-1) * df + 1e-12
    out, bp = {}, {}
    for b, (lo, hi) in SBANDS.items():
        m = (f >= lo) & (f < hi)
        bp[b] = p[:, m].sum(-1) * df + 1e-12
        out[f"logpow_{b}"] = np.log(bp[b]); out[f"rel_{b}"] = np.log(bp[b] / tot)
    out["logpow_total"] = np.log(tot)
    out["r_delta_theta"] = np.log(bp["delta"] / bp["theta"])
    out["r_theta_alpha"] = np.log(bp["theta"] / bp["alpha"])
    out["r_delta_sigma"] = np.log(bp["delta"] / bp["sigma"])
    out["r_slow_fast"] = np.log((bp["delta"] + bp["theta"]) / (bp["alpha"] + bp["beta"]))
    out["r_alpha_theta_sigma"] = np.log(bp["alpha"] / (bp["theta"] + bp["sigma"]))
    pn = p[:, tm] / (p[:, tm].sum(-1, keepdims=True) + 1e-20); cum = np.cumsum(pn, -1); ft = f[tm]
    for q in (50, 90, 95):
        out[f"sef{q}"] = ft[np.minimum((cum < q / 100).sum(-1), len(ft) - 1)]
    out["spec_ent"] = -(pn * np.log(pn + 1e-20)).sum(-1) / np.log(pn.shape[-1])
    return out


def hjorth(xe):
    d1, d2 = np.diff(xe, axis=-1), np.diff(xe, n=2, axis=-1)
    v0, v1, v2 = xe.var(-1) + 1e-12, d1.var(-1) + 1e-12, d2.var(-1) + 1e-12
    mob = np.sqrt(v1 / v0)
    return {"hj_act": np.log(v0), "hj_mob": mob, "hj_comp": np.sqrt(v2 / v1) / mob,
            "log_linelen": np.log(np.abs(d1).mean(-1) + 1e-12), "skew": stats.skew(xe, axis=-1),
            "kurt": stats.kurtosis(xe, axis=-1)}


def hand_sleep(eeg_v, fs, onsets, chans=SLEEP_EEG):
    eeg = bandpass(eeg_v * 1e6, fs, 0.3, 35.0)
    eeg = resample_to(eeg, fs, HFS)
    E, ok = _epochs(eeg, HFS, onsets)
    sig_all = bandpass(eeg, HFS, 11.0, 16.0); swa_all = bandpass(eeg, HFS, 0.3, 2.0, order=2)
    S_sig, _ = _epochs(sig_all, HFS, onsets); S_swa, _ = _epochs(swa_all, HFS, onsets)
    feats, names = [], []
    w = int(0.3 * HFS)
    for c, ch in enumerate(chans):
        xe = E[:, c]
        blk = spectral_block(xe); blk.update(hjorth(xe))
        env_all = np.sqrt(signal.convolve(sig_all[c] ** 2, np.ones(w) / w, mode="same"))
        blk["spindle_n"] = spindle_counts(S_sig[:, c], 2.5 * np.median(env_all))
        blk["sw_n"], blk["sw_p2p"] = slow_waves(S_swa[:, c])
        for k, v in blk.items():
            feats.append(v); names.append(f"{ch}_{k}")
    return np.nan_to_num(np.stack(feats, 1)).astype(np.float32), names, ok


# ============================ AMP twin (w6lib, unchanged)
def amp_twin(x_uv, fs):
    x = np.asarray(x_uv, np.float64)
    rms = np.log(np.sqrt((x ** 2).mean(-1)) + 1e-6)
    if fs > 125:
        f, p = signal.welch(x, fs=fs, nperseg=min(int(2 * fs), x.shape[-1]), axis=-1)
        line = p[..., ((f >= 49) & (f <= 51)) | ((f >= 59) & (f <= 61))].sum(-1)
        base = p[..., (f >= 1) & (f <= 45)].sum(-1) + 1e-20
        ln = np.log(line / base + 1e-12)
    else:
        ln = np.zeros_like(rms)
    return np.concatenate([rms, ln], 1).astype(np.float32)


# ============================ ART twin (S2, unchanged definition)
def _logband(f, p, lo, hi):
    m = (f >= lo) & (f < hi)
    return np.log(p[..., m].sum(-1) * (f[1] - f[0]) + 1e-20)


def art_twin(eeg_uv, fs, frontal_idx, exg_uv=None):
    x = np.asarray(eeg_uv, np.float64)
    nper = min(int(4 * fs), x.shape[-1])
    f, p = signal.welch(x, fs=fs, nperseg=nper, axis=-1)
    hi_top = min(45.0, fs / 2 - 1)
    feats = [_logband(f, p, 30.0, hi_top), _logband(f, p, 20.0, 30.0), stats.kurtosis(x, axis=-1),
             np.log(np.abs(np.diff(x, axis=-1)).max(-1) + 1e-6)]
    fr = p[:, frontal_idx]
    lf = _logband(f, fr, 0.3, 2.0); tot = _logband(f, fr, 0.3, 30.0)
    feats_f = [lf, lf - tot]
    out = [np.stack(feats, -1).reshape(len(x), -1), np.stack(feats_f, -1).reshape(len(x), -1)]
    names = [f"eeg{c}_{k}" for c in range(x.shape[1]) for k in ("hf30_45", "b20_30", "kurt", "maxdiff")]
    names += [f"front{c}_{k}" for c in frontal_idx for k in ("lf0.3_2", "lfrel")]
    for nm, e in (exg_uv or {}).items():
        if not nm.upper().startswith(("EOG", "HEOG", "VEOG")):
            continue
        e = np.asarray(e, np.float64)
        fe, pe = signal.welch(e, fs=fs, nperseg=min(int(4 * fs), e.shape[-1]), axis=-1)
        out.append(np.stack([_logband(fe, pe, 0.3, 2.0), _logband(fe, pe, 2.0, 8.0),
                             np.log(np.sqrt((e ** 2).mean(-1)) + 1e-6), stats.kurtosis(e, axis=-1)], -1))
        names += [f"{nm}_{k}" for k in ("lf0.3_2", "b2_8", "logrms", "kurt")]
    return np.nan_to_num(np.concatenate(out, 1)).astype(np.float32), names


def emg_feats(emg_uv, fs):
    e = np.asarray(emg_uv, np.float64)
    fe, pe = signal.welch(e, fs=fs, nperseg=min(int(4 * fs), e.shape[-1]), axis=-1)
    return np.stack([_logband(fe, pe, 10.0, min(45.0, fs / 2 - 1)), np.log(np.sqrt((e ** 2).mean(-1)) + 1e-6)],
                    -1).astype(np.float32)


# ============================ normalisation (w6lib, unchanged)
def unit_z(X, units):
    Z = np.empty_like(X, dtype=np.float64)
    for u in np.unique(units):
        m = units == u
        mu = X[m].mean(0); sd = X[m].std(0) + 1e-6
        Z[m] = (X[m] - mu) / sd
    return Z


def l2n(X):
    return X / (np.linalg.norm(X, axis=1, keepdims=True) + 1e-12)
