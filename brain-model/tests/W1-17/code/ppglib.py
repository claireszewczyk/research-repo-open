"""Signal processing for idea #17 (PPG -> breathing rate). Implements docs/preregistration.md sections 2-3 and K2/K3."""
import gzip
import json

import numpy as np
from scipy import interpolate, signal, stats

FS = 40.0          # common rate (prereg section 2)
SEG = 32.0         # segment length, s
STEP = 16.0        # segment step, s
LO, HI = 0.1, 0.75  # breathing band, Hz
BINS = np.round(np.arange(0.1, 0.7001, 0.025), 4)  # 25 edges -> 24 bins


def sos(lo, hi, fs, order=2):
    if lo is None:
        return signal.butter(order, hi, "lowpass", fs=fs, output="sos")
    if hi is None:
        return signal.butter(order, lo, "highpass", fs=fs, output="sos")
    return signal.butter(order, [lo, hi], "bandpass", fs=fs, output="sos")


def filt(x, lo, hi, fs=FS, order=2):
    return signal.sosfiltfilt(sos(lo, hi, fs, order), x)


# ---------------------------------------------------------------- loading
def load_physio(tsv_gz, json_path, ppg_col="cardiac", resp_col="respiratory"):
    """Return (ppg40, belt40, info). Sampling rate and column names read from the sidecar."""
    meta = json.load(open(json_path))
    cols = meta["Columns"]
    fs = float(meta["SamplingFrequency"])
    with gzip.open(tsv_gz, "rt") as f:
        d = np.loadtxt(f, dtype=np.float64, ndmin=2)
    ppg = d[:, cols.index(ppg_col)]
    belt = d[:, cols.index(resp_col)]
    from fractions import Fraction
    fr = Fraction(FS / fs).limit_denominator(1000)
    if fr != 1:
        ppg = signal.resample_poly(ppg - ppg.mean(), fr.numerator, fr.denominator)
        belt = signal.resample_poly(belt - belt.mean(), fr.numerator, fr.denominator)
    return ppg, belt, {"fs_orig": fs, "n_orig": int(d.shape[0])}


def fix_polarity(ppg):
    """Prereg: flip if skewness of the 0.5-8 Hz PPG is negative."""
    s = stats.skew(filt(ppg, 0.5, 8.0))
    return (ppg if s >= 0 else -ppg), float(s)


# ---------------------------------------------------------------- beats
def detect_beats(ppg, fs=FS):
    """Systolic peaks on 0.5-8 Hz PPG, troughs = minimum between consecutive peaks. Returns sample indices."""
    b = filt(ppg, 0.5, 8.0, fs)
    # Deviation D1 (dry run): minimum spacing = 0.6 x the dominant heart period (Welch peak 0.6-3 Hz), never < 0.33 s
    f, p = signal.welch(b, fs=fs, nperseg=min(len(b), int(16 * fs)))
    m = (f >= 0.6) & (f <= 3.0)
    period = 1.0 / f[m][np.argmax(p[m])]
    dist = max(0.33, 0.6 * period)
    pk, _ = signal.find_peaks(b, distance=int(dist * fs), prominence=0.3 * np.std(b))
    tr = np.array([a + np.argmin(b[a:c]) for a, c in zip(pk[:-1], pk[1:])], dtype=int)
    return pk, tr, b


def refine_peak_times(x, idx, fs=FS):
    """Parabolic interpolation of peak positions (seconds)."""
    t = idx.astype(float)
    ok = (idx > 0) & (idx < len(x) - 1)
    a, b0, c = x[idx[ok] - 1], x[idx[ok]], x[idx[ok] + 1]
    den = a - 2 * b0 + c
    off = np.where(np.abs(den) > 1e-12, 0.5 * (a - c) / den, 0.0)
    t[ok] += np.clip(off, -0.5, 0.5)
    return t / fs


# ---------------------------------------------------------------- reference
def count_rate(x, fs, t0=0.0):
    """Peak-count breathing rate on an already band-passed series. Returns (rr, n, cv)."""
    if np.std(x) == 0:
        return np.nan, 0, np.nan
    pk, _ = signal.find_peaks(x, distance=max(1, int(1.5 * fs)), prominence=0.5 * np.std(x))
    if len(pk) < 3:
        return np.nan, len(pk), np.nan
    tt = pk / fs
    iv = np.diff(tt)
    return 60.0 * (len(pk) - 1) / (tt[-1] - tt[0]), len(pk), float(iv.std() / iv.mean())


def spectral_rate(x, fs):
    if np.std(x) == 0:
        return np.nan
    nfft = int(max(len(x), fs / 0.01))
    f, p = signal.periodogram(signal.detrend(x) * np.hanning(len(x)), fs=fs, nfft=nfft)
    m = (f >= LO) & (f <= HI)
    return 60.0 * f[m][np.argmax(p[m])]


def segments(n_samples, fs=FS):
    L = int(SEG * fs)
    starts = np.arange(0, n_samples - L + 1, int(STEP * fs))
    return starts, L


def reference(belt, fs=FS):
    """Per-segment count RR, spectral RR, kept flag, strict flag (prereg section 2, K5)."""
    bb = filt(belt, LO, HI, fs)
    starts, L = segments(len(belt), fs)
    out = []
    for s in starts:
        x = bb[s:s + L]
        rr, n, cv = count_rate(x, fs)
        sp = spectral_rate(x, fs)
        keep = (n >= 3) and np.isfinite(rr) and (cv <= 0.5) and np.isfinite(sp) and abs(rr - sp) <= 3 and 4 <= rr <= 45
        strict = keep and abs(rr - sp) <= 1.5
        out.append((rr, sp, keep, strict))
    a = np.array(out, dtype=float).reshape(-1, 4)
    return starts, a[:, 0], a[:, 1], a[:, 2].astype(bool), a[:, 3].astype(bool)


def ppg_quality(pk, ppg_seg_sd, s, L, fs=FS):
    p = pk[(pk >= s) & (pk < s + L)]
    if ppg_seg_sd == 0 or len(p) < 10:
        return False
    iv = np.diff(p) / fs
    hr = 60.0 / np.median(iv)
    if not (35 <= hr <= 150):
        return False
    return np.mean(np.abs(iv - np.median(iv)) > 0.3 * np.median(iv)) <= 0.2


# ---------------------------------------------------------------- HAND
def _mod_series_feats(t, v, t0, t1):
    """Interpolate a beat-sampled series to 4 Hz, return [spectral RR, 24 PSD bins, count RR]."""
    nanv = [np.nan] * (1 + 24 + 1)
    if len(t) < 6 or np.std(v) == 0:
        return nanv
    tt = np.arange(t[0], t[-1], 0.25)
    if len(tt) < 20:
        return nanv
    y = signal.detrend(interpolate.CubicSpline(t, v)(tt))
    nfft = 400
    f, p = signal.periodogram(y * np.hanning(len(y)), fs=4.0, nfft=nfft)
    m = (f >= LO) & (f <= HI)
    sp = 60.0 * f[m][np.argmax(p[m])]
    tot = p[m].sum() + 1e-20
    bins = [p[(f >= BINS[i]) & (f < BINS[i + 1])].sum() / tot for i in range(24)]
    try:
        yb = filt(y, LO, HI, 4.0)
        cr = count_rate(yb, 4.0)[0]
    except ValueError:
        cr = np.nan
    return [sp] + bins + [cr]


def hand_ppg(ppg, pk, tr, s, L, fs=FS):
    """Strong HAND features for one segment (prereg section 3), excluding the generic 9 (added later)."""
    lf = filt(ppg, 0.05, 8.0, fs)  # keeps baseline (RIIV) modulation
    sel = np.where((pk >= s) & (pk < s + L))[0]
    sel = sel[sel >= 1]  # need a preceding trough: trough j sits between peak j and j+1
    tpk = pk[sel] / fs
    pv = lf[pk[sel]]
    trv = lf[tr[sel - 1]]
    riiv, riav = trv, pv - trv
    ibi = np.diff(tpk)
    f_riiv = _mod_series_feats(tpk, riiv, s / fs, (s + L) / fs)
    f_riav = _mod_series_feats(tpk, riav, s / fs, (s + L) / fs)
    f_rifv = _mod_series_feats(tpk[1:], ibi, s / fs, (s + L) / fs) if len(ibi) else [np.nan] * 26
    sps = np.array([f_riiv[0], f_riav[0], f_rifv[0]])
    fusion = np.nanmean(sps) if np.isfinite(sps).any() else np.nan
    fusion_sd = np.nanstd(sps) if np.isfinite(sps).sum() > 1 else np.nan
    x = lf[s:s + L]
    f, p = signal.periodogram(signal.detrend(x) * np.hanning(len(x)), fs=fs, nfft=int(fs / 0.01))
    m = (f >= LO) & (f <= HI)
    tot = p[m].sum() + 1e-20
    raw_bins = [p[(f >= BINS[i]) & (f < BINS[i + 1])].sum() / tot for i in range(24)]
    if len(ibi) > 2:
        hr = 60.0 / np.median(ibi)
        sdnn = np.std(ibi) * 1000
        rmssd = np.sqrt(np.mean(np.diff(ibi) ** 2)) * 1000
    else:
        hr = sdnn = rmssd = np.nan
    amp = np.log(np.mean(np.abs(riav)) + 1e-9) if len(riav) else np.nan
    ampcv = np.std(riav) / (np.mean(np.abs(riav)) + 1e-9) if len(riav) else np.nan
    feats = f_riiv + f_riav + f_rifv + [fusion, fusion_sd] + raw_bins + [hr, sdnn, rmssd, amp, ampcv]
    hrtwin = [hr, sdnn, rmssd, amp]
    return np.array(feats, float), np.array(hrtwin, float), float(fusion)


# ---------------------------------------------------------------- surrogates
def surrogate_beat_shuffle(ppg, tr, fs=FS, block=16.0, seed=0):
    """K2: cut into trough-to-trough beats, shuffle beat order within consecutive 16-s blocks."""
    rng = np.random.default_rng(seed)
    if len(tr) < 3:
        return ppg.copy()
    pieces_head, pieces_tail = ppg[:tr[0]], ppg[tr[-1]:]
    beats = [ppg[a:b] for a, b in zip(tr[:-1], tr[1:])]
    blk = (tr[:-1] / fs // block).astype(int)
    out = [pieces_head]
    for k in np.unique(blk):
        ii = np.where(blk == k)[0]
        for j in rng.permutation(ii):
            out.append(beats[j])
    out.append(pieces_tail)
    y = np.concatenate(out)
    assert len(y) == len(ppg)
    return y


def surrogate_template(ppg, pk, fs=FS, width=0.25, noise=0.01, seed=0):
    """K3: fixed Hann pulse (0.25 s wide, unit height, flat baseline) at each refined systolic peak time."""
    b = filt(ppg, 0.5, 8.0, fs)
    tp = refine_peak_times(b, pk, fs)
    t = np.arange(len(ppg)) / fs
    y = np.zeros(len(ppg))
    h = width / 2
    for ti in tp:
        i0, i1 = max(0, int((ti - h) * fs) - 1), min(len(y), int((ti + h) * fs) + 2)
        d = t[i0:i1] - ti
        y[i0:i1] += np.where(np.abs(d) < h, 0.5 * (1 + np.cos(np.pi * d / h)), 0.0)
    y += noise * np.random.default_rng(seed).standard_normal(len(y))
    return y
