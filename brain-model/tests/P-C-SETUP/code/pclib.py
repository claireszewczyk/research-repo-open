"""P-C recording-setup detector: shared machinery.

Datasets (OpenNeuro S3, CC0), subject selection, download, loading to a common 18-channel 10-20 set,
harmonisation steps (each switchable for the ablation ladder), UBM/PERM embedding, HAND-QC features.
Scope: recording setups only (manufacturer, mains frequency, reference, dataset). Never people.
"""
import copy, json, logging, os, re, urllib.request, urllib.parse, warnings
import xml.etree.ElementTree as ET
import numpy as np
from scipy import signal, stats

warnings.filterwarnings("ignore")
logging.getLogger("mne").setLevel(logging.ERROR)
os.environ.setdefault("LOGURU_LEVEL", "ERROR")

ROOT = "DATA_DIR/pc"
DATA = f"{ROOT}/data/raw"          # downloaded files (untrusted data; never executed)
WORK = os.environ.get("PC_WORK", f"{ROOT}/data/work")  # per-recording checkpoints
S3 = "https://s3.amazonaws.com/openneuro.org"
NS = "{http://s3.amazonaws.com/doc/2006-03-01/}"
FS = 200.0                         # common rate (UBM's own rate)
SEG_START, SEG_LEN = 10.0, 180.0   # seconds kept per recording (start offset, max length)
WIN = 8.0                          # UBM window length (s), non-overlapping
N_SUB = 12                         # subjects per dataset
PERM_SEED = 7
# 18 channels: the 10-20 set minus Cz (Cz is the online reference / absent in EGI and others)
CH18 = ["Fp1", "Fp2", "F7", "F3", "Fz", "F4", "F8", "T7", "C3", "C4", "T8",
        "P7", "P3", "Pz", "P4", "P8", "O1", "O2"]
OLD = {"T3": "T7", "T4": "T8", "T5": "P7", "T6": "P8"}
BIOSEMI64 = ("Fp1 AF7 AF3 F1 F3 F5 F7 FT7 FC5 FC3 FC1 C1 C3 C5 T7 TP7 CP5 CP3 CP1 P1 P3 P5 P7 P9 PO7 PO3 O1 Iz Oz POz "
             "Pz CPz Fpz Fp2 AF8 AF4 AFz Fz F2 F4 F6 F8 FT8 FC6 FC4 FC2 FCz Cz C2 C4 C6 T8 TP8 CP6 CP4 CP2 P2 P4 P6 P8 "
             "P10 PO8 PO4 O2").split()

# ---------------------------------------------------------------- dataset table (pre-registered)
# man = amplifier manufacturer (sidecar), line = PowerLineFrequency (sidecar), ref = EEGReference (sidecar),
# refclass = pre-registered grouping for T4, kind = rest/task, task = BIDS task entity, sub = subject filter regex
DATASETS = {
    "ds002778": dict(man="BioSemi", line=60, fs=512, ref="n/a (BioSemi CMS/DRL, unreferenced bdf)", refclass="CMS/DRL", kind="rest", task="rest", sub=r"^sub-hc\d+$", ses=None),
    "ds003775": dict(man="BioSemi", line=50, fs=1024, ref="average (sidecar)", refclass="average", kind="rest", task="resteyesc", sub=r"^sub-", ses="ses-t1"),
    "ds005662": dict(man="BioSemi", line=50, fs=2048, ref="CMS/DRL", refclass="CMS/DRL", kind="task", task="video", sub=r"^sub-", ses=None),
    "ds006547": dict(man="BrainProducts", line=60, fs=500, ref="FCz", refclass="vertex", kind="task", task="visual", sub=r"^sub-", ses=None),
    "ds005385": dict(man="BrainProducts", line=50, fs=1000, ref="FCz", refclass="vertex", kind="rest", task="EyesClosed", sub=r"^sub-", ses="ses-1"),
    "ds007609": dict(man="EGI", line=60, fs=500, ref="average (shared preprocessed: CleanLine, 0.1-50 Hz)", refclass="average", kind="rest", task="rest", sub=r"^sub-", ses=None),
    "ds004444": dict(man="EGI", line=50, fs=1000, ref="Cz", refclass="vertex", kind="task", task="smrbmi", sub=r"^sub-", ses=None),
    "ds005815": dict(man="Neuroscan", line=60, fs=1000, ref="A1/A2 (linked ears)", refclass="ears", kind="rest", task="rest1", sub=r"^sub-", ses=None),
    "ds006839": dict(man="Neuroscan", line=50, fs=1000, ref="FCz", refclass="vertex", kind="rest", task="resting", sub=r"^sub-", ses=None),
    "ds004626": dict(man="Neuroscan", line=50, fs=1000, ref="between Cz and CPz", refclass="vertex", kind="task", task="DotProbe", sub=r"^sub-", ses=None),
}


# ---------------------------------------------------------------- S3 helpers
def _get(url, n=4):
    err = None
    for _ in range(n):
        try:
            with urllib.request.urlopen(url, timeout=120) as r:
                return r.read()
        except Exception as e:
            err = e
    raise err


def list_keys(prefix):
    out, tok = [], None
    while True:
        q = {"list-type": "2", "prefix": prefix, "max-keys": "1000"}
        if tok:
            q["continuation-token"] = tok
        root = ET.fromstring(_get(S3 + "?" + urllib.parse.urlencode(q)))
        out += [(c.find(NS + "Key").text, int(c.find(NS + "Size").text)) for c in root.findall(NS + "Contents")]
        t = root.find(NS + "NextContinuationToken")
        if t is None:
            return out
        tok = t.text


def download(key, size=None):
    dst = f"{DATA}/{key}"
    if os.path.exists(dst) and (size is None or os.path.getsize(dst) == size):
        return dst
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    tmp = dst + ".part"
    with urllib.request.urlopen(f"{S3}/{urllib.parse.quote(key)}", timeout=300) as r, open(tmp, "wb") as f:
        while True:
            b = r.read(1 << 22)
            if not b:
                break
            f.write(b)
    os.replace(tmp, dst)
    return dst


def plan_recordings(ds):
    """Deterministic selection: the first N_SUB subjects (sorted) that match the filter and have the task file.
    One recording per subject, so subject hold-out == recording hold-out."""
    meta = DATASETS[ds]
    keys = list_keys(ds + "/")
    main = [(k, s) for k, s in keys if re.search(r"_eeg\.(edf|bdf|vhdr|set)$", k) and f"task-{meta['task']}_" in k]
    if meta["ses"]:
        main = [(k, s) for k, s in main if f"/{meta['ses']}/" in k]
    bysub = {}
    for k, s in sorted(main):  # sorted -> run-01/run-1 comes first when runs exist
        sub = k.split("/")[1]
        if re.match(meta["sub"], sub):
            bysub.setdefault(sub, (k, s))
    subs = sorted(bysub)[:N_SUB]
    plan = []
    for sub in subs:
        k, s = bysub[sub]
        stem = k.rsplit("_eeg.", 1)[0]
        comp = [(kk, ss) for kk, ss in keys if kk.startswith(stem + "_eeg.") or kk.startswith(stem + "_channels.tsv")
                or kk.startswith(stem + "_eeg.json")]
        plan.append(dict(ds=ds, sub=sub, key=k, files=comp))
    return plan


# ---------------------------------------------------------------- loading
def _egi_map(raw):
    """Map EGI E-numbered channels to the 18 10-20 targets by nearest HydroCel position (montage-based, no labels)."""
    import mne
    n = len([c for c in raw.ch_names if re.match(r"^E\d+$", c)])
    mname = "GSN-HydroCel-257" if n > 200 else "GSN-HydroCel-129"
    m = mne.channels.make_standard_montage(mname)
    pos = m.get_positions()["ch_pos"]
    std = mne.channels.make_standard_montage("standard_1005").get_positions()["ch_pos"]
    # align: both montages are in head coordinates in metres; normalise to unit sphere around centroid
    def unit(d):
        P = np.array(list(d.values()))
        c = P.mean(0)
        return {k: (v - c) / np.linalg.norm(v - c) for k, v in d.items()}
    pu = unit({k: v for k, v in pos.items() if re.match(r"^E\d+$", k) and k in raw.ch_names})
    su = unit(std)
    if mname == "GSN-HydroCel-129":  # standard published 10-20 equivalents of the 129-channel HydroCel net
        return dict(zip(CH18, ["E22", "E9", "E33", "E24", "E11", "E124", "E122", "E45", "E36", "E104", "E108",
                               "E58", "E52", "E62", "E92", "E96", "E70", "E83"]))
    mp = {}
    for t in CH18:  # 256-channel net: nearest electrode on the unit sphere
        e = max(pu, key=lambda k: float(pu[k] @ su[t]))
        mp[t] = e
    return mp


def load_18(path):
    """Return (data V (18,T), fs, mapping dict target->source name, info dict)."""
    import mne
    ext = path.rsplit(".", 1)[-1].lower()
    rd = {"edf": mne.io.read_raw_edf, "bdf": mne.io.read_raw_bdf, "vhdr": mne.io.read_raw_brainvision,
          "set": mne.io.read_raw_eeglab}[ext]
    if ext == "vhdr":  # BIDS renames files but some headers still point at the original names: patch a copy
        txt = open(path, encoding="latin-1").read()
        stem = os.path.basename(path)[:-5]
        fixed = re.sub(r"(?m)^DataFile=.*$", f"DataFile={stem}.eeg", txt)
        fixed = re.sub(r"(?m)^MarkerFile=.*$", f"MarkerFile={stem}.vmrk", fixed)
        if fixed != txt:
            path = path[:-5] + ".patched.vhdr"
            open(path, "w", encoding="latin-1").write(fixed)
    raw = rd(path, preload=False, verbose=False)
    names = raw.ch_names
    clean = {}
    for c in names:
        k = re.sub(r"^(EEG\s*)", "", c).strip().replace("-REF", "").replace("-Ref", "")
        k = OLD.get(k, k)
        clean.setdefault(k.lower(), c)
    mp = {}
    if all(t.lower() in clean for t in CH18):
        mp = {t: clean[t.lower()] for t in CH18}
    elif any(re.match(r"^E\d+$", c) for c in names):
        mp = _egi_map(raw)
    elif "a1" in clean and "b32" in clean:  # BioSemi A1..B32 coding
        lab = dict(zip(BIOSEMI64, [f"{l}{i}" for l in "AB" for i in range(1, 33)]))
        mp = {t: clean[lab[t].lower()] for t in CH18}
    else:
        missing = [t for t in CH18 if t.lower() not in clean]
        raise RuntimeError(f"cannot map channels; missing {missing}; have {names[:40]}")
    fs = raw.info["sfreq"]
    dur = raw.n_times / fs
    t0 = SEG_START if dur >= SEG_START + 60 else 0.0
    t1 = min(dur, t0 + SEG_LEN)
    raw.crop(t0, min(t1 - 1.0 / fs, raw.times[-1]))
    raw.pick([mp[t] for t in CH18]).load_data(verbose=False)
    x = raw.get_data(picks=[mp[t] for t in CH18])  # volts
    return x.astype(np.float64), fs, mp, dict(dur_total=dur, t0=t0, t1=t1, n_ch_file=len(names))


# ---------------------------------------------------------------- harmonisation
STEPS = ("car", "filt", "z")
CONFIGS = {  # ablation ladder (pre-registered). 'resample to 200 Hz' and the 18-channel set are always applied.
    "L0_none": (),
    "L1_car": ("car",),
    "L2_car_filt": ("car", "filt"),
    "FULL": ("car", "filt", "z"),
    "noCAR": ("filt", "z"),
    "noFILT": ("car", "z"),
}


def resample(x, fs, target=FS):
    if abs(fs - target) < 1e-6:
        return x
    from fractions import Fraction
    fr = Fraction(target / fs).limit_denominator(1000)
    return signal.resample_poly(x, fr.numerator, fr.denominator, axis=-1)


def harmonise(x, fs, steps):
    """x (18,T) volts at native fs -> (18,T') at 200 Hz. Steps applied in fixed order: resample, CAR, filter, z."""
    y = resample(x, fs)
    y = y - np.median(y, axis=1, keepdims=True)  # remove DC offset only (no scaling) -- always
    if "car" in steps:
        y = y - y.mean(0, keepdims=True)
    if "filt" in steps:
        sos = signal.butter(4, [0.5, 45.0], btype="band", fs=FS, output="sos")
        y = signal.sosfiltfilt(sos, y, axis=-1)
        for f0 in (50.0, 60.0):  # identical notches for everyone, so the notch is not a giveaway
            b, a = signal.iirnotch(f0, 30.0, fs=FS)
            y = signal.filtfilt(b, a, y, axis=-1)
    if "z" in steps:
        y = (y - y.mean(1, keepdims=True)) / (y.std(1, keepdims=True) + 1e-12)
    return y


# ---------------------------------------------------------------- UBM
_PROC, _ENC = {}, {}


def processor(size):
    if size not in _PROC:
        import universal_brain as ub
        _PROC[size] = ub.load_processor(size, device="eeg")
    return _PROC[size]


def permuted(enc, seed=PERM_SEED):
    import torch
    e = copy.deepcopy(enc)
    g = torch.Generator().manual_seed(seed)
    with torch.no_grad():
        for p in e.parameters():
            flat = p.data.view(-1)
            p.data.copy_(flat[torch.randperm(flat.numel(), generator=g)].view_as(p))
    return e


def encoder(size, perm=False):
    import torch
    torch.set_num_threads(int(os.environ.get("NTHREADS", "4")))
    if (size, False) not in _ENC:
        import universal_brain as ub
        _ENC[(size, False)] = ub.load_encoder(size, device="eeg", progress=False).eval()
    if perm and (size, True) not in _ENC:
        _ENC[(size, True)] = permuted(_ENC[(size, False)]).eval()
    return _ENC[(size, perm)]


def ubm_inputs(y, size, zscored):
    """Harmonised (18,T) at 200 Hz -> processor windows (N,C,T), positions. One recording per processor call.
    Volt-valued input is passed as is; z-scored input is multiplied by 1e-5 (unit variance -> 10 uV) so the
    processor sees EEG-like magnitudes. The processor then applies its own notch (50+60), 0.1 Hz HP and robust scaling."""
    import mne
    info = mne.create_info(CH18, FS, "eeg")
    raw = mne.io.RawArray(y * (1e-5 if zscored else 1.0), info, verbose=False)
    raw.set_montage("standard_1005", verbose=False)
    T = y.shape[1] / FS
    starts = list(np.arange(0.0, T - WIN + 1e-9, WIN))
    out = processor(size)(raw, starts=[float(s) for s in starts], duration=WIN)
    return out["x"].numpy().astype(np.float32), out["channel_positions"][0].numpy().astype(np.float32)


def embed(x, pos, size, perm=False, batch=16):
    """Token mean per window -> (N, D). Recording feature = mean over windows (done by caller)."""
    import torch
    enc = encoder(size, perm)
    tm = []
    with torch.no_grad():
        for i in range(0, len(x), batch):
            xb = torch.tensor(np.asarray(x[i:i + batch], np.float32))
            pb = torch.tensor(np.broadcast_to(pos, (len(xb),) + pos.shape).copy())
            yb = enc(x=xb, channel_positions=pb).float()
            tm.append(yb.mean(1).numpy())
    return np.concatenate(tm)


# ---------------------------------------------------------------- HAND-QC
def hand_qc(y):
    """Expert QC feature set on a harmonised (18,T) 200-Hz recording, computed per 8-s window then averaged.
    Returns (features, names, level_free_mask). level_free=True marks features that do not depend on absolute
    signal level (used for HAND-QCz)."""
    C, T = y.shape
    n = int(WIN * FS)
    W = np.stack([y[:, i:i + n] for i in range(0, T - n + 1, n)])  # (N, C, n)
    f, P = signal.welch(W, fs=FS, nperseg=int(2 * FS), axis=-1)  # 0.5 Hz bins, (N,C,F)
    P = P + 1e-30
    feats, names, lf = [], [], []

    def add(v, nm, levelfree):
        feats.append(float(v)); names.append(nm); lf.append(levelfree)

    logP = np.log10(P)
    # 1) spectral shape: mean log-PSD in 1-Hz bins 1-95 Hz (channel-mean), absolute and relative
    meanlog = logP.mean((0, 1))
    tot = np.log10(P[..., (f >= 1) & (f <= 45)].sum(-1)).mean()
    for lo in range(1, 95, 2):
        m = (f >= lo) & (f < lo + 2)
        add(meanlog[m].mean(), f"logpsd_{lo}_{lo+2}", False)
        add(meanlog[m].mean() - tot, f"relpsd_{lo}_{lo+2}", True)
    # 2) spectral slope (aperiodic exponent) 2-40 Hz and 45-95 Hz, per channel then mean/std
    for lo, hi in ((2, 40), (45, 95)):
        m = (f >= lo) & (f <= hi)
        sl = np.array([np.polyfit(np.log10(f[m]), logP[:, c, m].mean(0), 1)[0] for c in range(C)])
        add(sl.mean(), f"slope_{lo}_{hi}_mean", True); add(sl.std(), f"slope_{lo}_{hi}_std", True)
    # 3) line-noise residuals: peak at 50/60/100(=Nyq edge skip)/120?-> 50, 60 and harmonics below Nyquist (100 Hz)
    for f0 in (50, 60):
        pk = (f >= f0 - 0.5) & (f <= f0 + 0.5)
        nb = ((f >= f0 - 4) & (f <= f0 - 2)) | ((f >= f0 + 2) & (f <= f0 + 4))
        r = logP[..., pk].mean(-1) - logP[..., nb].mean(-1)  # (N,C)
        add(r.mean(), f"line{f0}_resid_mean", True); add(r.max(1).mean(), f"line{f0}_resid_maxch", True)
        add(r.std(1).mean(), f"line{f0}_resid_chstd", True)
    add((logP[..., (f >= 49.5) & (f <= 50.5)].mean() - logP[..., (f >= 59.5) & (f <= 60.5)].mean()), "line50_minus_60", True)
    # 4) high-frequency noise floor
    for lo, hi in ((35, 45), (45, 70), (70, 95)):
        m = (f >= lo) & (f <= hi)
        hf = logP[..., m].mean(-1)
        add(hf.mean(), f"hf_{lo}_{hi}_abs", False); add(hf.mean() - tot, f"hf_{lo}_{hi}_rel", True)
        add(hf.std(1).mean(), f"hf_{lo}_{hi}_chstd", True)
    # 5) amplitude distribution moments (per window, per channel)
    sd = W.std(-1)
    add(np.log10(sd + 1e-30).mean(), "log_sd_mean", False)
    add(np.log10(sd + 1e-30).std(), "log_sd_spread", True)
    add((np.log10(sd.max(1)) - np.log10(np.median(sd, 1))).mean(), "log_sd_max_over_med", True)
    add(stats.skew(W, axis=-1).mean(), "skew_mean", True)
    add(np.abs(stats.skew(W, axis=-1)).mean(), "absskew_mean", True)
    k = stats.kurtosis(W, axis=-1)
    add(k.mean(), "kurt_mean", True); add(np.median(k), "kurt_median", True); add(k.max(1).mean(), "kurt_maxch", True)
    q = np.percentile(np.abs(W), [50, 90, 99], axis=-1)  # (3,N,C)
    add(np.log10(q[1] / (q[0] + 1e-30) + 1e-30).mean(), "q90_over_q50", True)
    add(np.log10(q[2] / (q[0] + 1e-30) + 1e-30).mean(), "q99_over_q50", True)
    add(np.log10(q[2] + 1e-30).mean(), "log_q99_abs", False)
    d = np.diff(W, axis=-1)
    add(np.log10(np.abs(d).mean(-1) / (sd + 1e-30) + 1e-30).mean(), "linelen_over_sd", True)
    add((np.abs(d) < 1e-12 * (sd[..., None] + 1e-30)).mean(), "frac_zero_diff", True)
    # 6) inter-channel correlation structure; flat and bridged channels
    cors, eig1, eig3, bridged, flat = [], [], [], [], []
    iu = np.triu_indices(C, 1)
    for w in W:
        cc = np.corrcoef(w)
        cc = np.nan_to_num(cc)
        cors.append(cc[iu])
        ev = np.sort(np.linalg.eigvalsh(cc))[::-1] / C
        eig1.append(ev[0]); eig3.append(ev[:3].sum())
        bridged.append((cc[iu] > 0.98).mean())
        flat.append((w.std(1) < 0.05 * np.median(w.std(1))).mean())
    cors = np.array(cors)
    add(cors.mean(), "corr_mean", True); add(cors.std(1).mean(), "corr_std", True)
    add(np.abs(cors).mean(), "abscorr_mean", True)
    add(np.percentile(cors, 95, axis=1).mean(), "corr_p95", True); add(np.percentile(cors, 5, axis=1).mean(), "corr_p05", True)
    add(np.mean(eig1), "eig1_frac", True); add(np.mean(eig3), "eig3_frac", True)
    add(np.mean(bridged), "bridged_frac", True); add(np.mean(flat), "flat_frac", True)
    # neighbour vs distant correlation contrast (bridging / reference signature), using fixed index pairs
    pairs_near = [(0, 1), (3, 4), (4, 5), (8, 9), (12, 13), (13, 14), (16, 17)]
    pairs_far = [(0, 16), (1, 17), (2, 10), (7, 6), (3, 15), (5, 11)]
    def pc(pairs):
        return np.mean([np.corrcoef(W[:, a].ravel(), W[:, b].ravel())[0, 1] for a, b in pairs])
    add(pc(pairs_near), "corr_near", True); add(pc(pairs_far), "corr_far", True)
    # 7) temporal stationarity of power (window-to-window CV of log sd)
    add(np.log10(sd + 1e-30).std(0).mean(), "logsd_time_std", True)
    X = np.nan_to_num(np.array(feats, np.float64), nan=0.0, posinf=0.0, neginf=0.0)
    return X, names, np.array(lf)


def atomic_savez(path, **kw):
    tmp = path + ".tmp.npz"
    np.savez_compressed(tmp, **kw)
    os.replace(tmp, path)
