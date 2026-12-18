"""Per-shard (or per-WAV) extraction: decode audio, keep only small derived arrays.
Outputs to work/feat/<tag>.npz : env (n,5,12000) f16 @200Hz, routeA (n,7,1280) f16, hand (n,13), meta.
Usage: python extract.py <parquet_or_wav> <tag> [--moreton label]
"""
import sys, io, json, numpy as np, pandas as pd, soundfile as sf
from scipy import signal
from maad import features, sound

FS = 16000
BANDS = [(50, 200), (200, 800), (800, 2000), (2000, 5000), (5000, 7900)]
SOS = [signal.butter(4, b, btype="bandpass", fs=FS, output="sos") for b in BANDS]
HAND_NAMES = ["ACI", "ADI", "AEI", "BI", "NDSI", "Hf", "Ht",
              "logrms_50_200", "logrms_200_800", "logrms_800_2000", "logrms_2000_5000", "logrms_5000_7900", "snap_rate"]

def envelopes(x):
    bands = [signal.sosfiltfilt(s, x) for s in SOS]
    env = [signal.resample_poly(np.abs(signal.hilbert(b)), 1, 80) for b in bands]
    return np.stack(env), bands

def snap_rate(b25):
    a = np.abs(b25)
    med = np.median(a); sd = 1.4826 * np.median(np.abs(a - med))
    pk, _ = signal.find_peaks(a, height=med + 6 * sd, distance=int(0.005 * FS))
    return len(pk) / (len(a) / FS)

def hand(x, bands):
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

def route_a(x):
    L = 1280  # 8 s at 160 Hz
    starts = np.linspace(0, len(x) - L, 9).astype(int)[1:8]
    return np.stack([x[s:s + L] for s in starts])

def process_clip(x):
    x = x.astype(np.float64)
    x = x - x.mean()
    env, bands = envelopes(x)
    return env.astype(np.float16), route_a(x).astype(np.float16), np.array(hand(x, bands), float)

def main():
    src, tag = sys.argv[1], sys.argv[2]
    envs, ras, hands, meta = [], [], [], []
    if src.endswith(".parquet"):
        import pyarrow.parquet as pq
        pf = pq.ParquetFile(src)
        for rg in range(pf.num_row_groups):
            df = pf.read_row_group(rg).to_pandas()
            for _, r in df.iterrows():
                try:
                    x, fs = sf.read(io.BytesIO(r["audio"]["bytes"]), dtype="float32")
                except Exception as e:
                    print("decode fail", r["filename"], e, file=sys.stderr); continue
                if x.ndim > 1: x = x[:, 0]
                if fs != FS:
                    x = signal.resample_poly(x, FS, fs)
                if len(x) < 59 * FS: continue
                x = x[:60 * FS]
                if len(x) < 60 * FS: x = np.pad(x, (0, 60 * FS - len(x)))
                e, a, h = process_clip(x)
                envs.append(e); ras.append(a); hands.append(h)
                meta.append(dict(filename=r["filename"], country=r["country"], site=r["site"],
                                 date=str(r["date"]), time=str(r["time"]), tag=tag))
    else:  # Moreton WAV
        label = sys.argv[4]
        x, fs = sf.read(src, dtype="float32")
        if x.ndim > 1: x = x[:, 0]
        x = signal.resample_poly(x, FS, fs)
        n = len(x) // (60 * FS)
        for k in range(n):
            e, a, h = process_clip(x[k * 60 * FS:(k + 1) * 60 * FS])
            envs.append(e); ras.append(a); hands.append(h)
            meta.append(dict(filename=f"{tag}_m{k}", country="moreton", site=tag, label=label,
                             date="", time="", tag=tag))
    np.savez(f"work/feat/{tag}.tmp.npz", env=np.stack(envs), routeA=np.stack(ras), hand=np.stack(hands),
             meta=json.dumps(meta))
    import os; os.replace(f"work/feat/{tag}.tmp.npz", f"work/feat/{tag}.npz")
    print(tag, len(meta), "clips")

if __name__ == "__main__":
    main()
