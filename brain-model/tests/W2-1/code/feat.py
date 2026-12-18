"""Per-clip feature extraction for W2-1 (reef soundscapes as EEG).

Input: 60 s mono audio at 16 kHz (float). Output per clip:
  env    (5, 12000) float16  band envelopes at 200 Hz (UBM route B input)
  routeA (7, 1280)  float16  raw audio slices treated as 160 Hz "EEG" (route A, secondary)
  eco    (13,)              HAND-ECO: ACI, ADI, AEI, BI, NDSI, Hf, Ht, 5 band log-RMS, snap rate
  maxx   (95,)              extra HAND-MAX features (third-octave levels, envelope stats,
                            modulation spectrum, envelope correlations, spectral shape)
HAND-MAX = eco + maxx (108 features).
"""
import numpy as np
from scipy import signal, stats
from maad import features, sound

FS = 16000
BANDS = [(50, 200), (200, 800), (800, 2000), (2000, 5000), (5000, 7900)]
SOS = [signal.butter(4, b, btype="bandpass", fs=FS, output="sos") for b in BANDS]
ECO_NAMES = ["ACI", "ADI", "AEI", "BI", "NDSI", "Hf", "Ht"] + \
    [f"logrms_{a}_{b}" for a, b in BANDS] + ["snap_rate"]
TOB_CENTERS = [63, 80, 100, 125, 160, 200, 250, 315, 400, 500, 630, 800, 1000, 1250,
               1600, 2000, 2500, 3150, 4000, 5000, 6300]
MOD_BANDS = [(0.1, 1), (1, 4), (4, 16), (16, 60)]
MAXX_NAMES = ([f"tob{c}_med" for c in TOB_CENTERS] + [f"tob{c}_spread" for c in TOB_CENTERS] +
              [f"env{k}_{s}" for k in range(5) for s in ["logmean", "cv", "skew", "kurt"]] +
              [f"env{k}_mod{a}_{b}" for k in range(5) for a, b in MOD_BANDS] +
              [f"envcorr{i}{j}" for i in range(5) for j in range(i + 1, 5)] +
              ["spec_centroid", "spec_flatness", "spec_flux"])


def envelopes(x):
    bands = [signal.sosfiltfilt(s, x) for s in SOS]
    env = [np.maximum(signal.resample_poly(np.abs(signal.hilbert(b)), 1, 80), 0.0) for b in bands]
    return np.stack(env), bands


def snap_rate(b25):
    a = np.abs(b25)
    med = np.median(a)
    sd = 1.4826 * np.median(np.abs(a - med))
    pk, _ = signal.find_peaks(a, height=med + 6 * sd, distance=int(0.005 * FS))
    return len(pk) / (len(a) / FS)


def eco(x, bands):
    Sxx, tn, fn, _ = sound.spectrogram(x, FS, nperseg=1024, noverlap=512, mode="amplitude")
    Sxx_p = Sxx ** 2
    aci = features.acoustic_complexity_index(Sxx)[2]
    adi = features.acoustic_diversity_index(Sxx, fn, fmin=0, fmax=8000, bin_step=500, dB_threshold=-50)
    aei = features.acoustic_eveness_index(Sxx, fn, fmin=0, fmax=8000, bin_step=500, dB_threshold=-50)
    bi = features.bioacoustics_index(Sxx, fn, flim=(2000, 7900))
    ndsi = features.soundscape_index(Sxx_p, fn, flim_bioPh=(2000, 7900), flim_antroPh=(50, 1000))[0]
    hf = features.frequency_entropy(Sxx_p)[0]
    ht = features.temporal_entropy(x)
    rms = [np.log10(np.sqrt(np.mean(b ** 2)) + 1e-12) for b in bands]
    return [aci, adi, aei, bi, ndsi, hf, ht] + rms + [snap_rate(bands[3])]


def maxx(x, env):
    # third-octave levels from a 1-s-frame power spectrogram (nperseg 2048, 1-s hop averaging)
    f, t, P = signal.spectrogram(x, FS, nperseg=2048, noverlap=1024, mode="psd")
    nper = max(1, int(round(1.0 / (t[1] - t[0]))))
    nfr = P.shape[1] // nper
    P1 = P[:, :nfr * nper].reshape(len(f), nfr, nper).mean(-1)  # (freq, 1-s frames)
    tob = []
    for c in TOB_CENTERS:
        lo, hi = c / 2 ** (1 / 6), c * 2 ** (1 / 6)
        m = (f >= lo) & (f < hi)
        tob.append(10 * np.log10(P1[m].sum(0) * (f[1] - f[0]) + 1e-20))
    tob = np.array(tob)
    tob_med = np.median(tob, 1)
    tob_spread = np.percentile(tob, 90, 1) - np.percentile(tob, 10, 1)
    # envelope statistics on the SAME 5 envelopes the UBM sees
    es, ms = [], []
    fm = np.fft.rfftfreq(env.shape[1], 1 / 200.0)
    for k in range(5):
        e = env[k].astype(np.float64)
        mu = e.mean() + 1e-20
        es += [np.log10(mu), e.std() / mu, stats.skew(e), stats.kurtosis(e)]
        pw = np.abs(np.fft.rfft(e / mu - 1.0)) ** 2
        tot = pw[(fm >= 0.1) & (fm < 60)].sum() + 1e-20
        ms += [pw[(fm >= a) & (fm < b)].sum() / tot for a, b in MOD_BANDS]
    le = np.log10(env.astype(np.float64) + 1e-12)
    cc = np.corrcoef(le)
    corr = [cc[i, j] for i in range(5) for j in range(i + 1, 5)]
    # spectral shape
    Pm = P.mean(1)
    cen = (f * Pm).sum() / (Pm.sum() + 1e-20)
    flat = np.exp(np.mean(np.log(Pm[1:] + 1e-20))) / (np.mean(Pm[1:]) + 1e-20)
    lp = np.log10(P + 1e-20)
    flux = np.mean(np.sqrt(np.mean(np.diff(lp, axis=1) ** 2, 0)))
    return np.r_[tob_med, tob_spread, es, ms, corr, [cen, flat, flux]]


def route_a(x):
    L = 1280
    starts = np.linspace(0, len(x) - L, 9).astype(int)[1:8]
    return np.stack([x[s:s + L] for s in starts])


def process_clip(x):
    x = np.asarray(x, np.float64)
    x = x - x.mean()
    env, bands = envelopes(x)
    e = np.array(eco(x, bands), float)
    m = np.array(maxx(x, env), float)
    return env.astype(np.float16), route_a(x).astype(np.float16), e, m


assert len(MAXX_NAMES) == 95, len(MAXX_NAMES)
