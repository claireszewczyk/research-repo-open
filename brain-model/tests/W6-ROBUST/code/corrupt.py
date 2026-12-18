"""W6 corruptions. All act on the continuous EEG array X (C, T) in volts at FS=200 Hz, for the WHOLE night,
BEFORE any arm's preprocessing (HAND filters + notch; UBM processor filter/notch/robust-scale/clamp).
Every arm therefore sees the same damaged raw signal. Seeds: crc32(lab/unit/condition).

Parameter sources (fixed before any real fit; see docs/preregistration.md):
 - additive noise SNR -5..10 dB and baseline wander SNR: typical EEG robustness benchmark ranges
   (e.g. -5 to 10 dB in EEG denoising benchmarks such as EEGdenoiseNet, Zhang et al. 2021).
 - EOG propagation to scalp ~0.4 frontal, ~0.15 central, ~0.05 occipital (Croft & Barry 2000 range 0.05-0.5);
   EMG contamination broad. Donor EOG/EMG from ANOTHER night of the same lab (never the target night,
   which would inject stage-correlated signal).
 - consumer/cheap hardware: 64-100 Hz sampling, 8-bit ADC (low-cost EEG devices).
 - line noise 50 Hz (both labs on 50 Hz grids), powers +10..-20 dB re EEG.
"""
import zlib

import numpy as np
from scipy import signal

FS = 200.0

TYPES = {
    "noise": ["pink_10", "pink_5", "pink_0", "pink_-5"],
    "dropout": ["drop_1", "drop_2", "drop_allbut1"],
    "swap": ["swap_1", "swap_2", "swap_all"],
    "hardware": ["hw_100", "hw_64", "hw_q8", "hw_64q8"],
    "line": ["line_10", "line_0", "line_-10", "line_-20"],
    "artefact": ["art_0.5", "art_1", "art_2", "art_4"],
    "wander": ["wander_10", "wander_5", "wander_0", "wander_-5"],
}
MAIN = ["clean"] + [c for v in TYPES.values() for c in v]
SECONDARY = (["white_0"] + [f"med:{c}" for c in ("clean", "pink_-5", "art_4", "line_-20")]
             + [f"car:{c}" for c in ("clean", "art_4", "wander_-5")])
ALL = MAIN + SECONDARY
TYPE_OF = {c: t for t, v in TYPES.items() for c in v}


def rng_for(lab, unit, cond):
    return np.random.default_rng(zlib.crc32(f"{lab}/{unit}/{cond}".encode()))


def _sigpow(X):
    """per-channel signal power after 0.3 Hz high-pass (the band every arm keeps)."""
    b, a = signal.butter(2, 0.3, btype="high", fs=FS)
    return signal.filtfilt(b, a, X, axis=-1).var(-1) + 1e-30


def _scale_to_snr(N, P, snr_db):
    return N * np.sqrt(P / (N.var(-1) + 1e-30) / 10 ** (snr_db / 10))[:, None]


def pink(shape, rng):
    C, T = shape
    W = np.fft.rfft(rng.standard_normal((C, T)), axis=-1)
    f = np.fft.rfftfreq(T, 1 / FS)
    f[0] = f[1]
    return np.fft.irfft(W / np.sqrt(f), n=T, axis=-1)


def band_noise(shape, rng, lo, hi):
    b, a = signal.butter(2, [lo, hi], btype="band", fs=FS)
    return signal.filtfilt(b, a, rng.standard_normal(shape), axis=-1)


def apply(X, cond, ch_names, lab, unit, donor=None):
    """X (C,T) volts -> damaged copy. donor: dict(eog=(T',), emg=(T',)) volts from another night."""
    if ":" in cond:  # robust trick applied AFTER the damage
        trick, base = cond.split(":")
        Y = apply(X, base, ch_names, lab, unit, donor)
        if trick == "med":
            return signal.medfilt(Y, kernel_size=(1, 5))
        if trick == "car":
            return Y - Y.mean(0, keepdims=True)
        raise ValueError(trick)
    rng = rng_for(lab, unit, cond)
    X = np.array(X, np.float64, copy=True)
    C, T = X.shape
    if cond == "clean":
        return X
    kind, lvl = cond.split("_", 1)
    if kind in ("pink", "white"):
        N = pink(X.shape, rng) if kind == "pink" else rng.standard_normal(X.shape)
        return X + _scale_to_snr(N, _sigpow(X), float(lvl))
    if kind == "wander":
        Nc = band_noise((1, T), rng, 0.5, 2.0); Nc /= Nc.std()
        Ni = band_noise((C, T), rng, 0.5, 2.0); Ni /= Ni.std(-1, keepdims=True)
        N = np.sqrt(0.7) * np.repeat(Nc, C, 0) + np.sqrt(0.3) * Ni
        return X + _scale_to_snr(N, _sigpow(X), float(lvl))
    if kind == "line":
        t = np.arange(T) / FS
        am = 1 + 0.3 * np.sin(2 * np.pi * 0.01 * t + rng.uniform(0, 2 * np.pi))
        N = np.stack([am * np.sin(2 * np.pi * 50.0 * t + rng.uniform(0, 2 * np.pi)) for _ in range(C)])
        return X + _scale_to_snr(N, _sigpow(X), float(lvl))
    if kind == "drop":
        k = {"1": 1, "2": 2, "allbut1": C - 1}[lvl]
        X[rng.choice(C, size=k, replace=False)] = 0.0
        return X
    if kind == "swap":
        idx = {c: i for i, c in enumerate(ch_names)}
        perm = np.arange(C)
        homol = [(a, b) for a, b in (("F3", "F4"), ("C3", "C4"), ("O1", "O2")) if a in idx and b in idx]
        if lvl == "1":  # one homologous left/right pair swapped (a mis-plugged pair)
            a, b = homol[rng.integers(len(homol))]
            perm[[idx[a], idx[b]]] = perm[[idx[b], idx[a]]]
        elif lvl == "2":  # two front/back swaps (frontal <-> occipital or central), same hemisphere where possible
            pairs = [(a, b) for a in ch_names for b in ch_names if a[0] == "F" and b[0] in "OC" and a[-1:] == b[-1:]]
            if len(pairs) < 2:
                pairs = [(a, b) for a in ch_names for b in ch_names if a < b]
            used = set()
            for j in rng.permutation(len(pairs)):
                a, b = pairs[j]
                if a in used or b in used:
                    continue
                perm[[idx[a], idx[b]]] = perm[[idx[b], idx[a]]]; used |= {a, b}
                if len(used) >= 4:
                    break
        else:  # every channel on a wrong position (random derangement)
            while True:
                perm = rng.permutation(C)
                if (perm != np.arange(C)).all():
                    break
        return X[perm]
    if kind == "hw":
        if "64" in lvl or "100" in lvl:
            fs2 = 64 if "64" in lvl else 100
            from math import gcd
            g = gcd(int(FS), fs2)
            lo = signal.resample_poly(X, fs2 // g, int(FS) // g, axis=-1)
            X = signal.resample_poly(lo, int(FS) // g, fs2 // g, axis=-1)[:, :T]
            if X.shape[1] < T:
                X = np.pad(X, ((0, 0), (0, T - X.shape[1])))
        if "q8" in lvl:  # 8-bit ADC, saturating, range = 1.5 x 99.9th pct |x| per channel
            rngv = 1.5 * np.percentile(np.abs(X), 99.9, axis=-1, keepdims=True) + 1e-12
            step = 2 * rngv / 256
            X = np.clip(np.round(X / step) * step, -rngv, rngv - step)
        return X
    if kind == "art":
        g = float(lvl)
        eog, emg = donor["eog"], donor["emg"]
        reps = int(np.ceil(T / len(eog)))
        off = int(rng.integers(len(eog)))
        eog = np.roll(np.tile(eog, reps), -off)[:T]
        emg = np.roll(np.tile(emg, reps), -off)[:T]
        prop = np.array([{"F": 0.4, "C": 0.15, "O": 0.05}.get(c[0], 0.15) for c in ch_names])
        return X + g * (prop[:, None] * eog[None] + 0.3 * emg[None])
    raise ValueError(cond)
