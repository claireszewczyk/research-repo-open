"""HAND features from a (3, 800) HH velocity window (1e-6 m/s), P at sample 500, 100 Hz.

Only samples P-5 s .. P+3 s are used (the window holds nothing later).
HAND_BASE (R3-12 HAND plus log peak displacement):
  log_tau_c, log_Pd, log_peakv, log_peakd3c, log_snr, log_dist, depth_km
HAND_RATIO (amplitude-ratio / spectral-shape features that could mimic robust scaling):
  log_bp_3_8__1_3, log_bp_8_20__3_8, log_bp_8_20__1_3   band-power ratios in P..P+3 s
  log_bsnr_1_3, log_bsnr_3_8, log_bsnr_8_20             band power P..P+3 s over pre-P (P-5..P-0.5 s)
  fc_vel, fc_disp                                       frequency-weighted mean frequency (0.5-25 Hz) of velocity and displacement PSD
  log_taup_max                                          max predominant period tau_p (Allen-Kanamori, alpha 0.99), P..P+3 s
  log_growth                                            log(peak|v| P+2..P+3 s / peak|v| P..P+1 s)
  log_peak_over_mad                                     log(peak|v| P..P+3 s / MAD of the 8-s Z window): what robust scaling sees
"""
import numpy as np
from scipy.signal import butter, sosfiltfilt, welch, lfilter

SF = 100.0
P0, P3 = 500, 800
SOS_HP = butter(4, 0.075, "highpass", fs=SF, output="sos")
BANDS = {"1_3": (1, 3), "3_8": (3, 8), "8_20": (8, 20)}
BASE_COLS = ["log_tau_c", "log_Pd", "log_peakv", "log_peakd3c", "log_snr", "log_dist", "depth_km"]
RATIO_COLS = ["log_bp_3_8__1_3", "log_bp_8_20__3_8", "log_bp_8_20__1_3",
              "log_bsnr_1_3", "log_bsnr_3_8", "log_bsnr_8_20",
              "fc_vel", "fc_disp", "log_taup_max", "log_growth", "log_peak_over_mad"]
EPS = 1e-30


def _disp(v):
    u = np.cumsum(v) / SF
    return sosfiltfilt(SOS_HP, u)


def _bp(f, p, lo, hi):
    return p[(f >= lo) & (f < hi)].sum() + EPS


def taup_max(v):
    """Allen & Kanamori recursive predominant period, alpha=0.99, started at P-5 s, max over P..P+3 s."""
    a = 0.99
    dx = np.diff(v, prepend=v[0]) * SF
    X = lfilter([1.0], [1.0, -a], v * v)
    D = lfilter([1.0], [1.0, -a], dx * dx)
    out = 2 * np.pi * np.sqrt(X / (D + EPS))
    return out[P0 + 10:P3].max()   # skip the first 0.1 s after P


def one(w, dist, snr, depth):
    v3 = w.astype(np.float64) * 1e-6
    v3 = v3 - v3[:, :P0].mean(1, keepdims=True)
    v = v3[2]
    u = _disp(v)
    vf = sosfiltfilt(SOS_HP, v)
    vs, us = vf[P0:P3], u[P0:P3]
    r = np.sum(vs ** 2) / (np.sum(us ** 2) + EPS)
    tau_c = 2 * np.pi / np.sqrt(r + EPS)
    pd_ = np.max(np.abs(us))
    pv = np.max(np.abs(v[P0:P3]))
    u3 = np.stack([_disp(c) for c in v3])
    pd3 = np.max(np.sqrt((u3[:, P0:P3] ** 2).sum(0)))
    base = [np.log10(tau_c), np.log10(pd_ + EPS), np.log10(pv + EPS), np.log10(pd3 + EPS),
            np.log10(snr), np.log10(max(dist, 0.5)), depth]
    f, p = welch(v[P0:P3], fs=SF, nperseg=128)
    fn, pn = welch(v[:P0 - 50], fs=SF, nperseg=128)
    bp = {k: _bp(f, p, *b) for k, b in BANDS.items()}
    bn = {k: _bp(fn, pn, *b) for k, b in BANDS.items()}
    m = (f >= 0.5) & (f <= 25)
    fc_v = np.sum(f[m] * p[m]) / (np.sum(p[m]) + EPS)
    fu, pu = welch(u[P0:P3], fs=SF, nperseg=128)
    mu = (fu >= 0.5) & (fu <= 25)
    fc_u = np.sum(fu[mu] * pu[mu]) / (np.sum(pu[mu]) + EPS)
    mad = np.median(np.abs(v - np.median(v))) + EPS
    ratio = [np.log10(bp["3_8"] / bp["1_3"]), np.log10(bp["8_20"] / bp["3_8"]), np.log10(bp["8_20"] / bp["1_3"]),
             np.log10(bp["1_3"] / bn["1_3"]), np.log10(bp["3_8"] / bn["3_8"]), np.log10(bp["8_20"] / bn["8_20"]),
             fc_v, fc_u, np.log10(taup_max(v)),
             np.log10((np.max(np.abs(v[P0 + 200:P3])) + EPS) / (np.max(np.abs(v[P0:P0 + 100])) + EPS)),
             np.log10(pv / mad)]
    return base, ratio


def hand(W, dist, snr, depth):
    B, R = [], []
    for w, d, s, z in zip(W, dist, snr, depth):
        b, r = one(w, float(d), float(s), float(z))
        B.append(b); R.append(r)
    return np.array(B, np.float64), np.array(R, np.float64)
