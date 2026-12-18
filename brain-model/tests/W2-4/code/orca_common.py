"""W2 #4 orca ecotypes: shared code. Front end (band envelopes, HAND), UBM/PERM embedding,
probe, metrics. Reuses round 1's PERM, probe and bootstrap logic (r1_common_reference.py) and the
reef run's concatenate-then-cut processor harness (ubm_embed.py)."""
import copy, os, warnings
import numpy as np
from scipy import signal, stats

warnings.filterwarnings("ignore")
SR = 16000
NFFT, HOP = 512, 80                      # 5-ms hop -> 200 frames/s
WIN = 400                                # 2.0 s at 200 Hz
EDGES = np.geomspace(250, 7800, 17)
CH = ["T7", "C5", "C3", "C1", "Cz", "C2", "C4", "C6", "T8", "TP7", "CP5", "CP3", "CP1", "CPz", "CP2", "CP4"]
_f = np.fft.rfftfreq(NFFT, 1 / SR)
BANDS = [(_f >= lo) & (_f < hi) for lo, hi in zip(EDGES[:-1], EDGES[1:])]


def load_audio(path, start=None, stop=None):
    import soundfile as sf
    info = sf.info(path)
    a0 = None if start is None else int(start * info.samplerate)
    a1 = None if stop is None else int(stop * info.samplerate)
    x, fs = sf.read(path, start=a0 or 0, stop=a1, dtype="float64", always_2d=True)
    x = x.mean(1)
    if fs != SR:
        from fractions import Fraction
        fr = Fraction(SR, fs).limit_denominator(2000)
        x = signal.resample_poly(x, fr.numerator, fr.denominator)
    return x - x.mean(), fs


def stft_power(x):
    if len(x) < NFFT:
        x = np.pad(x, (0, NFFT - len(x)))
    f, t, Z = signal.stft(x, fs=SR, window="hann", nperseg=NFFT, noverlap=NFFT - HOP, boundary=None, padded=False)
    return np.abs(Z) ** 2  # (freq, frames)


def band_db(P):
    B = np.stack([P[m].sum(0) for m in BANDS])          # (16, frames)
    return 10 * np.log10(B + 1e-12)


def envelope_window(db, seed, scramble=False):
    """db: (16, frames) of the real audio. Returns (16, 400) relative-dB window (pre-scaling)
    and the index range of real frames. Long: centre crop. Short: centred, floor+noise pad."""
    db = db - np.median(db)
    n = db.shape[1]
    rng = np.random.default_rng(seed)
    if n >= WIN:
        o = (n - WIN) // 2
        w = db[:, o:o + WIN].copy(); lo, hi = 0, WIN
    else:
        floor = np.percentile(db, 10, axis=1, keepdims=True)
        q30 = np.percentile(db, 30, axis=1, keepdims=True)
        sd = np.array([db[i][db[i] <= q30[i, 0]].std() if (db[i] <= q30[i, 0]).sum() > 1 else 1.0 for i in range(16)])[:, None]
        w = floor + rng.standard_normal((16, WIN)) * np.maximum(sd, 0.1)
        lo = (WIN - n) // 2; hi = lo + n
        w[:, lo:hi] = db
    if scramble:
        perm = rng.permutation(hi - lo) + lo
        w[:, lo:hi] = w[:, perm]
    return w.astype(np.float32), (lo, hi)


def hand_features(x, duration):
    """Bioacoustic HAND vector from 16-kHz audio x (the real call / window)."""
    import librosa
    x = np.asarray(x, np.float64)
    if len(x) < 2048:
        x = np.pad(x, (0, 2048 - len(x)))
    P = stft_power(x)
    db = band_db(P); dbr = db - np.median(db)
    e = 10 * np.log10(P.sum(0) + 1e-12)
    loud = e >= np.median(e)
    fr = np.fft.rfftfreq(NFFT, 1 / SR)
    sel = (fr >= 250) & (fr <= 7800)
    peak = fr[sel][np.argmax(P[sel], 0)]
    try:
        f0 = librosa.yin(x, fmin=300, fmax=4000, sr=SR, frame_length=1024, hop_length=HOP)
    except Exception:
        f0 = np.full(P.shape[1], np.nan)
    m = min(len(f0), len(loud)); f0 = f0[:m]; f0l = f0[loud[:m]]
    feats = []

    def contour(c):
        c = np.asarray(c, float); c = c[np.isfinite(c)]
        if len(c) < 3:
            return [0.0] * 11
        t = np.linspace(0, 1, len(c))
        q = np.polyfit(t, c, 2)
        return [c.mean(), c.std(), np.median(c), c.min(), c.max(), np.ptp(c), stats.iqr(c), c[0], c[-1], np.polyfit(t, c, 1)[0], q[0]]
    feats += contour(np.log2(peak[loud]))
    feats += contour(np.log2(f0l))
    feats += [loud.mean()]
    S = np.sqrt(P)
    cen = librosa.feature.spectral_centroid(S=S, sr=SR, n_fft=NFFT)[0]
    bw = librosa.feature.spectral_bandwidth(S=S, sr=SR, n_fft=NFFT)[0]
    ro = librosa.feature.spectral_rolloff(S=S, sr=SR, n_fft=NFFT, roll_percent=0.85)[0]
    fl = librosa.feature.spectral_flatness(S=S)[0]
    for v in (cen, bw, ro, np.log(fl + 1e-12)):
        feats += [v[loud].mean(), v[loud].std()]
    ms = 10 * np.log10(P[:, loud].mean(1) + 1e-12)[sel]
    above = fr[sel][ms >= ms.max() - 10]
    feats += [np.log2(above.max() + 1) - np.log2(above.min() + 1)]
    mf = librosa.feature.mfcc(S=librosa.power_to_db(librosa.feature.melspectrogram(S=P, sr=SR, n_mels=40)), n_mfcc=20)
    feats += list(mf.mean(1)) + list(mf.std(1)) + list(np.abs(np.diff(mf, axis=1)).mean(1))
    env = np.sqrt(np.convolve(x ** 2, np.ones(16) / 16, mode="same"))[::16]   # 1-kHz RMS envelope
    envdb = 20 * np.log10(env + 1e-9)
    feats += [envdb.mean(), envdb.std(), stats.skew(envdb), stats.kurtosis(envdb), np.argmax(env) / len(env),
              len(signal.find_peaks(env, prominence=env.std())[0]) / max(duration, 0.05)]
    fe, pe = signal.welch(env - env.mean(), fs=1000, nperseg=min(256, len(env)))
    tot = pe.sum() + 1e-20
    feats += [np.log(pe[(fe >= a) & (fe < b)].sum() / tot + 1e-12) for a, b in [(2, 10), (10, 30), (30, 80)]]
    feats += list(dbr.mean(1)) + list(dbr.std(1))
    feats += [np.percentile(e, 90) - np.percentile(e, 10), duration]
    return np.nan_to_num(np.asarray(feats, np.float32), nan=0.0, posinf=0.0, neginf=0.0)


# TWIN-FD = HAND columns: duration (last), median log2 peak freq (col 2), median log2 f0 (col 13)
TWIN_COLS = [-1, 2, 13]


# ---------------- UBM side ----------------
_ENC, _PROC = {}, None


def get_processor():
    global _PROC
    if _PROC is None:
        import universal_brain as ub
        _PROC = ub.load_processor("small", device="eeg")
    return _PROC


def get_encoder(perm=None):
    import torch, universal_brain as ub
    if None not in _ENC:
        _ENC[None] = ub.load_encoder("small", device="eeg", progress=False).eval()
    if perm not in _ENC:
        e = copy.deepcopy(_ENC[None])
        g = torch.Generator().manual_seed(perm)
        with torch.no_grad():
            for p in e.parameters():
                flat = p.data.view(-1)
                p.data.copy_(flat[torch.randperm(flat.numel(), generator=g)].view_as(p))
        _ENC[perm] = e.eval()
    return _ENC[perm]


def process_windows(wins):
    """wins (n,16,400) relative dB -> processor x (n,16,400), positions. One concatenated Raw."""
    import mne
    mne.set_log_level("ERROR")
    n = len(wins)
    data = np.concatenate(list(wins * 20e-6), axis=-1).astype(np.float64)
    raw = mne.io.RawArray(data, mne.create_info(CH, 200.0, "eeg"), verbose=False)
    raw.set_montage("standard_1020", verbose=False)
    return get_processor()(raw, starts=[i * 2.0 for i in range(n)], duration=2.0)


def embed(inputs, perm=None, batch=128):
    import torch
    enc = get_encoder(perm)
    out = []
    with torch.no_grad():
        for i in range(0, len(inputs["x"]), batch):
            tok = enc(x=inputs["x"][i:i + batch], channel_positions=inputs["channel_positions"][i:i + batch]).float()
            out.append(torch.cat([tok.mean(1), tok.std(1)], 1).numpy())
    return np.concatenate(out)


# ---------------- probe and metrics ----------------
def make_pipe(d, C, pca=True):
    from sklearn.decomposition import PCA
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    steps = [StandardScaler()]
    if pca:
        steps.append(PCA(n_components=min(64, d), random_state=0))
    steps.append(LogisticRegression(C=C, class_weight="balanced", max_iter=3000))
    return make_pipeline(*steps)


def holm(pvals):
    p = np.asarray(pvals, float); order = np.argsort(p); adj = np.empty_like(p); running = 0
    for rank, i in enumerate(order):
        running = max(running, (len(p) - rank) * p[i]); adj[i] = min(1.0, running)
    return adj
