"""w3lib: shared machinery for W3 cross-lab human sleep.
Loaders for 4 labs -> harmonised night (EEG F4,C3,C4,O2 + EOG bipolar + chin EMG bipolar, AASM stages),
UBM/PERM embedding (token mean + per-channel token means), expert HAND sleep features.
Adapted from CHECK home-turf lib.py (UBM/HAND), round-1 PERM (weights permuted within each tensor, seed 7)."""
import copy
import glob
import logging
import os
import re
import warnings

import numpy as np
from scipy import signal, stats

warnings.filterwarnings("ignore")
logging.getLogger("neuralset").setLevel(logging.ERROR)
os.environ.setdefault("LOGURU_LEVEL", "ERROR")

DATA = "DATA_DIR/data"
WORK = f"{DATA}/work_w3"
S3 = "https://s3.amazonaws.com/openneuro.org"
HF_HMC = "https://huggingface.co/datasets/dronefreak/HMC-Sleep-Staging/resolve/main"
EEG = ["F4", "C3", "C4", "O2"]          # shared derivation set (all four labs have these)
STAGES = ["W", "N1", "N2", "N3", "REM"]  # AASM, coded 0..4
PERM_SEED = 7
LP_HZ = 35.0                             # common low-pass applied to every lab (primary)
HFS = 100.0                              # HAND EEG/EOG analysis rate
os.makedirs(WORK, exist_ok=True)


# ============================ loaders =====================================
class Night:
    """eeg (4,T) V, eog (T,) V, emg (T,) V at fs; epochs onset (s) and stage code 0-4 (-1 = unscored)."""
    def __init__(self, lab, unit, fs, eeg, eog, emg, onsets, stages, meta):
        self.lab, self.unit, self.fs = lab, unit, float(fs)
        self.eeg, self.eog, self.emg = eeg, eog, emg
        self.onsets, self.stages, self.meta = np.asarray(onsets, float), np.asarray(stages, int), meta


def _resample_to(x, fs, target):
    if abs(fs - target) < 1e-6:
        return x
    from fractions import Fraction
    fr = Fraction(target / fs).limit_denominator(1000)
    return signal.resample_poly(x, fr.numerator, fr.denominator, axis=-1)


def _pick(raw, names):
    low = {c.lower().replace(" ", ""): c for c in raw.ch_names}
    out = []
    for n in names:
        k = n.lower().replace(" ", "")
        if k not in low:
            raise RuntimeError(f"missing channel {n} in {raw.ch_names}")
        out.append(low[k])
    return out


# BOAS ds005555: all channels referenced to M1 (left mastoid); EOG bipolar or EOGL/EOGR; chin EMG bipolar.
BOAS_MAP = {0: 0, 1: 1, 2: 2, 3: 3, 4: 4}  # stage_hum: 0 W,1 N1,2 N2,3 N3,4 REM (decoded, see preflight); 8 = PSG disconnected


def load_boas(unit, path_dir):
    import mne, pandas as pd
    f = glob.glob(f"{path_dir}/{unit}/eeg/*acq-psg_eeg.edf")[0]
    ev = pd.read_csv(f.replace("_eeg.edf", "_events.tsv"), sep="\t")
    raw = mne.io.read_raw_edf(f, preload=False, verbose=False)
    eegn = _pick(raw, ["PSG_" + c for c in EEG])
    chs = set(raw.ch_names)
    if "PSG_EOG" in chs:
        eogn = ["PSG_EOG"]
    else:
        eogn = _pick(raw, ["PSG_EOGL", "PSG_EOGR"])
    emgn = ["PSG_EMG"]
    raw.pick(eegn + eogn + emgn).load_data(verbose=False)
    fs = raw.info["sfreq"]
    d = raw.get_data()
    eeg = d[:4]
    eog = d[4] if len(eogn) == 1 else d[4] - d[5]
    emg = d[-1]
    st = np.array([BOAS_MAP.get(int(s), -1) for s in ev.stage_hum.values])
    return Night("BOAS", unit, fs, eeg, eog, emg, ev.onset.values, st,
                 dict(eog_kind="bipolar" if len(eogn) == 1 else "EOGL-EOGR", ref="M1 (all)", sfreq=fs))


# ds007181 (China): contralateral mastoid refs, 1024 Hz, EOG E1-M2 / E2-M2, chin bipolar.
ZAN_MAP = {"W": 0, "N1": 1, "N2": 2, "N3": 3, "N4": 3, "REM": 4, "R": 4}


def load_zan(unit, path_dir):
    import mne, pandas as pd
    f = glob.glob(f"{path_dir}/{unit}/eeg/*acq-PSG_eeg.edf")[0]
    ev = pd.read_csv(f.replace("_eeg.edf", "_events.tsv"), sep="\t")
    raw = mne.io.read_raw_edf(f, preload=False, verbose=False)
    eegn = _pick(raw, ["F4-M1", "C3-M2", "C4-M1", "O2-M1"])
    eogn = _pick(raw, ["E1-M2", "E2-M2"])
    emgn = _pick(raw, ["Chin 1-Chin 2"])
    raw.pick(eegn + eogn + emgn).load_data(verbose=False)
    fs0 = raw.info["sfreq"]
    d = raw.get_data()
    d = _resample_to(d, fs0, 256.0)
    st = np.array([ZAN_MAP.get(str(s).strip(), -1) for s in ev.stage.values])
    return Night("ZAN", unit, 256.0, d[:4], d[4] - d[5], d[6], ev.onset.values, st,
                 dict(eog_kind="E1-E2", ref="contralateral M", sfreq=fs0))


# ds005207 Surrey: staging 1 W,2 REM,3 N1,4 N2,5 N3, 6 A, 7 movement, 8 artefact, 9 unscored.
SUR_MAP = {1: 0, 2: 4, 3: 1, 4: 2, 5: 3}


def load_surrey(unit, path_dir):
    import mne, pandas as pd
    f = glob.glob(f"{path_dir}/{unit}/ses-*/eeg/*acq-PSG_eeg.set")[0]
    ev = pd.read_csv(glob.glob(f"{path_dir}/{unit}/ses-*/eeg/*acq-PSGScoring_events.tsv")[0], sep="\t")
    raw = mne.io.read_raw_eeglab(f, preload=False, verbose=False)
    if "F4:A1" in raw.ch_names:
        eegn = _pick(raw, ["F4:A1", "C3:A2", "C4:A1", "O2:A1"])
        eogn = _pick(raw, ["EOG1:A2", "EOG2:A1"])
    else:  # some nights name the same mastoid derivations with M instead of A (deviation D3)
        eegn = _pick(raw, ["F4:M1", "C3:M2", "C4:M1", "O2:M1"])
        eogn = _pick(raw, ["E1:M2", "E2:M1"])
    emgn = _pick(raw, ["EMG1:EMG3"])
    raw.pick(eegn + eogn + emgn).load_data(verbose=False)
    fs = raw.info["sfreq"]
    d = raw.get_data()
    st = np.array([SUR_MAP.get(int(s), -1) if str(s).isdigit() else -1 for s in ev.staging.values])
    return Night("SURREY", unit, fs, d[:4], d[4] - d[5], d[6], ev.onset.values, st,
                 dict(eog_kind="EOG1-EOG2 (A2/A1 refs)", ref="contralateral A", sfreq=fs))


# HMC (HF mirror): one parquet row per 30-s epoch; EEG F4-M1,C4-M1,O2-M1,C3-M2, EMG chin, EOG E1-M2,E2-M2, ECG.
HMC_MAP = {"W": 0, "N1": 1, "N2": 2, "N3": 3, "R": 4}


def load_hmc(unit, shard_path):
    import pyarrow.parquet as pq
    t = pq.read_table(shard_path, filters=[("recording", "=", unit)]).to_pandas()
    t = t.sort_values("epoch")
    ch = list(t.channels.iloc[0])
    idx = {c: i for i, c in enumerate(ch)}
    lo, hi = np.array(t.dig_min.iloc[0], float)[:, None], np.array(t.dig_max.iloc[0], float)[:, None]
    pl, ph = np.array(t.phys_min.iloc[0], float)[:, None], np.array(t.phys_max.iloc[0], float)[:, None]
    units = list(t.units.iloc[0])
    sig = np.concatenate([np.stack([np.asarray(r, np.float64) for r in s]) for s in t.signal.values], axis=1)
    uv = (sig - lo) * (ph - pl) / (hi - lo) + pl
    scale = np.array([1e-6 if str(u).lower() in ("uv", "µv") else (1e-3 if str(u).lower() == "mv" else 1.0) for u in units])[:, None]
    v = uv * scale
    eeg = np.stack([v[idx[f"EEG {n}"]] for n in ("F4-M1", "C3-M2", "C4-M1", "O2-M1")])
    eog = v[idx["EOG E1-M2"]] - v[idx["EOG E2-M2"]]
    emg = v[idx["EMG chin"]]
    onsets = t.onset_s.values.astype(float)
    nsm = t.n_samples.values
    st = np.array([HMC_MAP.get(s, -1) if isinstance(s, str) else -1 for s in t.stage.values])
    st[nsm < 7680] = -1
    pf = list(t.prefilter.iloc[0])
    lp = "35" if "LP:35" in pf[idx["EEG F4-M1"]] else "128"
    return Night("HMC", unit, 256.0, eeg, eog, emg, onsets, st, dict(eog_kind="E1-E2", ref="M1/M2", sfreq=256.0,
                                                                     hmc_lp=lp, units=units, prefilter=pf))


# ============================ UBM ========================================
_PROC, _ENC = {}, {}


def processor():
    if "p" not in _PROC:
        import universal_brain as ub
        _PROC["p"] = ub.load_processor("small", device="eeg")
    return _PROC["p"]


def permuted(enc, seed=PERM_SEED):
    """PERM control (round 1): every parameter tensor's entries randomly permuted, seed 7."""
    import torch
    e = copy.deepcopy(enc)
    g = torch.Generator().manual_seed(seed)
    with torch.no_grad():
        for p in e.parameters():
            flat = p.data.view(-1)
            p.data.copy_(flat[torch.randperm(flat.numel(), generator=g)].view_as(p))
    return e


def encoder(perm=False):
    import torch
    torch.set_num_threads(int(os.environ.get("NTHREADS", "4")))
    if None not in _ENC:
        import universal_brain as ub
        _ENC[None] = ub.load_encoder("small", device="eeg", progress=False).eval()
    if perm and "perm" not in _ENC:
        _ENC["perm"] = permuted(_ENC[None]).eval()
    return _ENC["perm" if perm else None]


def make_raw(eeg, fs):
    import mne
    info = mne.create_info(EEG, fs, "eeg")
    raw = mne.io.RawArray(eeg, info, verbose=False)
    raw.set_montage("standard_1005", verbose=False)
    return raw


def ubm_inputs(eeg, fs, starts, duration=8.0, lowpass=True):
    """One whole night -> processor (resample 200 Hz, notch, 0.1 Hz HP, robust scaling over the night)."""
    x = eeg
    if lowpass:
        x = mne_lowpass(eeg, fs, LP_HZ)
    raw = make_raw(x, fs)
    out = processor()(raw, starts=[float(s) for s in starts], duration=duration)
    return out["x"].numpy().astype(np.float32), out["channel_positions"][0].numpy().astype(np.float32)


def mne_lowpass(x, fs, hz):
    import mne
    return mne.filter.filter_data(np.asarray(x, np.float64), fs, None, hz, verbose=False)


def embed(x, pos, perm=False, batch=64):
    """x (N,C,T) -> token mean (N,384) and per-channel token means (N, C*384). Tokens are channel-major (C x 16)."""
    import torch
    enc = encoder(perm)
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


# ============================ HAND =======================================
BANDS = {"so": (0.5, 1.0), "delta": (1.0, 4.0), "theta": (4.0, 8.0), "alpha": (8.0, 12.0),
         "sigma": (12.0, 16.0), "beta": (16.0, 30.0)}


def bandpass(x, fs, lo, hi, order=4):
    sos = signal.butter(order, [lo, hi], btype="band", fs=fs, output="sos")
    return signal.sosfiltfilt(sos, x, axis=-1)


def prep_hand(night, lowpass=True):
    """EEG/EOG: 0.3 Hz HP, common 35 Hz LP (primary), resampled to 100 Hz, in µV. EMG: 10-35 Hz band at native fs."""
    fs = night.fs
    eeg = night.eeg * 1e6
    eog = night.eog[None] * 1e6
    both = np.concatenate([eeg, eog])
    both = bandpass(both, fs, 0.3, LP_HZ) if lowpass else signal.sosfiltfilt(
        signal.butter(4, 0.3, btype="high", fs=fs, output="sos"), both, axis=-1)
    both = _resample_to(both, fs, HFS)
    emg = bandpass(night.emg * 1e6, fs, 10.0, 35.0)
    return both[:4], both[4], emg


def _epochs(x, fs, onsets, dur=30.0):
    n = int(round(dur * fs))
    T = x.shape[-1]
    idx = [int(round(o * fs)) for o in onsets]
    out = np.zeros(x.shape[:-1] + (len(idx), n))
    ok = np.zeros(len(idx), bool)
    for k, i in enumerate(idx):
        if i >= 0 and i + n <= T:
            out[..., k, :] = x[..., i:i + n]; ok[k] = True
    return np.moveaxis(out, -2, 0), ok


def spindle_counts(xe, thr, fs=HFS):
    """xe (N, T) sigma band (11-16 Hz) µV; count bursts with RMS envelope > thr lasting 0.5-2 s."""
    w = int(0.3 * fs)
    env = np.sqrt(signal.convolve(xe ** 2, np.ones((1, w)) / w, mode="same"))
    above = env > thr
    cnt = np.zeros(len(xe))
    for i in range(len(xe)):
        d = np.diff(np.concatenate([[0], above[i].astype(int), [0]]))
        s, e = np.where(d == 1)[0], np.where(d == -1)[0]
        L = (e - s) / fs
        cnt[i] = ((L >= 0.5) & (L <= 2.0)).sum()
    return cnt


def slow_waves(xe, fs=HFS):
    """xe (N,T) 0.3-2 Hz µV. AASM-like: negative half-wave 0.3-1.5 s, neg peak < -40 µV, p2p > 75 µV.
    Returns count and mean p2p per epoch."""
    cnt, amp = np.zeros(len(xe)), np.zeros(len(xe))
    for i, x in enumerate(xe):
        zc = np.where(np.diff(np.sign(x)) != 0)[0]
        p2ps = []
        for a, b, c in zip(zc[:-2], zc[1:-1], zc[2:]):
            seg = x[a:b + 1]
            if seg.mean() < 0 and 0.3 <= (b - a) / fs <= 1.5:
                neg = seg.min(); pos = x[b:c + 1].max()
                if neg < -40 and pos - neg > 75:
                    p2ps.append(pos - neg)
        cnt[i] = len(p2ps); amp[i] = np.mean(p2ps) if p2ps else 0.0
    return cnt, amp


def spectral_block(xe, fs=HFS):
    """xe (N,T) -> dict of per-epoch spectral features."""
    f, p = signal.welch(xe, fs=fs, nperseg=int(4 * fs), axis=-1)
    df = f[1] - f[0]
    tm = (f >= 0.5) & (f <= 30)
    tot = p[:, tm].sum(-1) * df + 1e-12
    out = {}
    bp = {}
    for b, (lo, hi) in BANDS.items():
        m = (f >= lo) & (f < hi)
        bp[b] = p[:, m].sum(-1) * df + 1e-12
        out[f"logpow_{b}"] = np.log(bp[b])
        out[f"rel_{b}"] = np.log(bp[b] / tot)
    out["logpow_total"] = np.log(tot)
    out["r_delta_theta"] = np.log(bp["delta"] / bp["theta"])
    out["r_theta_alpha"] = np.log(bp["theta"] / bp["alpha"])
    out["r_delta_sigma"] = np.log(bp["delta"] / bp["sigma"])
    out["r_slow_fast"] = np.log((bp["delta"] + bp["theta"]) / (bp["alpha"] + bp["beta"]))
    out["r_alpha_theta_sigma"] = np.log(bp["alpha"] / (bp["theta"] + bp["sigma"]))
    pn = p[:, tm] / (p[:, tm].sum(-1, keepdims=True) + 1e-20)
    cum = np.cumsum(pn, -1)
    ft = f[tm]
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


def hand_features(night, lowpass=True):
    """Expert HAND per 30-s epoch for ALL epochs of the night (needed for context).
    Returns X_base (E, F), names, ok mask. Context and night-normalisation added by hand_full()."""
    eeg, eog, emg = prep_hand(night, lowpass)
    E_eeg, ok = _epochs(eeg, HFS, night.onsets)             # (E, 4, T)
    E_eog, _ = _epochs(eog, HFS, night.onsets)               # (E, T)
    E_emg, _ = _epochs(emg, night.fs, night.onsets)          # (E, T)
    feats, names = [], []
    sig_all = bandpass(eeg, HFS, 11.0, 16.0)
    swa_all = bandpass(eeg, HFS, 0.3, 2.0, order=2)
    S_sig, _ = _epochs(sig_all, HFS, night.onsets)
    S_swa, _ = _epochs(swa_all, HFS, night.onsets)
    for c, ch in enumerate(EEG):
        xe = E_eeg[:, c]
        blk = spectral_block(xe); blk.update(hjorth(xe))
        # spindles: threshold = 2.5 x night median of sigma RMS (no labels used)
        w = int(0.3 * HFS)
        env_all = np.sqrt(signal.convolve(sig_all[c] ** 2, np.ones(w) / w, mode="same"))
        thr = 2.5 * np.median(env_all)
        blk["spindle_n"] = spindle_counts(S_sig[:, c], thr)
        blk["sw_n"], blk["sw_p2p"] = slow_waves(S_swa[:, c])
        for k, v in blk.items():
            feats.append(v); names.append(f"{ch}_{k}")
    # EOG
    f, p = signal.welch(E_eog, fs=HFS, nperseg=int(4 * HFS), axis=-1)
    df = f[1] - f[0]
    for lo, hi, nm in ((0.3, 2.0, "slow"), (2.0, 5.0, "rem"), (0.3, 30.0, "total")):
        m = (f >= lo) & (f < hi)
        feats.append(np.log(p[:, m].sum(-1) * df + 1e-12)); names.append(f"EOG_logpow_{nm}")
    eog_bp = bandpass(eog, HFS, 0.5, 5.0)
    sl = np.abs(np.diff(eog_bp)) * HFS
    thr = np.percentile(sl, 95)
    S_sl, _ = _epochs(sl, HFS, night.onsets)
    feats.append((S_sl > thr).mean(-1)); names.append("EOG_steep_frac")
    lf_eog = bandpass(eog, HFS, 0.3, 2.0, order=2)
    L_eog, _ = _epochs(lf_eog, HFS, night.onsets)
    a = S_swa[:, 0]
    r = np.array([np.corrcoef(a[i], L_eog[i])[0, 1] if L_eog[i].std() > 0 and a[i].std() > 0 else 0 for i in range(len(a))])
    feats.append(np.nan_to_num(r)); names.append("EOG_F4_lowcorr")
    # EMG 10-35 Hz (identical band in every lab)
    feats.append(np.log(E_emg.var(-1) + 1e-12)); names.append("EMG_logpow_10_35")
    X = np.nan_to_num(np.stack(feats, 1)).astype(np.float32)
    return X, names, ok


def night_context(X, scored, width=2):
    """Night-robust-z (median/IQR over scored epochs) and centred rolling mean (+-width epochs) of the z features."""
    ref = X[scored] if scored.sum() > 10 else X
    med = np.median(ref, 0); iqr = np.subtract(*np.percentile(ref, [75, 25], 0)) + 1e-6
    Z = (X - med) / iqr
    k = 2 * width + 1
    pad = np.pad(Z, ((width, width), (0, 0)), mode="edge")
    cs = np.cumsum(np.vstack([np.zeros((1, Z.shape[1])), pad]), 0)
    R = (cs[k:] - cs[:-k]) / k
    return Z.astype(np.float32), R.astype(np.float32)


def hand_full(X, names, scored):
    Z, R = night_context(X, scored)
    return np.concatenate([X, Z, R], 1), names + [f"z_{n}" for n in names] + [f"zroll5_{n}" for n in names]


def atomic_savez(path, **kw):
    tmp = path + ".tmp.npz"
    np.savez_compressed(tmp, **kw)
    os.replace(tmp, path)
