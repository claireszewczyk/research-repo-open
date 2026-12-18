"""W5 within-lab sleep meta-analysis: shared machinery, copied from W4 sleep-at-the-edges lib.py.
Only changes: WORK path; coherence skips homologous pairs a lab does not record (HMC has F4/C4/O2/C3 only).
Original docstring:
HAND features are reused from CHECK home-turf scorecard lib.py (per-channel spectral/Hjorth/etc + coherence),
plus a few sleep-expert features (slow-oscillation counts/amplitude, spindle-band envelope, ratios) and
EOG/EMG (EXG) features. UBM: universal_brain.load_encoder(small|base, device="eeg") + load_processor,
token-mean readout. PERM: every weight tensor permuted within itself, seed 7."""
import copy
import logging
import os
import warnings

import numpy as np
from scipy import signal, stats

warnings.filterwarnings("ignore")
logging.getLogger("neuralset").setLevel(logging.ERROR)
os.environ.setdefault("LOGURU_LEVEL", "ERROR")

RAW = "DATA_DIR/data/raw"
WORK = "DATA_DIR/w5m/work/emb"
FS = 200.0
PERM_SEED = 7
SLEEP_CH = ["F3", "F4", "C3", "C4", "O1", "O2"]
HOMOLOGOUS = [("F3", "F4"), ("C3", "C4"), ("O1", "O2")]
BANDS = {"delta": (1, 4), "theta": (4, 8), "alpha": (8, 13), "sigma": (11, 16), "beta": (13, 30), "gamma": (30, 45)}
COH_BANDS = ["delta", "theta", "alpha", "beta", "gamma"]
STAGES = ["W", "N1", "N2", "N3", "R"]

_PROC, _ENC = {}, {}


# ---------------- UBM ----------------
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
            flat = p.data.reshape(-1)
            p.data.copy_(flat[torch.randperm(flat.numel(), generator=g)].view_as(p))
    return e


def encoder(size, perm=False):
    import torch
    torch.set_num_threads(int(os.environ.get("NTHREADS", "4")))
    key = (size, perm)
    if key not in _ENC:
        if (size, False) not in _ENC:
            import universal_brain as ub
            _ENC[(size, False)] = ub.load_encoder(size, device="eeg", progress=False).eval()
        if perm:
            _ENC[key] = permuted(_ENC[(size, False)]).eval()
    return _ENC[key]


def ubm_inputs(raw, starts, duration, size):
    out = processor(size)(raw, starts=[float(s) for s in starts], duration=duration)
    return out["x"].numpy().astype(np.float32), out["channel_positions"][0].numpy().astype(np.float32)


def embed(x, pos, size, perm=False, batch=32):
    import torch
    enc = encoder(size, perm)
    out = []
    with torch.no_grad():
        for i in range(0, len(x), batch):
            xb = torch.tensor(np.asarray(x[i:i + batch], np.float32))
            pb = torch.tensor(np.broadcast_to(pos, (len(xb),) + pos.shape).copy())
            out.append(enc(x=xb, channel_positions=pb).mean(1).float().numpy())
    return np.concatenate(out)


# ---------------- signal prep for HAND ----------------
def hand_signal(raw, hp=0.3):
    """µV, high-pass, 50+60 Hz notch, resampled to 200 Hz. (C, T) float64."""
    r = raw.copy().load_data()
    r.filter(hp, None, verbose=False)
    if r.info["sfreq"] > 125:
        r.notch_filter([50.0, 60.0], verbose=False)
    r.resample(FS, verbose=False)
    return r.get_data() * 1e6


def cut(sig, starts, duration):
    n = int(round(duration * FS))
    idx = [int(round(s * FS)) for s in starts]
    return np.stack([sig[:, i:i + n] for i in idx])


# ---------------- HAND (from CHECK home-turf) ----------------
PER_CH = ([f"logpow_{b}" for b in BANDS] + [f"rel_{b}" for b in BANDS]
          + ["slope", "offset", "hj_act", "hj_mob", "hj_comp", "log_linelen", "spec_ent", "sef90", "paf",
             "skew", "kurt"])


def per_channel(x):
    x = np.asarray(x, np.float64)
    N, C, T = x.shape
    nper = min(int(2 * FS), T)
    f, p = signal.welch(x, fs=FS, nperseg=nper, axis=-1)
    df = f[1] - f[0]
    tot_m = (f >= 1) & (f <= 45)
    tot = p[..., tot_m].sum(-1) * df + 1e-20
    feats = []
    for lo, hi in BANDS.values():
        m = (f >= lo) & (f < hi)
        feats.append(np.log(p[..., m].sum(-1) * df + 1e-20))
    for lo, hi in BANDS.values():
        m = (f >= lo) & (f < hi)
        feats.append(np.log(p[..., m].sum(-1) * df / tot + 1e-12))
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
    fsel = f[tot_m]
    cum = np.cumsum(pn, -1)
    feats.append(fsel[np.minimum((cum < 0.9).sum(-1), len(fsel) - 1)])
    am = (f >= 7) & (f <= 14)
    feats.append((p[..., am] * f[am]).sum(-1) / (p[..., am].sum(-1) + 1e-20))
    feats += [stats.skew(x, axis=-1), stats.kurtosis(x, axis=-1)]
    return np.nan_to_num(np.stack(feats, -1)).astype(np.float32)


def _csd_all(x, nper):
    step = nper // 2
    win = signal.get_window("hann", nper)
    N, C, T = x.shape
    acc, n = None, 0
    for s0 in range(0, T - nper + 1, step):
        s = signal.detrend(x[..., s0:s0 + nper], axis=-1) * win
        F = np.fft.rfft(s, axis=-1)
        cs = np.einsum("nif,njf->nijf", F, np.conj(F))
        acc = cs if acc is None else acc + cs
        n += 1
    return np.fft.rfftfreq(nper, 1 / FS), acc / max(n, 1)


def coherence(x, ch_names):
    x = np.asarray(x, np.float64)
    N, C, T = x.shape
    f, S = _csd_all(x, int(2 * FS))
    idx = {c: i for i, c in enumerate(ch_names)}
    out, names = [], []
    iu = np.triu_indices(C, 1)
    for b in COH_BANDS:
        lo, hi = BANDS[b]
        m = (f >= lo) & (f < hi)
        Sb = S[..., m].mean(-1)
        P = np.real(np.einsum("nii->ni", Sb))
        coh = np.abs(Sb) ** 2 / (P[:, :, None] * P[:, None, :] + 1e-30)
        out.append(coh[:, iu[0], iu[1]].mean(-1)); names.append(f"coh_all_{b}")
        for a, c in HOMOLOGOUS:
            if a in idx and c in idx:
                out.append(coh[:, idx[a], idx[c]]); names.append(f"coh_{a}{c}_{b}")
    return np.stack(out, -1).astype(np.float32), names


def sleep_expert(x):
    """Sleep-specific features per channel. x (N, C, T) µV, 30-s epochs.
    SO: 0.5-2 Hz band, negative-going half waves with peak-to-peak > 75 µV (AASM N3 criterion) and a
    relative version (> 2 x recording-free median would leak, so absolute only); spindle: 11-16 Hz RMS
    envelope max/mean ratio and fraction of time above 2x its epoch median; ratios delta/beta, theta/alpha."""
    N, C, T = x.shape
    b, a = signal.butter(2, [0.5, 2.0], btype="band", fs=FS)
    so = signal.filtfilt(b, a, x, axis=-1)
    b2, a2 = signal.butter(4, [11.0, 16.0], btype="band", fs=FS)
    sp = signal.filtfilt(b2, a2, x, axis=-1)
    env = np.abs(signal.hilbert(sp, axis=-1))
    k = int(0.5 * FS)
    env = signal.lfilter(np.ones(k) / k, 1, env, axis=-1)
    feats = []
    ptp_frac, so_count, so_amp = [], [], []
    seg = int(1.0 * FS)
    nseg = T // seg
    s2 = so[..., :nseg * seg].reshape(N, C, nseg, seg)
    ptp = s2.max(-1) - s2.min(-1)
    feats.append((ptp > 75).mean(-1))                       # fraction of 1-s segments with SO ptp > 75 µV
    feats.append(np.log(np.median(ptp, -1) + 1e-6))          # typical SO amplitude
    feats.append(np.log(ptp.max(-1) + 1e-6))
    med = np.median(env, -1, keepdims=True) + 1e-9
    feats.append(np.log(env.max(-1) / med[..., 0]))
    feats.append((env > 2 * med).mean(-1))
    f, p = signal.welch(x, fs=FS, nperseg=int(2 * FS), axis=-1)
    def bp(lo, hi):
        m = (f >= lo) & (f < hi)
        return p[..., m].sum(-1) + 1e-20
    feats.append(np.log(bp(1, 4) / bp(13, 30)))
    feats.append(np.log(bp(4, 8) / bp(8, 13)))
    feats.append(np.log(bp(0.5, 1) + 1e-20))                 # very slow power
    return np.nan_to_num(np.stack(feats, -1)).astype(np.float32)


SE_NAMES = ["so_frac75", "so_medptp", "so_maxptp", "spin_envmax", "spin_frac2x", "delta_beta", "theta_alpha", "logpow_sub1"]


def hand_sleep(x, ch_names):
    """HAND = per-channel general block + coherence + sleep-expert block. x (N, C, T) µV."""
    pc = per_channel(x)
    se = sleep_expert(x)
    coh, cn = coherence(x, ch_names)
    names = ([f"{c}_{n}" for c in ch_names for n in PER_CH] + [f"{c}_{n}" for c in ch_names for n in SE_NAMES] + cn)
    return np.concatenate([pc.reshape(len(x), -1), se.reshape(len(x), -1), coh], 1), names


def exg_features(x, names):
    """EOG/EMG-only features. x (N, C, T) µV."""
    f, p = signal.welch(x, fs=FS, nperseg=int(2 * FS), axis=-1)
    out, nm = [], []
    for i, c in enumerate(names):
        for lo, hi in [(0.3, 2), (2, 8), (8, 20), (20, 45), (45, 95)]:
            m = (f >= lo) & (f < hi)
            out.append(np.log(p[:, i, m].sum(-1) + 1e-20)); nm.append(f"{c}_pow{lo}-{hi}")
        out.append(np.log(x[:, i].var(-1) + 1e-20)); nm.append(f"{c}_logvar")
        out.append(np.log(np.abs(np.diff(x[:, i], axis=-1)).mean(-1) + 1e-12)); nm.append(f"{c}_linelen")
        seg = x[:, i, : (x.shape[-1] // int(FS)) * int(FS)].reshape(len(x), -1, int(FS))
        out.append(np.log(seg.std(-1).max(-1) + 1e-6) - np.log(seg.std(-1).mean(-1) + 1e-6)); nm.append(f"{c}_burst")
    if names[:2] == ["EOG1", "EOG2"]:  # two EOG channels -> anti-correlation (REMs)
        a, b = x[:, 0] - x[:, 0].mean(-1, keepdims=True), x[:, 1] - x[:, 1].mean(-1, keepdims=True)
        out.append((a * b).mean(-1) / (a.std(-1) * b.std(-1) + 1e-9)); nm.append("eog_corr")
    return np.nan_to_num(np.stack(out, -1)).astype(np.float32), nm


def atomic_savez(path, **kw):
    tmp = path + ".tmp.npz"
    np.savez(tmp, **kw)
    os.replace(tmp, path)
