"""Download one BCIT recording, screen for flat channels, average-reference, keep 19 10-20 EEG channels
+ EOG + vehicle channels at 200 Hz, save compact npz, delete the .set. One fresh process per file.
usage: build_rec.py <dataset> <s3 key of _eeg.set> <rec_id>
"""
import os, sys, time, json, subprocess
import numpy as np
from math import gcd
from scipy import signal
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from w3lib import *  # noqa

ds, key, rid = sys.argv[1], sys.argv[2], sys.argv[3]
out = f"{REC}/{rid}.npz"
if os.path.exists(out):
    print("exists", rid); sys.exit(0)
size_s3 = int(sys.argv[4]) if len(sys.argv) > 4 else None
path = f"{RAW}/{rid}.set"
t0 = time.time()
for attempt in range(5):
    if os.path.exists(path) and size_s3 and os.path.getsize(path) == size_s3:
        break
    subprocess.run(["curl", "-s", "-f", "--retry", "3", "-o", path + ".part", f"{S3}/{key}"], check=False)
    if os.path.exists(path + ".part"):
        os.replace(path + ".part", path)
    if size_s3 is None or (os.path.exists(path) and os.path.getsize(path) == size_s3):
        break
    time.sleep(10 * (attempt + 1))
assert size_s3 is None or os.path.getsize(path) == size_s3, f"size mismatch {rid}"
t_dl = time.time() - t0

import h5py
f = h5py.File(path, "r")
names = h5_names(f)
sf = float(f["srate"][0, 0])
D = f["data"]; N = D.shape[0]
assert D.shape[1] == len(names)
eeg_idx = [i for i, n in enumerate(names) if n not in EOG + VEH + ["SD", "LMAST", "RMAST"]]
# ---- pass 1: flat screen on 20 evenly spaced 10-s blocks
L = int(10 * sf)
starts = np.linspace(int(60 * sf), N - L - 1, 20).astype(int)
stds = np.stack([D[s:s + L, :].astype(np.float64).std(0) for s in starts])  # (20, nch)
flat_ch = (np.median(stds, 0) < 0.5)
eeg_flat = [names[i] for i in eeg_idx if flat_ch[i]]
file_flat = len(eeg_flat) >= 0.5 * len(eeg_idx)
good_eeg = [i for i in eeg_idx if not flat_ch[i]]
# ---- channel choice
if len(eeg_idx) > 100:   # BioSemi 256 (A1..H32)
    cand = map_256_to_1020()
    pick = {}
    for t, lst in cand.items():
        for c in lst:
            if c in names and not flat_ch[names.index(c)]:
                pick[t] = c; break
else:
    pick = {t: t for t in TEN20 if t in names and not flat_ch[names.index(t)]}
targets = [t for t in TEN20 if t in pick]
sel = [names.index(pick[t]) for t in targets]
aux = {c: names.index(c) for c in EOG + VEH if c in names}
# ---- pass 2: blockwise read, average reference over good EEG channels
B = int(sf * 64)
eeg = np.zeros((len(sel), N), np.float32); auxd = {c: np.zeros(N, np.float32) for c in aux}
for s in range(0, N, B):
    blk = D[s:s + B, :].astype(np.float64)
    ref = blk[:, good_eeg].mean(1, keepdims=True) if good_eeg else 0.0
    eeg[:, s:s + B] = (blk[:, sel] - ref).T
    for c, i in aux.items():
        auxd[c][s:s + B] = blk[:, i]
f.close()
up, dn = int(FS), int(sf)
g = gcd(up, dn); up //= g; dn //= g
def rs(x):
    x = np.asarray(x, np.float64)
    return signal.resample_poly(x - np.median(x, -1, keepdims=True), up, dn, axis=-1).astype(np.float32)
eeg200 = rs(eeg); del eeg
veog = rs(auxd["UVEOG"] - auxd["LVEOG"]) if "UVEOG" in auxd else None
heog = rs(auxd["LHEOG"] - auxd["RHEOG"]) if "LHEOG" in auxd else None
veh = {c: signal.resample_poly(auxd[c].astype(np.float64), up, dn).astype(np.float32) for c in VEH if c in auxd}
info = dict(rid=rid, ds=ds, key=key, sfreq=sf, n_samples=N, n_eeg=len(eeg_idx), eeg_flat=eeg_flat,
            n_eeg_flat=len(eeg_flat), file_flat=bool(file_flat), targets=targets, picked=[pick[t] for t in targets],
            eog_std=[float(np.median(stds[:, aux[c]])) for c in EOG if c in aux],
            veh_std=[float(np.median(stds[:, aux[c]])) for c in VEH if c in aux],
            t_download=t_dl, t_total=time.time() - t0, bytes=os.path.getsize(path))
atomic_savez(out, eeg=eeg200, veog=veog, heog=heog, **veh, info=json.dumps(info))
os.remove(path)
print(json.dumps({k: v for k, v in info.items() if k not in ("picked",)}))
