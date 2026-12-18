"""s3lib: shared machinery for S3 retrieval vs the hardest handcrafted baseline.

Copied from S2 s2lib.py (itself W6 w6lib.py) with definitions UNCHANGED (frozen choices): sleep HAND (EEG only),
general HAND (per-channel spectral/Hjorth + coherence), AMP twin, ART twin, EMG, UBM processor/encoder/embedding
(token-mean + per-channel pool), PERM recipe (permute every tensor, torch generator seed 7), unit_z, global_std,
pca_whiten, cosine other-subject kNN, average precision, macro, CSLS, hubness. HMC and ds007181 loaders from W6
w6lib.py (EOG/EMG channels now also returned, for the ART twin only).
New here: loaders for EESM19 ds005185 (scalp PSG part), FRANCE ds005305 and CUBA ds007823 rest files.
"""
import copy, glob, logging, os, re, subprocess, warnings
import numpy as np
from scipy import signal, stats

warnings.filterwarnings("ignore")
logging.getLogger("neuralset").setLevel(logging.ERROR)
os.environ.setdefault("LOGURU_LEVEL", "ERROR")

DATA = "DATA_DIR/data"
WORK = os.environ.get("S3_WORK", f"{DATA}/work_s3")
DL = f"{DATA}/dl_s3"
HMC_DIR = f"{DATA}/hmc_s3"
S3 = "https://s3.amazonaws.com/openneuro.org"
HF_HMC = "https://huggingface.co/datasets/dronefreak/HMC-Sleep-Staging/resolve/main/data"
PERM_SEED = 7
os.makedirs(WORK, exist_ok=True); os.makedirs(DL, exist_ok=True)

SLEEP_EEG = ["F4", "C3", "C4", "O2"]
TEN20 = ["Fp1", "Fp2", "F7", "F3", "Fz", "F4", "F8", "T7", "C3", "Cz", "C4", "T8",
         "P7", "P3", "Pz", "P4", "P8", "O1", "O2"]
EYES_FRONTAL = ["Fp1", "Fp2", "F7", "F8"]
# BioSemi 64 (ABC) -> 10-20 labels for the 19 TEN20 channels (checked against ds005305 electrodes.tsv at pre-flight)
BIOSEMI = {"A1": "Fp1", "B2": "Fp2", "A7": "F7", "A5": "F3", "B6": "Fz", "B8": "F4", "B10": "F8", "A15": "T7",
           "A13": "C3", "B16": "Cz", "B18": "C4", "B20": "T8", "A23": "P7", "A21": "P3", "A31": "Pz", "B26": "P4",
           "B28": "P8", "A27": "O1", "B32": "O2"}
CUBA_REN = {"T3": "T7", "T4": "T8", "T5": "P7", "T6": "P8", "CZ": "Cz", "FZ": "Fz", "PZ": "Pz"}


def atomic_savez(path, **kw):
    tmp = path + ".tmp.npz"
    np.savez(tmp, **kw)
    os.replace(tmp, path)


def fetch(key, dest):
    if not os.path.exists(dest):
        subprocess.run(["curl", "-sfS", "--retry", "4", "-o", dest + ".part", f"{S3}/{key.replace(' ', '%20')}"],
                       check=True)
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


# ============================ sleep loaders ============================
HMC_MAP = {"W": 0, "N1": 1, "N2": 2, "N3": 3, "R": 4}
ZAN_MAP = {"W": 0, "N1": 1, "N2": 2, "N3": 3, "N4": 3, "REM": 4, "R": 4}
# EESM19 Scoring1 codes (task-sleep_events.json): 1 Wake, 2 REM, 3 N1, 4 N2, 5 N3, 6 A, 7 Artefact, 8 Unscored
EESM_MAP = {1: 0, 3: 1, 4: 2, 5: 3, 2: 4}


def hmc_shard(unit):
    import pyarrow.parquet as pq
    for p in sorted(glob.glob(f"{HMC_DIR}/train-*.parquet")):
        if unit in set(pq.read_table(p, columns=["recording"]).column(0).to_pylist()):
            return p
    raise FileNotFoundError(unit)


def load_hmc(unit, shard_path):
    """W6 loader. -> eeg (4,T) V at 256 Hz, exg {EOG1, EOG2, EMG} V, fs, onsets (s), stages 0-4 (-1 unscored/short)."""
    import pyarrow.parquet as pq
    t = pq.read_table(shard_path, filters=[("recording", "=", unit)]).to_pandas().sort_values("epoch")
    ch = list(t.channels.iloc[0]); idx = {c: i for i, c in enumerate(ch)}
    lo, hi = np.array(t.dig_min.iloc[0], float)[:, None], np.array(t.dig_max.iloc[0], float)[:, None]
    pl, ph = np.array(t.phys_min.iloc[0], float)[:, None], np.array(t.phys_max.iloc[0], float)[:, None]
    units = list(t.units.iloc[0])
    sig = np.concatenate([np.stack([np.asarray(r, np.float64) for r in s]) for s in t.signal.values], axis=1)
    uv = (sig - lo) * (ph - pl) / (hi - lo) + pl
    scale = np.array([1e-6 if str(u).lower() in ("uv", "µv") else (1e-3 if str(u).lower() == "mv" else 1.0)
                      for u in units])[:, None]
    v = uv * scale
    eeg = np.stack([v[idx[f"EEG {n}"]] for n in ("F4-M1", "C3-M2", "C4-M1", "O2-M1")])
    exg = {}
    for k, n in (("EOG1", "EOG E1-M2"), ("EOG2", "EOG E2-M2"), ("EMG", "EMG chin")):
        if n in idx:
            exg[k] = v[idx[n]]
    onsets = t.onset_s.values.astype(float)
    st = np.array([HMC_MAP.get(s, -1) if isinstance(s, str) else -1 for s in t.stage.values])
    st[t.n_samples.values < 7680] = -1
    return eeg, exg, 256.0, onsets, st


def load_zan(unit, d):
    """W6 loader (ds007181), plus E1/E2 EOG and chin EMG for the ART twin. -> 256 Hz."""
    import mne, pandas as pd
    stem = f"ds007181/{unit}/eeg/{unit}_task-sleep_acq-PSG"
    f = fetch(stem + "_eeg.edf", f"{d}/psg.edf")
    ev = pd.read_csv(fetch(stem + "_events.tsv", f"{d}/ev.tsv"), sep="\t")
    raw = mne.io.read_raw_edf(f, preload=False, verbose=False)
    low = {c.lower().replace(" ", ""): c for c in raw.ch_names}
    names = [low[n.lower()] for n in ["F4-M1", "C3-M2", "C4-M1", "O2-M1"]]
    xn = {k: low[n] for k, n in (("EOG1", "e1-m2"), ("EOG2", "e2-m2"), ("EMG", "chin1-chin2")) if n in low}
    raw.pick(names + list(xn.values())).load_data(verbose=False)
    fs0 = raw.info["sfreq"]
    d_all = resample_to(raw.get_data(picks=names + list(xn.values())), fs0, 256.0)
    st = np.array([ZAN_MAP.get(str(s).strip(), -1) for s in ev.stage.values])
    exg = {k: d_all[4 + i] for i, k in enumerate(xn)}
    return d_all[:4], exg, 256.0, ev.onset.values.astype(float), st


def load_eesm(unit, d):
    """EESM19 ds005185, first PSG night (ses-001). Scalp channels are average-referenced in the .set; re-referenced to
    the contralateral mastoid as in the other labs: F4-M1, C3-M2, C4-M1, O2-M1. EOG (EOGr, EOGl) and chin EMG (EMGc)
    for the ART twin only. Labels = Scoring1 (scorer 1)."""
    import mne, pandas as pd
    stem = f"ds005185/{unit}/ses-001/eeg/{unit}_ses-001_task-sleep_acq-PSG"
    fetch(stem + "_eeg.fdt", f"{d}/psg.fdt")
    raw = mne.io.read_raw_eeglab(fetch(stem + "_eeg.set", f"{d}/psg.set"), preload=False, verbose=False)
    ev = pd.read_csv(fetch(stem.replace("acq-PSG", "acq-scoring1") + "_events.tsv", f"{d}/sc1.tsv"), sep="\t")
    need = ["F4", "C3", "C4", "O2", "M1", "M2", "EOGr", "EOGl", "EMGc"]
    have = [c for c in need if c in raw.ch_names]
    raw.pick(have).load_data(verbose=False)
    x = raw.get_data(picks=have); g = dict(zip(have, x))
    eeg = np.stack([g["F4"] - g["M1"], g["C3"] - g["M2"], g["C4"] - g["M1"], g["O2"] - g["M1"]])
    exg = {}
    if "EOGr" in g:
        exg["EOG1"] = g["EOGr"] - g["M1"]
    if "EOGl" in g:
        exg["EOG2"] = g["EOGl"] - g["M2"]
    if "EMGc" in g:
        exg["EMG"] = g["EMGc"]
    fs = raw.info["sfreq"]
    col = [c for c in ev.columns if c.lower().startswith("scoring")][0]
    st = np.array([EESM_MAP.get(int(s), -1) if str(s).strip().lstrip("-").isdigit() else -1 for s in ev[col].values])
    eeg = np.nan_to_num(eeg); exg = {k: np.nan_to_num(v) for k, v in exg.items()}
    if abs(fs - 256.0) > 1e-6:
        eeg = resample_to(eeg, fs, 256.0); exg = {k: resample_to(v, fs, 256.0) for k, v in exg.items()}; fs = 256.0
    return eeg, exg, fs, ev.onset.values.astype(float), st


# ============================ rest loaders (within-file eye states) ============================
def _blocks_from_markers(ons, labs, dur, cap, first_label_idx=0):
    """Block k runs from marker k to min(next marker, marker + cap, end of file); blocks before first_label_idx are
    not labelled (still in z)."""
    out = []
    for k in range(first_label_idx, len(ons)):
        end = min(ons[k + 1] if k + 1 < len(ons) else dur, ons[k] + cap, dur)
        out.append((ons[k], end, labs[k]))
    return out


def load_france(unit, d):
    """ds005305 resting state: 30-s eyes-closed / eyes-open blocks alternating inside one file (RS_EC / RS_EO).
    Label 0 = eyes closed, 1 = eyes open. BioSemi 64 -> 19 TEN20 channels. No EOG channel in this dataset."""
    import mne, pandas as pd
    stem = f"ds005305/{unit}/eeg/{unit}_task-restingstate"
    fetch(stem + "_eeg.fdt", f"{d}/r.fdt")
    raw = mne.io.read_raw_eeglab(fetch(stem + "_eeg.set", f"{d}/r.set"), preload=True, verbose=False)
    ev = pd.read_csv(fetch(stem + "_events.tsv", f"{d}/ev.tsv"), sep="\t")
    raw.pick(list(BIOSEMI)); raw.rename_channels(BIOSEMI); raw.reorder_channels(TEN20)
    raw.set_channel_types({c: "eeg" for c in TEN20}); raw.set_montage("standard_1005", verbose=False)
    m = ev.value.astype(str).isin(["RS_EC", "RS_EO"]).values
    ons = ev.onset.values[m].astype(float); labs = [0 if v == "RS_EC" else 1 for v in ev.value.values[m]]
    dur = raw.n_times / raw.info["sfreq"]
    return raw, {}, _blocks_from_markers(ons, labs, dur, cap=40.0)


def load_cuba(unit, d):
    """ds007823: 8 min eyes closed, then ~15-20-s eyes_closed / eyes_open blocks (events trial_type). Only the
    alternating part is labelled (from the first eyes_open marker on; blocks capped at 25 s). Pg1/Pg2/ECG dropped."""
    import mne, pandas as pd
    stem = f"ds007823/{unit}/eeg/{unit}_task-COVID"
    raw = mne.io.read_raw_edf(fetch(stem + "_eeg.edf", f"{d}/r.edf"), preload=True, verbose=False)
    ev = pd.read_csv(fetch(stem + "_events.tsv", f"{d}/ev.tsv"), sep="\t")
    low = {c.strip().upper(): c for c in raw.ch_names}
    want = {c: (low.get(c.upper()) or low.get({v: k for k, v in CUBA_REN.items()}.get(c, c).upper())) for c in TEN20}
    raw.pick([want[c] for c in TEN20]); raw.rename_channels({want[c]: c for c in TEN20})
    raw.set_channel_types({c: "eeg" for c in TEN20}); raw.set_montage("standard_1005", verbose=False)
    m = ev.trial_type.astype(str).isin(["eyes_closed", "eyes_open"]).values
    ons = ev.onset.values[m].astype(float); labs = [0 if v == "eyes_closed" else 1 for v in ev.trial_type.values[m]]
    first = next((i for i, l in enumerate(labs) if l == 1), len(labs))
    dur = raw.n_times / raw.info["sfreq"]
    return raw, {}, _blocks_from_markers(ons, labs, dur, cap=25.0, first_label_idx=first)


# ============================ UBM (w6lib/s2lib, unchanged) ============================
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


# ============================ HAND: sleep (w6lib/s2lib, unchanged) ============================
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


def hand_sleep(eeg_v, fs, onsets):
    eeg = bandpass(eeg_v * 1e6, fs, 0.3, 35.0)
    eeg = resample_to(eeg, fs, HFS)
    E, ok = _epochs(eeg, HFS, onsets)
    sig_all = bandpass(eeg, HFS, 11.0, 16.0); swa_all = bandpass(eeg, HFS, 0.3, 2.0, order=2)
    S_sig, _ = _epochs(sig_all, HFS, onsets); S_swa, _ = _epochs(swa_all, HFS, onsets)
    feats, names = [], []
    w = int(0.3 * HFS)
    for c, ch in enumerate(SLEEP_EEG):
        xe = E[:, c]
        blk = spectral_block(xe); blk.update(hjorth(xe))
        env_all = np.sqrt(signal.convolve(sig_all[c] ** 2, np.ones(w) / w, mode="same"))
        blk["spindle_n"] = spindle_counts(S_sig[:, c], 2.5 * np.median(env_all))
        blk["sw_n"], blk["sw_p2p"] = slow_waves(S_swa[:, c])
        for k, v in blk.items():
            feats.append(v); names.append(f"{ch}_{k}")
    return np.nan_to_num(np.stack(feats, 1)).astype(np.float32), names, ok


# ============================ HAND: general (w6lib/s2lib, unchanged) ============================
FS = 200.0
HOMOLOGOUS = [("F3", "F4"), ("C3", "C4"), ("P3", "P4"), ("O1", "O2"), ("F7", "F8"), ("T7", "T8"),
              ("P7", "P8"), ("FC3", "FC4"), ("CP3", "CP4")]
BANDS = {"delta": (1, 4), "theta": (4, 8), "alpha": (8, 13), "sigma": (11, 16), "beta": (13, 30), "gamma": (30, 45)}
COH_BANDS = ["delta", "theta", "alpha", "beta", "gamma"]


def hand_signal(raw):
    r = raw.copy().load_data()
    r.filter(0.5, None, verbose=False)
    if r.info["sfreq"] > 125:
        r.notch_filter([50.0, 60.0], verbose=False)
    r.resample(FS, verbose=False)
    return r.get_data() * 1e6


def cut(sig, starts, duration, fs=FS):
    n = int(round(duration * fs)); idx = [int(round(s * fs)) for s in starts]
    return np.stack([sig[..., i:i + n] for i in idx])


def per_channel(x):
    x = np.asarray(x, np.float64); N, C, T = x.shape
    nper = min(int(2 * FS), T)
    f, p = signal.welch(x, fs=FS, nperseg=nper, axis=-1); df = f[1] - f[0]
    tot_m = (f >= 1) & (f <= 45); tot = p[..., tot_m].sum(-1) * df + 1e-20
    feats = []
    for lo, hi in BANDS.values():
        m = (f >= lo) & (f < hi); feats.append(np.log(p[..., m].sum(-1) * df + 1e-20))
    for lo, hi in BANDS.values():
        m = (f >= lo) & (f < hi); feats.append(np.log(p[..., m].sum(-1) * df / tot + 1e-12))
    m = (f >= 2) & (f <= 40)
    lf, lp = np.log10(f[m]), np.log10(p[..., m] + 1e-20)
    A = np.vstack([lf, np.ones_like(lf)]).T
    coef = np.linalg.lstsq(A, lp.reshape(-1, m.sum()).T, rcond=None)[0]
    feats += [coef[0].reshape(N, C), coef[1].reshape(N, C)]
    d1, d2 = np.diff(x, axis=-1), np.diff(x, n=2, axis=-1)
    v0, v1, v2 = x.var(-1) + 1e-20, d1.var(-1) + 1e-20, d2.var(-1) + 1e-20
    mob = np.sqrt(v1 / v0)
    feats += [np.log(v0), mob, np.sqrt(v2 / v1) / mob, np.log(np.abs(d1).mean(-1) + 1e-12)]
    pn = p[..., tot_m] / (p[..., tot_m].sum(-1, keepdims=True) + 1e-20)
    feats.append(-(pn * np.log(pn + 1e-20)).sum(-1) / np.log(pn.shape[-1]))
    fsel = f[tot_m]; cum = np.cumsum(pn, -1)
    feats.append(fsel[np.minimum((cum < 0.9).sum(-1), len(fsel) - 1)])
    am = (f >= 7) & (f <= 14)
    feats.append((p[..., am] * f[am]).sum(-1) / (p[..., am].sum(-1) + 1e-20))
    feats += [stats.skew(x, axis=-1), stats.kurtosis(x, axis=-1)]
    return np.nan_to_num(np.stack(feats, -1)).astype(np.float32)


def _csd_all(x, nper):
    step = nper // 2; win = signal.get_window("hann", nper)
    N, C, T = x.shape; acc, n = None, 0
    for s0 in range(0, T - nper + 1, step):
        s = signal.detrend(x[..., s0:s0 + nper], axis=-1) * win
        F = np.fft.rfft(s, axis=-1)
        cs = np.einsum("nif,njf->nijf", F, np.conj(F))
        acc = cs if acc is None else acc + cs; n += 1
    return np.fft.rfftfreq(nper, 1 / FS), acc / max(n, 1)


def coherence(x, ch_names):
    x = np.asarray(x, np.float64); N, C, T = x.shape
    nper = max(min(int(2 * FS), T // 2 if T >= 2 * FS else T), int(FS // 2))
    f, S = _csd_all(x, nper)
    idx = {c: i for i, c in enumerate(ch_names)}; iu = np.triu_indices(C, 1)
    out = []
    for b in COH_BANDS:
        lo, hi = BANDS[b]; m = (f >= lo) & (f < hi)
        Sb = S[..., m].mean(-1)
        P = np.real(np.einsum("nii->ni", Sb))
        coh = np.abs(Sb) ** 2 / (P[:, :, None] * P[:, None, :] + 1e-30)
        out.append(coh[:, iu[0], iu[1]].mean(-1))
        for a, c in HOMOLOGOUS:
            if a in idx and c in idx:
                out.append(coh[:, idx[a], idx[c]])
    return np.stack(out, -1).astype(np.float32)


def hand_general(x, ch_names):
    pc = per_channel(x)
    return np.concatenate([pc.reshape(len(x), -1), coherence(x, ch_names)], 1)


# ============================ AMP twin (unchanged) ============================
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


# ============================ ART twin (S2, unchanged) ============================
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


# ============================ retrieval (unchanged) ============================
def unit_z(X, units):
    Z = np.empty_like(X, dtype=np.float64)
    for u in np.unique(units):
        m = units == u
        mu = X[m].mean(0); sd = X[m].std(0) + 1e-6
        Z[m] = (X[m] - mu) / sd
    return Z


def global_std(X):
    X = np.asarray(X, np.float64)
    return (X - X.mean(0)) / (X.std(0) + 1e-8)


def pca_whiten(X, k=32):
    X = np.asarray(X, np.float64); X = X - X.mean(0)
    U, S, Vt = np.linalg.svd(X, full_matrices=False)
    k = min(k, len(S))
    return (X @ Vt[:k].T) / (S[:k] / np.sqrt(len(X) - 1) + 1e-8)


def l2n(X):
    return X / (np.linalg.norm(X, axis=1, keepdims=True) + 1e-12)


def knn_other_subject(X, subj, kmax=20, csls_k=0, block=2048, pile_mask=None):
    Xn = l2n(np.asarray(X, np.float32)); N = len(Xn)
    subj = np.asarray(subj)
    bad_pile = None if pile_mask is None else ~np.asarray(pile_mask)
    r = None
    if csls_k:
        r = np.zeros(N, np.float32)
        for i in range(0, N, block):
            S = Xn[i:i + block] @ Xn.T
            S[subj[i:i + block, None] == subj[None, :]] = -np.inf
            if bad_pile is not None:
                S[:, bad_pile] = -np.inf
            r[i:i + block] = np.sort(S, 1)[:, -csls_k:].mean(1)
    out = np.zeros((N, kmax), np.int64)
    for i in range(0, N, block):
        S = Xn[i:i + block] @ Xn.T
        if r is not None:
            S = 2 * S - r[None, :]
        S[subj[i:i + block, None] == subj[None, :]] = -np.inf
        if bad_pile is not None:
            S[:, bad_pile] = -np.inf
        part = np.argpartition(-S, kmax, axis=1)[:, :kmax]
        o = np.take_along_axis(S, part, 1).argsort(1)[:, ::-1]
        out[i:i + block] = np.take_along_axis(part, o, 1)
    return out


def ranks_ap(X, y, subj, block=1024):
    Xn = l2n(np.asarray(X, np.float32)); N = len(Xn); y = np.asarray(y); subj = np.asarray(subj)
    ap = np.zeros(N)
    for i in range(0, N, block):
        S = Xn[i:i + block] @ Xn.T
        S[subj[i:i + block, None] == subj[None, :]] = -np.inf
        order = np.argsort(-S, 1)
        for j in range(len(S)):
            q = i + j
            o = order[j]; o = o[subj[o] != subj[q]]
            rel = (y[o] == y[q]).astype(np.float64)
            if rel.sum() == 0:
                ap[q] = 0; continue
            cs = np.cumsum(rel)
            ap[q] = (cs[rel > 0] / (np.nonzero(rel)[0] + 1)).mean()
    return ap


def per_query_prec(nb, y, k):
    return (y[nb[:, :k]] == y[:, None]).mean(1)


def macro(v, y, classes=None):
    classes = np.unique(y) if classes is None else classes
    return float(np.mean([v[y == c].mean() for c in classes]))


def hubness_skew(nb, k=5):
    occ = np.bincount(nb[:, :k].ravel(), minlength=len(nb))
    return float(stats.skew(occ))
