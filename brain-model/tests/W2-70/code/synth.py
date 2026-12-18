"""Synthetic signals + surrogates, all as processor-output single-channel windows.
-> DATA_DIR/data/work/synth.npz with x_orig (N,1600) and per-window controls, plus meta."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib  # noqa: E402

SEEDS = 20
LEVELS = [1, 2, 3, 4]
FLOW_HZ = {1: 2.0, 2: 4.0, 3: 8.0, 4: 16.0}
MAP_RATE = {1: 25, 2: 50, 3: 100, 4: 200}
NS = 12800  # 64 s at 200 Hz
SIGNALS = ["lorenz", "rossler", "logistic", "pi", "prng", "pink"]
DRY = os.environ.get("DRY") == "1"


def rk4(f, x0, dt, n):
    out = np.empty((n, 3))
    x = np.array(x0, float)
    for i in range(n):
        k1 = f(x); k2 = f(x + dt / 2 * k1); k3 = f(x + dt / 2 * k2); k4 = f(x + dt * k3)
        x = x + dt / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
        out[i] = x
    return out[:, 0]


def rk4_full(f, x0, dt, n):
    out = np.empty((n, 3))
    x = np.array(x0, float)
    for i in range(n):
        k1 = f(x); k2 = f(x + dt / 2 * k1); k3 = f(x + dt / 2 * k2); k4 = f(x + dt * k3)
        x = x + dt / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
        out[i] = x
    return out


def lorenz_f(x):
    return np.array([10 * (x[1] - x[0]), x[0] * (28 - x[2]) - x[1], x[0] * x[1] - 8 / 3 * x[2]])


def rossler_f(x):
    return np.array([-x[1] - x[2], x[0] + 0.2 * x[1], 0.2 + x[2] * (x[0] - 5.7)])


FLOWS = {"lorenz": (lorenz_f, 0.005), "rossler": (rossler_f, 0.02)}


def flow_peak(name):
    """Spectral peak of the x component in cycles per model time unit (long reference run)."""
    f, dt = FLOWS[name]
    # Lorenz: x's spectral maximum is the slow lobe switching, so the time scale is set by the rotation
    # frequency (spectral peak of z). Rossler: peak of x. (Logged in docs/deviations.md.)
    from scipy import signal
    traj = rk4_full(f, [1.0, 1.0, 1.0], dt, 400000)[50000:]
    x = traj[:, 2] if name == "lorenz" else traj[:, 0]
    fr, p = signal.welch(x - x.mean(), fs=1 / dt, nperseg=2 ** 15)
    m = fr > 0.05
    return float(fr[m][np.argmax(p[m])])


def flow_series(name, f0, rng):
    f, dt = FLOWS[name]
    peak = PEAKS[name]
    tunits_per_s = f0 / peak            # model time units per second
    T = NS / lib.FS * tunits_per_s      # model time needed
    n = int(np.ceil(T / dt)) + 2
    x0 = rng.normal(0, 1, 3) + (np.array([1, 1, 20]) if name == "lorenz" else np.array([1, 1, 0]))
    x = rk4(f, trans_last(f, x0, dt), dt, n)
    tm = np.arange(n) * dt
    ts = np.arange(NS) / lib.FS * tunits_per_s
    return np.interp(ts, tm, x)


def trans_last(f, x0, dt):
    x = np.array(x0, float)
    for _ in range(int(50 / dt)):
        k1 = f(x); k2 = f(x + dt / 2 * k1); k3 = f(x + dt / 2 * k2); k4 = f(x + dt * k3)
        x = x + dt / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
    return x


def upsample(seq, rate):
    """Iterate sequence at `rate` values/s -> 200 Hz by linear interpolation."""
    n_it = int(np.ceil(NS / lib.FS * rate)) + 1
    seq = seq[:n_it]
    t_it = np.arange(n_it) / rate
    return np.interp(np.arange(NS) / lib.FS, t_it, seq)


def logistic(n, rng, r=3.9):
    x = np.empty(n + 1000)
    x[0] = rng.uniform(0.1, 0.9)
    for i in range(1, len(x)):
        x[i] = r * x[i - 1] * (1 - x[i - 1])
    return x[1000:]


def pi_digits(n):
    cache = f"{lib.WORK}/pi_digits_{n}.npy"
    if os.path.exists(cache):
        return np.load(cache)
    import mpmath
    sys.set_int_max_str_digits(0)
    mpmath.mp.dps = n + 20
    s = mpmath.nstr(mpmath.pi, n + 10, strip_zeros=False).replace(".", "")[:n]
    d = np.array([int(c) for c in s], np.int8)
    np.save(cache, d)
    return d


PEAKS = {}


def main():
    global PEAKS
    PEAKS = {k: flow_peak(k) for k in FLOWS}
    print("flow peaks (cycles/time unit)", PEAKS, flush=True)
    seeds = 2 if DRY else SEEDS
    need_pi = seeds * sum(int(NS / lib.FS * MAP_RATE[lv]) + 2 for lv in LEVELS)
    PI = pi_digits(need_pi)
    pi_pos = 0
    recs, meta = [], []
    for lv in LEVELS:
        for sig in SIGNALS:
            for s in range(seeds):
                rng = np.random.default_rng([lv, SIGNALS.index(sig), s, 70])
                if sig in FLOWS:
                    x = flow_series(sig, FLOW_HZ[lv], rng)
                elif sig == "logistic":
                    x = upsample(logistic(int(NS / lib.FS * MAP_RATE[lv]) + 2, rng), MAP_RATE[lv])
                elif sig == "pi":
                    n = int(NS / lib.FS * MAP_RATE[lv]) + 2
                    x = upsample(PI[pi_pos:pi_pos + n].astype(float), MAP_RATE[lv]); pi_pos += n
                elif sig == "prng":
                    n = int(NS / lib.FS * MAP_RATE[lv]) + 2
                    x = upsample(rng.integers(0, 10, n).astype(float), MAP_RATE[lv])
                else:
                    x = lib.powerlaw_noise(NS, -1.0, rng)
                recs.append(x)
                meta.append((sig, lv, s))
        # periodic reference (exploratory)
        for s in range(seeds):
            rng = np.random.default_rng([lv, 99, s, 70])
            t = np.arange(NS) / lib.FS
            ph = rng.uniform(0, 2 * np.pi, 2)
            recs.append(np.sin(2 * np.pi * FLOW_HZ[lv] * t + ph[0]) + 0.3 * np.sin(4 * np.pi * FLOW_HZ[lv] * t + ph[1])
                        + 0.05 * rng.standard_normal(NS))
            meta.append(("periodic", lv, s))
    # processor, one recording at a time (per-recording scaling as for real runs)
    starts = np.arange(8) * 8.0
    X, M = [], []
    for i, (x, m) in enumerate(zip(recs, meta)):
        raw = lib.make_raw((x - x.mean())[None] * 1e-5 / (x.std() + 1e-12), ["T7"])
        xi = lib.preprocess(raw, starts)[:, 0]  # (8, 1600)
        X.append(xi)
        M += [(m[0], m[1], m[2], w) for w in range(8)]
        if i % 100 == 0:
            print("processed", i, len(recs), flush=True)
    X = np.concatenate(X)
    sig = np.array([m[0] for m in M]); lv = np.array([m[1] for m in M]); seed = np.array([m[2] for m in M])
    win = np.array([m[3] for m in M])
    rng = np.random.default_rng(7070)
    iaaft = lib.iaaft(X, rng)
    ft = lib.ft_surrogate(X, rng)
    shuf = lib.shuffle_surrogate(X, rng)
    slope, _ = lib.fooof_slope(X)
    # note: fooof_slope returns d log10 P / d log10 f, so PSD ∝ f^slope; powerlaw_noise takes the PSD exponent
    slopenoise = np.stack([lib.powerlaw_noise(1600, b, rng) for b in slope])
    slopenoise = (slopenoise - slopenoise.mean(1, keepdims=True)) / (slopenoise.std(1, keepdims=True) + 1e-12)
    slopenoise = slopenoise * X.std(1, keepdims=True) + X.mean(1, keepdims=True)
    rev = X[:, ::-1].copy()
    out = f"{lib.WORK}/synth{'_dry' if DRY else ''}.npz"
    lib.atomic_savez(out, orig=X, iaaft=iaaft, ft=ft, shuf=shuf, slopenoise=slopenoise.astype(np.float32),
                     rev=rev, sig=sig, level=lv, seed=seed, win=win, slope=slope, peaks=np.array([PEAKS["lorenz"], PEAKS["rossler"]]))
    print("saved", out, X.shape, flush=True)


if __name__ == "__main__":
    main()
