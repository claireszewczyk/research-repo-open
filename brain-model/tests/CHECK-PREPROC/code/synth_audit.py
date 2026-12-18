"""Part A: synthetic damage audit + Part C3 synthetic recorder leaks.
usage: synth_audit.py OUTDIR [--dry]
Writes OUTDIR/synth_damage.csv and OUTDIR/synth_leak.csv (and per-set caches in OUTDIR/cache)."""
import sys, os, json, time
import numpy as np, pandas as pd
from scipy import signal, stats
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, "DATA_DIR/past/orca/code")
import proc_lib as P

OUT = sys.argv[1]; DRY = "--dry" in sys.argv
N = 40 if DRY else 400
os.makedirs(f"{OUT}/cache", exist_ok=True)
FS, T = 200.0, 1600
CH16 = ["T7", "C5", "C3", "C1", "Cz", "C2", "C4", "C6", "T8", "TP7", "CP5", "CP3", "CP1", "CPz", "CP2", "CP4"]
ALPHAS = 10.0 ** np.arange(-3, 5)


# ---------------------------------------------------------------- signals
def pink(rng, n):
    w = rng.standard_normal(n); F = np.fft.rfft(w); f = np.fft.rfftfreq(n); f[0] = f[1]
    x = np.fft.irfft(F / np.sqrt(f), n); return x / x.std()

def addnoise(rng, x, db=-20):
    return x + rng.standard_normal(x.shape) * x.std() * 10 ** (db / 20)

def r1(fam, th, rng):
    t = np.arange(T) / FS; ph = rng.uniform(0, 2 * np.pi)
    if fam == "F1_chirp_rate": x = np.sin(2 * np.pi * (2 * t + th * t ** 2 / 2) + ph)
    elif fam == "F2_AM_rate": x = (1 + 0.8 * np.sin(2 * np.pi * th * t + ph)) * np.sin(2 * np.pi * 10 * t + rng.uniform(0, 6.28))
    elif fam == "F3_FM_dev": x = np.sin(2 * np.pi * 20 * t + th * np.sin(2 * np.pi * 1 * t + ph) + rng.uniform(0, 6.28))
    elif fam == "F5_spike_rate":
        x = np.zeros(T); k = rng.poisson(th * T / FS); idx = rng.integers(0, T - 4, k)
        for i in idx: x[i:i + 4] += [1, 0.5, -0.8, -0.3]
        x = x + rng.standard_normal(T) * 0.1; return x * rng.uniform(0.5, 2)
    elif fam == "F6_step_tau":
        t0 = rng.uniform(1, 3); x = np.where(t > t0, 1 - np.exp(-(t - t0) / th), 0.0)
    elif fam == "F7_rhythm_amp": x = pink(rng, T) + th * np.sqrt(2) * np.sin(2 * np.pi * 8 * t + ph); return addnoise(rng, x) * np.exp(rng.uniform(np.log(.5), np.log(2)))
    elif fam == "F8_gain": return addnoise(rng, pink(rng, T)) * th
    x = addnoise(rng, x)
    return x * np.exp(rng.uniform(np.log(.5), np.log(2)))

R1 = {"F1_chirp_rate": (0.5, 5), "F2_AM_rate": (0.05, 2), "F3_FM_dev": (0.5, 8), "F5_spike_rate": (0.2, 5),
      "F6_step_tau": (0.1, 5), "F7_rhythm_amp": (0.05, 1), "F8_gain": (0.1, 10)}
LOGU = {"F8_gain", "F6_step_tau"}

def r2(fam, th, rng):
    import orca_common as oc
    sr = 16000; t = np.arange(int(2.1 * sr)) / sr; x = rng.standard_normal(len(t)) * 0.05
    if fam == "E1_tone_freq":
        on = rng.uniform(0.2, 1.4); m = (t > on) & (t < on + 0.5); x[m] += np.sin(2 * np.pi * th * t[m])
    elif fam == "E2_AM_rate": x += (1 + 0.9 * np.sin(2 * np.pi * th * t)) * np.sin(2 * np.pi * 2000 * t)
    elif fam == "E3_sweep_rate":
        m = (t > 0.5) & (t < 1.5); tt = t[m] - 0.5
        x[m] += np.sin(2 * np.pi * 1000 * (2 ** (th * tt) - 1) / (th * np.log(2)))
    elif fam == "E4_burst_dur":
        on = (2.1 - th) / 2; m = (t > on) & (t < on + th); x[m] += np.sin(2 * np.pi * 3000 * t[m])
    x = x * np.exp(rng.uniform(np.log(.5), np.log(2)))
    w, _ = oc.envelope_window(oc.band_db(oc.stft_power(x)), int(rng.integers(1e9)))
    return w

R2 = {"E1_tone_freq": (1000, 7000), "E2_AM_rate": (2, 40), "E3_sweep_rate": (0.5, 3), "E4_burst_dur": (0.1, 1.8)}

def r3(fam, th, rng, k=100):
    sr = 200 * k; t = np.arange(T) / sr; x = rng.standard_normal(T) * 0.05
    if fam == "S1_tone_4.5-6.5k":
        on = rng.uniform(0, 0.25) * T / sr; d = 0.5 * T / sr; m = (t > on) & (t < on + d)
        x[m] += np.hanning(m.sum()) * np.sin(2 * np.pi * th * t[m] + rng.uniform(0, 6.28))
    elif fam == "S2_tone_0.5-9k": x += np.sin(2 * np.pi * th * t + rng.uniform(0, 6.28))
    elif fam == "S3_click_rate":
        n = rng.poisson(th * T / sr); idx = rng.integers(0, T - 3, n)
        for i in idx: x[i:i + 3] += [1, -0.6, 0.2]
    return x * np.exp(rng.uniform(np.log(.5), np.log(2)))

R3 = {"S1_tone_4.5-6.5k": (4500, 6500), "S2_tone_0.5-9k": (500, 9000), "S3_click_rate": (50, 500)}

def r4(th, rng, w):
    t = np.arange(T) / FS
    x = pink(rng, T) + 0.5 * np.sqrt(2) * np.sin(2 * np.pi * th * w * t + rng.uniform(0, 6.28))
    return addnoise(rng, x) * np.exp(rng.uniform(np.log(.5), np.log(2)))

def r5(fam, th, rng):
    from scipy.interpolate import CubicSpline
    q = np.linspace(0, 1, 64)
    if fam == "C1_knee_pos": a, knee = rng.uniform(0, 1), th
    else: a, knee = th, rng.uniform(0.2, 0.8)
    v = a + 0.3 * q + 0.2 * np.tanh((q - knee) / 0.05) + rng.standard_normal(64) * 0.002
    return CubicSpline(np.linspace(0, 1, 64), v)(np.linspace(0, 1, T))

R5 = {"C1_knee_pos": (0.2, 0.8), "C2_level": (0.0, 1.0)}


# ---------------------------------------------------------------- features / decoding
def generic(X):
    """X (N, C, T') at 200 Hz -> generic feature matrix."""
    X = np.asarray(X, np.float64); N_, C, Tn = X.shape
    f, p = signal.welch(X, fs=200, nperseg=min(256, Tn), axis=-1)
    nb = p.shape[-1]; edges = np.linspace(0, nb, 34).astype(int)
    pb = np.stack([p[..., a:b].mean(-1) for a, b in zip(edges[:-1], edges[1:])], -1)
    lp = np.log(pb + 1e-20)
    if C > 1:
        spec = lp.mean(1); chan = np.concatenate([X.mean(-1), X.std(-1)], 1); xs = X.mean(1)
    else:
        spec = lp[:, 0]; chan = np.zeros((N_, 0)); xs = X[:, 0]
    tt = np.linspace(-1, 1, Tn)
    def ac(v, l): a = v - v.mean(1, keepdims=True); return (a[:, l:] * a[:, :-l]).mean(1) / (a.var(1) + 1e-20)
    st = np.column_stack([xs.mean(1), xs.std(1), stats.skew(xs, 1), stats.kurtosis(xs, 1), (xs * tt).mean(1) / (tt ** 2).mean(),
                          np.percentile(xs, [5, 25, 50, 75, 95], axis=1).T, ac(xs, 1), ac(xs, 10)])
    return np.nan_to_num(np.hstack([spec, chan, st]))

def decode(F, th, seed=0):
    from sklearn.linear_model import RidgeCV
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    from sklearn.model_selection import KFold, cross_val_predict
    pr = cross_val_predict(make_pipeline(StandardScaler(), RidgeCV(alphas=ALPHAS)), F, th, cv=KFold(5, shuffle=True, random_state=seed))
    return pr

def rho_ci(th, pr, n=1000, seed=0):
    r = stats.spearmanr(th, pr).correlation
    rng = np.random.default_rng(seed); bs = []
    for _ in range(n):
        i = rng.integers(0, len(th), len(th)); bs.append(stats.spearmanr(th[i], pr[i]).correlation)
    return float(r), float(np.nanpercentile(bs, 2.5)), float(np.nanpercentile(bs, 97.5)), np.array(bs)


# ---------------------------------------------------------------- run
def make_set(route, fam, rng, k=100, w=1):
    lo, hi = (R1 | R2 | R3 | R5).get(fam, (2, 30))
    th = np.exp(rng.uniform(np.log(lo), np.log(hi), N)) if fam in LOGU else rng.uniform(lo, hi, N)
    if route == "R1": W = np.stack([r1(fam, t, rng)[None] for t in th])
    elif route == "R2": W = np.stack([r2(fam, t, rng) for t in th])
    elif route == "R3": W = np.stack([r3(fam, t, rng, k)[None] for t in th])
    elif route == "R4": W = np.stack([r4(t, rng, w)[None] for t in th])
    else: W = np.stack([r5(fam, t, rng)[None] for t in th])
    return W.astype(np.float64), th

def plan():
    jobs = []
    vs = ["V0", "V1", "V2", "V3", "V4", "V5", "V6"]
    for fam in R1: jobs += [("R1", fam, 100, 1, v, "cat") for v in vs] + [("R1", fam, 100, 1, "V0", "iso")]
    for fam in R2: jobs += [("R2", fam, 100, 1, v, "cat") for v in vs]
    for fam in R3:
        jobs += [("R3", fam, 100, 1, v, "cat") for v in vs] + [("R3", fam, 200, 1, "V0", "cat"), ("R3", fam, 100, 1, "V0", "iso")]
    for w in (1 / 3, 1, 3): jobs += [("R4", f"rhythm_freq_warp{w:.2f}", 100, w, v, "cat") for v in vs]
    for fam in R5: jobs += [("R5", fam, 100, 1, v, "iso") for v in vs] + [("R5", fam, 100, 1, "V0", "cat")]
    if DRY: jobs = [j for j in jobs if j[1] in ("F8_gain", "S1_tone_4.5-6.5k", "E1_tone_freq", "C2_level")][:12]
    return jobs

def main_damage():
    rows = []; sets = {}
    for route, fam, k, w, var, harn in plan():
        key = (route, fam, k, w)
        if key not in sets:
            rng = np.random.default_rng(abs(hash(key)) % 2 ** 31 if False else 2026 + len(sets))
            W, th = make_set(route, fam, rng, k, w)
            Fin = generic(W) if route != "R2" else generic(W)
            pin = decode(Fin, th); sets[key] = (W, th, pin)
        W, th, pin = sets[key]
        t0 = time.time()
        ch = CH16 if route == "R2" else ["Cz"]
        X = P.process(W, FS, var, harn)
        pproc = decode(generic(X), th)
        pu = decode(P.embed(X, ch, None), th); pp = decode(P.embed(X, ch, 7), th)
        r_in = rho_ci(th, pin); r_pr = rho_ci(th, pproc); r_u = rho_ci(th, pu); r_p = rho_ci(th, pp)
        dd = r_in[3] - r_pr[3]
        rows.append(dict(route=route, family=fam, slow=k if route == "R3" else None, variant=var, harness=harn, n=len(th),
                         D_in=r_in[0], D_in_lo=r_in[1], D_in_hi=r_in[2], D_proc=r_pr[0], D_proc_lo=r_pr[1], D_proc_hi=r_pr[2],
                         D_UBM=r_u[0], D_UBM_lo=r_u[1], D_UBM_hi=r_u[2], D_PERM=r_p[0], D_PERM_lo=r_p[1], D_PERM_hi=r_p[2],
                         retention=r_pr[0] / r_in[0] if r_in[0] > 0 else np.nan,
                         loss_ci_lo=float(np.nanpercentile(dd, 2.5)), loss_ci_hi=float(np.nanpercentile(dd, 97.5)),
                         clamp_frac=float((np.abs(X) >= 19.99).mean()), secs=round(time.time() - t0, 1)))
        print({k_: (round(v_, 3) if isinstance(v_, float) else v_) for k_, v_ in rows[-1].items()}, flush=True)
        pd.DataFrame(rows).to_csv(f"{OUT}/synth_damage.csv.tmp", index=False); os.replace(f"{OUT}/synth_damage.csv.tmp", f"{OUT}/synth_damage.csv")

        # per-theta-bin check for the notch on the slow-down route
        if route == "R3" and fam.startswith("S1") and harn == "cat" and var in ("V0", "V1"):
            f, pxx = signal.welch(X[:, 0], fs=200, nperseg=1600, axis=-1); fin, pin_ = signal.welch(W[:, 0], fs=200 * 1, nperseg=1600, axis=-1)
            tf = th / k; idx = np.clip(np.round(tf / (f[1] - f[0])).astype(int), 0, len(f) - 1)
            ratio = pxx[np.arange(len(th)), idx] / (pin_[np.arange(len(th)), idx] / np.median(pin_, 1) * np.median(pxx, 1) + 1e-30)
            pd.DataFrame(dict(theta_hz_audio=th, freq_after_slow=tf, power_kept_ratio=ratio)).to_csv(f"{OUT}/notch_hole_{var}_x{k}.csv", index=False)


# ---------------------------------------------------------------- C3 recorder leaks
def main_leak():
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    from sklearn.model_selection import StratifiedKFold, cross_val_predict
    from sklearn.metrics import roc_auc_score
    def auc(F, y):
        pr = cross_val_predict(make_pipeline(StandardScaler(), LogisticRegression(C=1, max_iter=3000)), F, y,
                               cv=StratifiedKFold(5, shuffle=True, random_state=0), method="predict_proba")[:, 1]
        a = roc_auc_score(y, pr); rng = np.random.default_rng(0); bs = []
        for _ in range(500):
            i = rng.integers(0, len(y), len(y))
            if 0 < y[i].sum() < len(i): bs.append(roc_auc_score(y[i], pr[i]))
        return float(a), float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))
    rows = []; t = np.arange(T) / FS
    for nuis in ["gain_x2", "dc_offset", "hum_50_vs_60", "noise_floor", "drift_0.05Hz"]:
        rng = np.random.default_rng(77); y = np.repeat([0, 1], N // 2)
        W = []
        for r in y:
            x = pink(rng, T) + 0.5 * np.sqrt(2) * np.sin(2 * np.pi * rng.uniform(4, 30) * t + rng.uniform(0, 6.28))
            if nuis == "gain_x2": x = x * (2.0 if r else 1.0) * np.exp(rng.uniform(-0.3, 0.3))
            if nuis == "dc_offset": x = x + (5.0 if r else -5.0)
            if nuis == "hum_50_vs_60": x = x + 0.3 * np.sin(2 * np.pi * (60 if r else 50) * t + rng.uniform(0, 6.28))
            if nuis == "noise_floor": x = x + rng.standard_normal(T) * (0.32 if r else 0.1)
            if nuis == "drift_0.05Hz": x = x + (3.0 if r else 0) * np.sin(2 * np.pi * 0.05 * t + rng.uniform(0, 6.28))
            W.append(x[None])
        W = np.stack(W)
        r_in = auc(generic(W), y)
        configs = [(v, "cat_mixed") for v in ["V0", "V1", "V2", "V3", "V4", "V5", "V6"]] + [("V0", "cat_pure"), ("V0", "iso")]
        if DRY: configs = configs[:2]
        for v, harn in configs:
            if harn == "cat_pure":   # each recorder processed as its own recordings (order kept within recorder)
                X = np.empty((len(W), 1, T), np.float32)
                for r in (0, 1):
                    X[y == r] = P.process_concat(W[y == r], FS, P.VARIANTS[v], seed=r)
            else:
                X = P.process(W, FS, v, "cat" if harn == "cat_mixed" else "iso")
            a_p = auc(generic(X), y); a_u = auc(P.embed(X, ["Cz"], None), y)
            rows.append(dict(nuisance=nuis, variant=v, harness=harn, AUC_in=r_in[0], AUC_in_ci=f"{r_in[1]:.3f}-{r_in[2]:.3f}",
                             AUC_proc=a_p[0], AUC_proc_ci=f"{a_p[1]:.3f}-{a_p[2]:.3f}", AUC_UBM=a_u[0], AUC_UBM_ci=f"{a_u[1]:.3f}-{a_u[2]:.3f}"))
            print(rows[-1], flush=True)
            pd.DataFrame(rows).to_csv(f"{OUT}/synth_leak.csv.tmp", index=False); os.replace(f"{OUT}/synth_leak.csv.tmp", f"{OUT}/synth_leak.csv")


if __name__ == "__main__":
    import torch; torch.set_num_threads(int(os.environ.get("NT", "3")))
    which = os.environ.get("PART", "both")
    if which in ("both", "damage"): main_damage()
    if which in ("both", "leak"): main_leak()
