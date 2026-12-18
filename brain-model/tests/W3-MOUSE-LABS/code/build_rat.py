"""Second dataset: ds006269 Syngap1 rats, ses-01, all 24 rats. One rat per process; the 2.9 GB payload is streamed,
size-checked against S3, used, then deleted. Labels are round 2's pre-registered accelerometer-immobility proxy, unchanged:
1 = sleep-likely (windows inside immobility bouts >= 60 s, skipping the first 20 s), 0 = quiet-wake-likely (bouts 10-30 s).
Usage: build_rat.py sub-01"""
import glob, json, os, subprocess, sys, urllib.request
from fractions import Fraction
import numpy as np
from scipy import signal
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from w3lib import DATA, WORK, POS_PRIMARY, preprocess

B = "https://s3.amazonaws.com/openneuro.org"


def to128(sig, sr):
    f = Fraction(128, int(round(sr))).limit_denominator(1000)
    return signal.resample_poly(sig.astype(np.float64), f.numerator, f.denominator)


def main(sub):
    os.makedirs(f"{WORK}/rat_parts", exist_ok=True)
    part = f"{WORK}/rat_parts/{sub}.npz"; infop = f"{WORK}/rat_parts/{sub}.json"
    if os.path.exists(infop): print("exists", sub); return
    vh = sorted(glob.glob(f"{DATA}/ds006269/{sub}/ses-01/eeg/*_eeg.vhdr"))[0]
    rel = os.path.relpath(vh, DATA).replace(".vhdr", ".eeg")
    size = int(urllib.request.urlopen(urllib.request.Request(f"{B}/{rel}", method="HEAD"), timeout=60).headers["Content-Length"])
    tmp = f"{WORK}/rat_tmp_{sub}.eeg"
    for _ in range(4):
        subprocess.run(["curl", "-s", "--retry", "4", "-C", "-", "-o", tmp, f"{B}/{rel}"])
        if os.path.exists(tmp) and os.path.getsize(tmp) == size: break
    assert os.path.getsize(tmp) == size, (sub, os.path.getsize(tmp), size)
    d = np.memmap(tmp, dtype=np.float32, mode="r").reshape(-1, 33)
    eeg = np.asarray(d[:, 0], np.float64) * 0.1e-6; acc = np.asarray(d[:, 32], np.float64)  # EEG1: 0.1 uV/unit -> volts
    del d; os.remove(tmp)
    a = signal.sosfiltfilt(signal.butter(2, 0.5, "highpass", fs=1000, output="sos"), acc)
    ns = len(a) // 1000
    sd = a[:ns * 1000].reshape(ns, 1000).std(1)
    structured = float((np.abs(acc[:ns * 1000:1000] - np.median(acc)) > 1e-9).mean())
    still = sd < np.percentile(sd, 20)
    bouts, s0 = [], None
    for t, v in enumerate(np.append(still, False)):
        if v and s0 is None: s0 = t
        if not v and s0 is not None: bouts.append((s0, t)); s0 = None
    cand = {1: [], 0: []}
    for b0, b1 in bouts:
        L = b1 - b0
        if L >= 60: cand[1] += list(range(b0 + 20, b1 - 8 + 1, 8))
        elif 10 <= L <= 30: cand[0] += list(range(b0, b1 - 8 + 1, 8))
    rng = np.random.default_rng(int(sub[-2:]))
    sel = []
    for c, L in cand.items():
        L = np.asarray(L)
        if len(L) > 300: L = rng.choice(L, 300, replace=False)
        sel += [(int(t), c) for t in sorted(L)]
    info = dict(sub=sub, seconds=int(ns), accel_nonconstant_fraction=structured, n_sleep_likely=len(cand[1]),
                n_quiet_wake_likely=len(cand[0]), n_bouts=len(bouts))
    y = np.array([c for _, c in sel])
    usable = bool(bool(sel) and structured >= 0.01 and (y == 1).sum() >= 10 and (y == 0).sum() >= 10)
    info["usable"] = usable
    if usable:
        e128 = to128(eeg, 1000)
        x1, _ = preprocess(e128[None], 128, [s for s, _ in sel], [POS_PRIMARY])
        er = np.array([e128[s * 128:(s + 8) * 128] * 1e6 for s, _ in sel], np.float32)
        np.savez(part + ".tmp.npz", x1=x1, eeg_raw=er, y=y, sub=np.array([sub] * len(sel)), t0=np.array([s for s, _ in sel]))
        os.replace(part + ".tmp.npz", part)
    json.dump(info, open(infop, "w"), indent=1); print("rat", info, flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "merge":
        P = sorted(glob.glob(f"{WORK}/rat_parts/sub-??.npz")); Z = [np.load(p) for p in P]
        np.savez(f"{WORK}/rat.npz", **{c: np.concatenate([z[c] for z in Z]) for c in ["x1", "eeg_raw", "y", "sub", "t0"]})
        print("rat merged", len(P))
    else:
        main(sys.argv[1])
