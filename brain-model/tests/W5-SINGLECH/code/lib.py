"""Shared machinery for W5 single-channel sleep.
UBM processor/encoder wrappers, PERM (every parameter tensor's entries permuted, torch.Generator seed 7), cut(),
hand_signal() and the per-channel HAND block are copied UNCHANGED from W4 UBMz sleep confirmation lib.py
(itself from W4 label efficiency / CHECK home-turf / CHECK readout). New here: sleep-specific single-channel
features (spindle / slow-wave density, permutation entropy, band ratios) in sleep_extra(). Only paths changed."""
import copy, logging, math, os, warnings
import numpy as np
from scipy import signal, stats
warnings.filterwarnings("ignore")
logging.getLogger("neuralset").setLevel(logging.ERROR)
os.environ.setdefault("LOGURU_LEVEL", "ERROR")

DATA = "DATA_DIR/data"
WORK = os.environ.get("W5_WORK", f"{DATA}/work_w5sc")
FS = 200.0
PERM_SEED = 7
os.makedirs(WORK, exist_ok=True)

BANDS = {"delta": (1, 4), "theta": (4, 8), "alpha": (8, 13), "sigma": (11, 16), "beta": (13, 30), "gamma": (30, 45)}

_PROC, _ENC = {}, {}


# ---------------- UBM (W4, unchanged) ----------------
def processor(size="small"):
    if size not in _PROC:
        import universal_brain as ub
        _PROC[size] = ub.load_processor(size, device="eeg")
    return _PROC[size]


def encoder(size="small", perm=None):
    import torch, universal_brain as ub
    torch.set_num_threads(int(os.environ.get("NTHREADS", "4")))
    if (size, None) not in _ENC:
        _ENC[(size, None)] = ub.load_encoder(size, device="eeg", progress=False).eval()
    if (size, perm) not in _ENC:
        e = copy.deepcopy(_ENC[(size, None)]); g = torch.Generator().manual_seed(perm)
        with torch.no_grad():  # PERM: every parameter tensor's entries randomly permuted (round 1 recipe)
            for p in e.parameters():
                flat = p.data.view(-1); p.data.copy_(flat[torch.randperm(flat.numel(), generator=g)].view_as(p))
        _ENC[(size, perm)] = e.eval()
    return _ENC[(size, perm)]


def ubm_inputs(raw, starts, duration, size="small"):
    out = processor(size)(raw, starts=[float(s) for s in starts], duration=duration)
    return out["x"].numpy().astype(np.float32), out["channel_positions"][0].numpy().astype(np.float32)


def embed(x, pos, size="small", perm=None, batch=32):
    """x (N, C, T) processor windows, pos (C, 3) -> (N, D) mean over all tokens."""
    import torch
    enc = encoder(size, perm)
    out = []
    with torch.no_grad():
        for i in range(0, len(x), batch):
            xb = torch.tensor(np.asarray(x[i:i + batch], np.float32))
            pb = torch.tensor(np.broadcast_to(pos, (len(xb),) + pos.shape).copy())
            out.append(enc(x=xb, channel_positions=pb).mean(1).float().numpy())
    return np.concatenate(out)


# ---------------- HAND ----------------
def hand_signal(raw):
    r = raw.copy().load_data()
    r.filter(0.5, None, verbose=False, picks="all")
    r.notch_filter([50.0, 60.0], verbose=False, picks="all") if r.info["sfreq"] > 125 else None
    r.resample(FS, verbose=False)
    return r.get_data(picks="all") * 1e6


def cut(sig, starts, duration):
    n = int(round(duration * FS))
    idx = [int(round(s * FS)) for s in starts]
    return np.stack([sig[:, i:i + n] for i in idx])


PER_CH = ([f"logpow_{b}" for b in BANDS] + [f"rel_{b}" for b in BANDS]
          + ["slope", "offset", "hj_act", "hj_mob", "hj_comp", "log_linelen", "spec_ent", "sef90", "paf",
             "skew", "kurt"])


def per_channel(x):  # W4 / CHECK home-turf, unchanged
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


# ---------------- new: sleep-specific single-channel features ----------------
EXTRA = ["r_delta_beta", "r_theta_alpha", "r_sigma_rest", "r_delta_theta", "r_alpha_delta", "sef50", "sef95",
         "spindle_density", "spindle_dur", "sw_density", "sw_ptp", "kc_count", "permen3", "permen5",
         "zcr", "env_cv_sigma", "logpow_lowdelta", "rel_lowdelta"]


def _bp(x, lo, hi, order=4):
    sos = signal.butter(order, [lo, hi], btype="band", fs=FS, output="sos")
    return signal.sosfiltfilt(sos, x, axis=-1)


def _permen(x, m, tau=1, step=1):
    """normalised permutation entropy of order m along the last axis (x: (N, T))."""
    N, T = x.shape
    idx = np.arange(0, T - (m - 1) * tau, step)
    emb = np.stack([x[:, idx + k * tau] for k in range(m)], -1)          # (N, L, m)
    pat = np.argsort(emb, -1)
    code = (pat * (m ** np.arange(m))).sum(-1)
    out = np.empty(N)
    for i in range(N):
        _, c = np.unique(code[i], return_counts=True); p = c / c.sum()
        out[i] = -(p * np.log(p)).sum() / np.log(float(math.factorial(m)))
    return out


def _events(mask, min_len, max_len):
    """count runs of True in each row with min_len <= length <= max_len; returns (count, mean length in samples)."""
    N, T = mask.shape
    cnt, mlen = np.zeros(N), np.zeros(N)
    d = np.diff(np.concatenate([np.zeros((N, 1), bool), mask, np.zeros((N, 1), bool)], 1).astype(np.int8), axis=1)
    for i in range(N):
        s, e = np.where(d[i] == 1)[0], np.where(d[i] == -1)[0]
        L = e - s; ok = (L >= min_len) & (L <= max_len)
        cnt[i] = ok.sum(); mlen[i] = L[ok].mean() if ok.any() else 0.0
    return cnt, mlen


def sleep_extra(x):
    """x (N, C, T) at FS -> (N, C, len(EXTRA)). Fixed, label-free thresholds (relative to each window's own RMS),
    so no statistic is learned from data."""
    import math
    x = np.asarray(x, np.float64)
    N, C, T = x.shape
    sec = T / FS
    f, p = signal.welch(x, fs=FS, nperseg=min(int(2 * FS), T), axis=-1)
    df = f[1] - f[0]
    def bp(lo, hi):
        m = (f >= lo) & (f < hi); return p[..., m].sum(-1) * df + 1e-20
    de, th, al, si, be = bp(1, 4), bp(4, 8), bp(8, 13), bp(11, 16), bp(16, 30)
    ld, tot = bp(0.5, 2), bp(0.5, 45)
    tm = (f >= 0.5) & (f <= 45); pn = p[..., tm] / (p[..., tm].sum(-1, keepdims=True) + 1e-20); cum = np.cumsum(pn, -1)
    fsel = f[tm]
    sef = lambda q: fsel[np.minimum((cum < q).sum(-1), len(fsel) - 1)]
    out = [np.log(de / be), np.log(th / al), np.log(si / (tot - si)), np.log(de / th), np.log(al / de), sef(0.5), sef(0.95)]
    flat = x.reshape(N * C, T)
    # spindles: 11-16 Hz envelope above 2.5x its median... fixed relative rule, 0.5-3 s (Ferrarelli-style, simplified)
    sg = _bp(flat, 11, 16); env = np.abs(signal.hilbert(sg, axis=-1))
    env_s = signal.convolve(env, np.ones((1, int(0.1 * FS))) / int(0.1 * FS), mode="same")
    thr = 2.5 * np.median(env_s, -1, keepdims=True) + 1e-12
    # relative-to-broadband guard: sigma envelope must also exceed 1/3 of the broadband rms
    rms = flat.std(-1, keepdims=True) + 1e-12
    sp_c, sp_l = _events((env_s > thr) & (env_s > rms / 3), int(0.5 * FS), int(3 * FS))
    # slow waves: 0.5-2 Hz, negative half-wave 0.25-1 s, trough below -max(40 uV-equivalent rel., 1.5 rms)
    sw = _bp(flat, 0.5, 2.0, order=2); neg = sw < 0
    trough_thr = np.maximum(1.5 * sw.std(-1, keepdims=True), 1e-12)
    sw_c, _ = _events(neg & (sw < -trough_thr), int(0.05 * FS), int(1.0 * FS))
    ptp = np.log(np.ptp(sw, -1) + 1e-12)
    # K-complex proxy: large biphasic 0.5-2 Hz deflection: trough < -3 rms of broadband followed within 1 s by peak
    kc_c, _ = _events(sw < -3 * rms, int(0.1 * FS), int(1.0 * FS))
    pe3 = _permen(flat, 3, tau=1, step=2); pe5 = _permen(flat, 5, tau=2, step=4)
    zcr = (np.diff(np.sign(flat), axis=-1) != 0).sum(-1) / sec
    env_cv = env.std(-1) / (env.mean(-1) + 1e-12)
    out += [r.reshape(N, C) for r in (sp_c / sec * 60, sp_l / FS, sw_c / sec * 60, ptp, kc_c, pe3, pe5, zcr, env_cv)]
    out += [np.log(ld), np.log(ld / tot)]
    return np.nan_to_num(np.stack(out, -1)).astype(np.float32)


def hand_block(x):
    """single/multi-channel HAND = W4 per-channel block + sleep_extra, per channel, flattened (no coherence:
    it does not exist for one channel, and B/C conditions add it separately)."""
    return np.concatenate([per_channel(x), sleep_extra(x)], -1).reshape(len(x), -1)


def atomic_savez(path, **kw):
    tmp = path + ".tmp.npz"
    np.savez(tmp, **kw)
    os.replace(tmp, path)
