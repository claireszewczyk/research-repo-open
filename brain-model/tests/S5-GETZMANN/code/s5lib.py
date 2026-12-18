"""s5lib: shared machinery for S5 (label-free retrieval on Getzmann ds005385, a NeuralBench-named held-out set).

Copied from S2 s2lib.py with definitions UNCHANGED (frozen): UBM processor/encoder/embedding (token-mean +
per-channel pool), PERM recipe (permute every tensor, torch generator seed 7), general HAND (per-channel
spectral/Hjorth + coherence), AMP twin, ART twin, unit_z, global_std, pca_whiten, cosine other-subject kNN,
average precision, macro, CSLS, hubness, ds003478 loader.
New here (pre-registered): loaders for Getzmann ds005385 and ds004148 (EC/EO in separate files), blink-rate
features (added to the ART twin), FILE twin (file-level non-brain properties).
"""
import copy, logging, os, re, subprocess, warnings
import numpy as np
from scipy import signal, stats

warnings.filterwarnings("ignore")
logging.getLogger("neuralset").setLevel(logging.ERROR)
os.environ.setdefault("LOGURU_LEVEL", "ERROR")

DATA = "DATA_DIR/data"
WORK = os.environ.get("S5_WORK", f"{DATA}/work_s5")
DL = f"{DATA}/dl_s5"
S3 = "https://s3.amazonaws.com/openneuro.org"
PERM_SEED = 7
os.makedirs(WORK, exist_ok=True); os.makedirs(DL, exist_ok=True)

TEN20 = ["Fp1", "Fp2", "F7", "F3", "Fz", "F4", "F8", "T7", "C3", "Cz", "C4", "T8",
         "P7", "P3", "Pz", "P4", "P8", "O1", "O2"]
EYES_FRONTAL = ["Fp1", "Fp2", "F7", "F8"]
POSTERIOR = ["P7", "P3", "Pz", "P4", "P8", "O1", "O2"]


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


def _ten20(raw):
    low = {c.lower(): c for c in raw.ch_names}
    raw.pick([low[c.lower()] for c in TEN20]); raw.rename_channels({low[c.lower()]: c for c in TEN20})
    raw.set_channel_types({c: "eeg" for c in TEN20})
    raw.set_montage("standard_1005", verbose=False)
    return raw


# ============================ loaders ============================
def load_getzmann(unit, d):
    """ds005385 ses-1 acq-pre. -> [(raw TEN20 in V, label, file_meta)] for EyesClosed (0) and EyesOpen (1)."""
    import mne
    out = []
    for task, lab in (("EyesClosed", 0), ("EyesOpen", 1)):
        key = f"ds005385/{unit}/ses-1/eeg/{unit}_ses-1_task-{task}_acq-pre_eeg.edf"
        raw = mne.io.read_raw_edf(fetch(key, f"{d}/{task}.edf"), preload=True, verbose=False)
        meta = dict(n_ch_file=len(raw.ch_names), meas=raw.info["meas_date"].timestamp() if raw.info["meas_date"] else 0.0)
        out.append((_ten20(raw), lab, meta))
    return out


def load_ds004148(unit, d):
    """ds004148 ses-session1 eyesclosed (0) / eyesopen (1), BrainVision."""
    import mne
    out = []
    for task, lab in (("eyesclosed", 0), ("eyesopen", 1)):
        stem = f"ds004148/{unit}/ses-session1/eeg/{unit}_ses-session1_task-{task}_eeg"
        for ext in (".eeg", ".vmrk", ".vhdr"):
            fetch(stem + ext, f"{d}/{os.path.basename(stem)}{ext}")
        raw = mne.io.read_raw_brainvision(f"{d}/{os.path.basename(stem)}.vhdr", preload=True, verbose=False)
        meta = dict(n_ch_file=len(raw.ch_names), meas=raw.info["meas_date"].timestamp() if raw.info["meas_date"] else 0.0)
        out.append((_ten20(raw), lab, meta))
    return out


def load_eyes(unit, d):
    """ds003478 run-01 (S2 loader, unchanged). -> mne Raw (19 TEN20 EEG, V), exg dict, block table.
    Trigger codes 1-6 every ~2 s within each 1-min block; odd = eyes closed (0), even = eyes open (1)."""
    import mne, pandas as pd
    stem = f"ds003478/{unit}/eeg/{unit}_task-Rest_run-01"
    fetch(stem + "_eeg.fdt", f"{d}/r.fdt")
    raw = mne.io.read_raw_eeglab(fetch(stem + "_eeg.set", f"{d}/r.set"), preload=True, verbose=False)
    ev = pd.read_csv(fetch(stem + "_events.tsv", f"{d}/ev.tsv"), sep="\t")
    low = {c.lower(): c for c in raw.ch_names}
    exg = {k: raw.get_data(picks=[low[k.lower()]])[0] for k in ("HEOG", "VEOG") if k.lower() in low}
    raw.pick([low[c.lower()] for c in TEN20]); raw.rename_channels({low[c.lower()]: c for c in TEN20})
    raw.set_channel_types({c: "eeg" for c in TEN20})
    raw.set_montage("standard_1005", verbose=False)
    v = pd.to_numeric(ev["value"], errors="coerce"); o = ev.onset.values.astype(float)
    m = v.between(1, 6).values
    codes, ons = v.values[m].astype(int), o[m]
    blocks = []
    if len(codes):
        s = 0
        for i in range(1, len(codes) + 1):
            if i == len(codes) or codes[i] != codes[s]:
                blocks.append((ons[s], ons[i - 1] + 0.5, 0 if codes[s] % 2 == 1 else 1)); s = i
    return raw, exg, blocks


# ============================ UBM (s2lib, unchanged) ============================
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


# ============================ HAND: general (s2lib, unchanged) ============================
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


# ============================ AMP twin (s2lib, unchanged) ============================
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


# ============================ ART twin (s2lib, unchanged; called with exg=None in S5) ============================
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
    return np.nan_to_num(np.concatenate(out, 1)).astype(np.float32)


# ============================ new in S5 (pre-registered) ============================
def blink_signal(raw_v):
    """Frontal EOG proxy: mean of Fp1, Fp2 (uV), band-passed 0.5-8 Hz, at native fs."""
    fs = raw_v.info["sfreq"]
    x = raw_v.get_data(picks=["Fp1", "Fp2"]).mean(0) * 1e6
    sos = signal.butter(2, [0.5, 8.0], btype="band", fs=fs, output="sos")
    return signal.sosfiltfilt(sos, x), fs


def blink_feats(v_cut, fs, thr):
    """Per window: blink count per minute (peaks of |v| above thr, >= 0.3 s apart, 0.05-0.5 s above half thr)
    and log max peak-to-peak of the 0.5-8 Hz frontal signal. thr is fixed per UNIT from all of its windows."""
    out = []
    for v in v_cut:
        pk, _ = signal.find_peaks(np.abs(v), height=thr, distance=int(0.3 * fs), width=(0.05 * fs * 0.5, 0.5 * fs))
        out.append([len(pk) * 60.0 / (len(v) / fs), np.log(np.ptp(v) + 1e-6)])
    return np.asarray(out, np.float32)


def file_props(raw_v, meta, partner_meas=None):
    """FILE twin: file-level, non-brain recording properties (constant for every window of a file).
    log duration; channels in file; log absolute 50/60-Hz line power (mean over TEN20); log mean |DC offset| over
    posterior channels (electrode polarisation / impedance era); number of near-flat TEN20 channels.
    EDF/BrainVision header times are NOT used: in ds005385 they are the 2024 BIDS-conversion stamps (EyesOpen always
    written ~3 s before EyesClosed), so they would leak the label without saying anything about the recording."""
    fs = raw_v.info["sfreq"]; x = raw_v.get_data() * 1e6
    dur = x.shape[1] / fs
    f, p = signal.welch(x, fs=fs, nperseg=int(2 * fs), axis=-1)
    line = p[:, ((f >= 49) & (f <= 51)) | ((f >= 59) & (f <= 61))].sum(-1) * (f[1] - f[0])
    pi = [TEN20.index(c) for c in POSTERIOR]
    dc = float(np.log(np.abs(x[pi].mean(1)).mean() + 1e-6))
    flat = float((x.std(1) < 0.5).sum())
    return np.array([np.log(dur), meta["n_ch_file"], float(np.log(line + 1e-20).mean()), dc, flat], np.float32)


# ============================ retrieval (s2lib, unchanged) ============================
def unit_z(X, units):
    Z = np.empty_like(X, dtype=np.float32)
    for u in np.unique(units):
        m = units == u
        xm = np.asarray(X[m], np.float64)
        mu = xm.mean(0); sd = xm.std(0) + 1e-6
        Z[m] = (xm - mu) / sd
    return Z


def global_std(X):
    X = np.asarray(X, np.float32)
    return (X - X.mean(0)) / (X.std(0) + 1e-8)


def pca_whiten(X, k=32):
    X = np.asarray(X, np.float64); X = X - X.mean(0)
    U, S, Vt = np.linalg.svd(X, full_matrices=False)
    k = min(k, len(S))
    return (X @ Vt[:k].T) / (S[:k] / np.sqrt(len(X) - 1) + 1e-8)


def l2n(X):
    return X / (np.linalg.norm(X, axis=1, keepdims=True) + 1e-12)


def knn_other_subject(X, subj, kmax=20, csls_k=0, block=2048, pile_mask=None):
    """Cosine kNN; candidates from other subjects only (and inside pile_mask if given)."""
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
