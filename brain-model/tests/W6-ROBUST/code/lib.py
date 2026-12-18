"""W6 robustness under signal damage: shared machinery.
HAND/EXG features and UBM/PERM plumbing copied from W4 'sleep at the edges of life' lib.py
(itself from CHECK home-turf). Added: robust HAND variant (median/IQR band powers, kill test K2)."""
import copy
import logging
import os
import warnings

import numpy as np
from scipy import signal, stats

warnings.filterwarnings("ignore")
logging.getLogger("neuralset").setLevel(logging.ERROR)
os.environ.setdefault("LOGURU_LEVEL", "ERROR")

WORK = "DATA_DIR/w6/work"
FS = 200.0
PERM_SEED = 7
SLEEP_CH = ["F3", "F4", "C3", "C4", "O1", "O2"]
HOMOLOGOUS = [("F3", "F4"), ("C3", "C4"), ("O1", "O2")]
BANDS = {"delta": (1, 4), "theta": (4, 8), "alpha": (8, 13), "sigma": (11, 16), "beta": (13, 30), "gamma": (30, 45)}
COH_BANDS = ["delta", "theta", "alpha", "beta", "gamma"]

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
    """uV, high-pass, 50+60 Hz notch, resampled to 200 Hz. (C, T) float64."""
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


# ---------------- HAND (from CHECK home-turf / W4) ----------------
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


SE_NAMES = ["so_frac75", "so_medptp", "so_maxptp", "spin_envmax", "spin_frac2x", "delta_beta", "theta_alpha", "logpow_sub1"]


def sleep_expert(x):
    N, C, T = x.shape
    b, a = signal.butter(2, [0.5, 2.0], btype="band", fs=FS)
    so = signal.filtfilt(b, a, x, axis=-1)
    b2, a2 = signal.butter(4, [11.0, 16.0], btype="band", fs=FS)
    sp = signal.filtfilt(b2, a2, x, axis=-1)
    env = np.abs(signal.hilbert(sp, axis=-1))
    k = int(0.5 * FS)
    env = signal.lfilter(np.ones(k) / k, 1, env, axis=-1)
    feats = []
    seg = int(1.0 * FS)
    nseg = T // seg
    s2 = so[..., :nseg * seg].reshape(N, C, nseg, seg)
    ptp = s2.max(-1) - s2.min(-1)
    feats.append((ptp > 75).mean(-1))
    feats.append(np.log(np.median(ptp, -1) + 1e-6))
    feats.append(np.log(ptp.max(-1) + 1e-6))
    med = np.median(env, -1, keepdims=True) + 1e-9
    feats.append(np.log((env.max(-1) + 1e-9) / med[..., 0]))  # W6: +1e-9 so a zeroed channel stays finite
    feats.append((env > 2 * med).mean(-1))
    f, p = signal.welch(x, fs=FS, nperseg=int(2 * FS), axis=-1)

    def bp(lo, hi):
        m = (f >= lo) & (f < hi)
        return p[..., m].sum(-1) + 1e-20
    feats.append(np.log(bp(1, 4) / bp(13, 30)))
    feats.append(np.log(bp(4, 8) / bp(8, 13)))
    feats.append(np.log(bp(0.5, 1) + 1e-20))
    return np.nan_to_num(np.stack(feats, -1)).astype(np.float32)


def hand_sleep(x, ch_names):
    pc = per_channel(x)
    se = sleep_expert(x)
    coh, cn = coherence(x, ch_names)
    names = ([f"{c}_{n}" for c in ch_names for n in PER_CH] + [f"{c}_{n}" for c in ch_names for n in SE_NAMES] + cn)
    F = np.concatenate([pc.reshape(len(x), -1), se.reshape(len(x), -1), coh], 1)
    return np.clip(np.nan_to_num(F, posinf=0, neginf=0), -1e6, 1e6).astype(np.float32), names


ROB_BANDS = {"sub1": (0.5, 1), **BANDS}


def hand_robust(x, ch_names):
    """Kill test K2: robust HAND. Per channel, 2-s sub-window band powers (Welch on each 2-s piece) are
    summarised by MEDIAN (log) and IQR (log ratio q75/q25) over the 15 pieces of the 30-s epoch, so a
    transient artefact or burst moves them far less than the mean-based Welch powers in HAND.
    Also median absolute deviation amplitude and median line length."""
    x = np.asarray(x, np.float64)
    N, C, T = x.shape
    L = int(2 * FS)
    k = T // L
    xs = x[..., :k * L].reshape(N, C, k, L)
    f, p = signal.periodogram(signal.detrend(xs, axis=-1), fs=FS, window="hann", axis=-1)
    feats, names = [], []
    for b, (lo, hi) in ROB_BANDS.items():
        m = (f >= lo) & (f < hi)
        bp = np.log(p[..., m].sum(-1) + 1e-20)  # N C k
        q25, q50, q75 = np.percentile(bp, [25, 50, 75], axis=-1)
        feats += [q50, q75 - q25]; names += [f"rmed_{b}", f"riqr_{b}"]
    tot = np.log(np.exp(np.stack([feats[i] for i in range(2, 2 * len(ROB_BANDS), 2)], -1)).sum(-1) + 1e-20)
    for i, b in enumerate(ROB_BANDS):
        if b != "sub1":
            feats.append(feats[2 * i] - tot); names.append(f"rrel_{b}")
    mad = np.median(np.abs(x - np.median(x, -1, keepdims=True)), -1)
    feats.append(np.log(mad + 1e-9)); names.append("rmad")
    ll = np.median(np.abs(np.diff(xs, axis=-1)).mean(-1), -1)
    feats.append(np.log(ll + 1e-9)); names.append("rlinelen_med")
    F = np.stack(feats, -1)  # N C nf
    return np.nan_to_num(F.reshape(N, -1)).astype(np.float32), [f"{c}_{n}" for c in ch_names for n in names]


def exg_features(x, names):
    f, p = signal.welch(x, fs=FS, nperseg=int(2 * FS), axis=-1)
    out, nm = [], []
    for i, c in enumerate(names):
        for lo, hi in [(0.3, 2), (2, 8), (8, 20), (20, 45), (45, 95)]:
            m = (f >= lo) & (f < hi)
            out.append(np.log(p[:, i, m].sum(-1) + 1e-20)); nm.append(f"{c}_pow{lo}-{hi}")
        out.append(np.log(x[:, i].var(-1) + 1e-20)); nm.append(f"{c}_logvar")
    return np.nan_to_num(np.stack(out, -1)).astype(np.float32), nm


def atomic_savez(path, **kw):
    tmp = path + ".tmp.npz"
    np.savez(tmp, **kw)
    os.replace(tmp, path)
