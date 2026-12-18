"""One MEG file -> features (HAND parts, EOG/ECG, head pos, UBM/PERM tokens). Run in a fresh process.
usage: extract.py ds sub run   (expects data/<ds>/<sub>_<run>_meg.fif already downloaded)"""
import os, sys, time, json, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from common import *
ds, s, r = sys.argv[1:4]
out = os.path.join(ROOT, "feat", ds, f"{s}_{r}.npz"); os.makedirs(os.path.dirname(out), exist_ok=True)
if os.path.exists(out): sys.exit(0)
fif = os.path.join(ROOT, "data", ds, f"{s}_{r}_meg.fif")
import mne, torch
from mne.time_frequency import psd_array_multitaper
torch.set_num_threads(int(os.environ.get("PA_THREADS", 3))); mne.set_log_level("WARNING")
plan = pd.read_csv(os.path.join(ROOT, "results", "plan.csv"), dtype={"sub": str, "run": str})
P = plan[(plan.ds == ds) & (plan["sub"] == s) & (plan.run == r)].sort_values("onset")
t0 = time.time()
raw = mne.io.read_raw_fif(fif, preload=True, allow_maxshield=True)
dur = raw.n_times / raw.info["sfreq"]
P = P[(P.onset + TMIN >= 0) & (P.onset + TMIN + DUR <= dur - 0.5)]
onsets = P.onset.values; y = P.y.values.astype(int)
dht = raw.info["dev_head_t"]["trans"]
from scipy.spatial.transform import Rotation
head = np.r_[dht[:3, 3], Rotation.from_matrix(dht[:3, :3]).as_euler("xyz")]
raw.pick(["meg", "eog", "ecg"], exclude=[])
raw.filter(0.1, 40.0, n_jobs=1)
raw.resample(200.0)
sf = 200.0
ch_types = raw.get_channel_types()
meg_idx = [i for i, t in enumerate(ch_types) if t in ("mag", "grad")]
eog_idx = [i for i, t in enumerate(ch_types) if t == "eog"]
ecg_idx = [i for i, t in enumerate(ch_types) if t == "ecg"]
X = raw.get_data()
# SI -> convenient units: mag T->fT, grad T/m -> fT/cm
scale = np.array([1e15 if t == "mag" else 1e13 if t == "grad" else 1e6 for t in ch_types])[:, None]
X = X * scale
ns = int(round(DUR * sf))
i0 = np.round((onsets + TMIN) * sf).astype(int)
E = np.stack([X[:, a:a + ns] for a in i0]).astype(np.float32)  # (n, ch, 300); t = -0.5 + k/200
tt = TMIN + np.arange(ns) / sf
def win(a, b): return (tt >= a) & (tt < b)
M = E[:, meg_idx]
base = M[:, :, win(-0.2, 0)].mean(-1, keepdims=True)
Mb = M - base
W = [(0.05, 0.12), (0.12, 0.2), (0.2, 0.3), (0.3, 0.5), (0.5, 0.8)]
H1 = np.concatenate([Mb[:, :, win(a, b)].mean(-1) for a, b in W], 1)
# H2: band power by region x type
meg_names = [raw.ch_names[i] for i in meg_idx]
regions = []
for sel in ["Left-temporal", "Right-temporal", "Left-parietal", "Right-parietal", "Left-occipital", "Right-occipital", "Left-frontal", "Right-frontal"]:
    names = set(n.replace(" ", "") for n in mne.read_vectorview_selection(sel, info=raw.info))
    for typ in ("mag", "grad"):
        regions.append([k for k, n in enumerate(meg_names) if n.replace(" ", "") in names and ch_types[meg_idx[k]] == typ])
bands = [(4, 8), (8, 13), (13, 30), (30, 40)]
def bp(seg):
    psd, f = psd_array_multitaper(seg, sf, fmin=3, fmax=41, bandwidth=4.0, verbose=False)
    return np.stack([psd[..., (f >= a) & (f < b)].mean(-1) for a, b in bands], -1)  # (n, ch, 4)
post = np.log(bp(M[:, :, win(0, 0.8)]) + 1e-12); pre = np.log(bp(M[:, :, win(-0.5, 0)]) + 1e-12)
H2 = np.concatenate([np.stack([post[:, g].mean(1) for g in regions], 1).reshape(len(M), -1),
                     np.stack([(post - pre)[:, g].mean(1) for g in regions], 1).reshape(len(M), -1)], 1)
# H3 inputs: 24 fixed mags, 1-30 Hz, 0-0.8 s
mag_names = [n for n, t in zip(raw.ch_names, ch_types) if t == "mag"]
sel24 = json.load(open(os.path.join(ROOT, "code", "mag24.json")))
r30 = raw.copy().pick(sel24).filter(1.0, 30.0)
X30 = r30.get_data() * 1e15
R = np.stack([X30[:, a:a + ns] for a in i0])[:, :, win(0, 0.8)].astype(np.float32)
del r30, X30
# S2 inputs: 50 ms channel means (baseline corrected) and 0.5 s bin means
B50 = Mb.reshape(len(M), len(meg_idx), 30, 10).mean(-1).astype(np.float16)
# EOG/ECG
eog = E[:, eog_idx]; ecg = E[:, ecg_idx]
A = []
for a, b in W + [(-0.5, 0)]:
    seg = eog[:, :, win(a, b)]
    A += [np.abs(seg).mean(-1), seg.max(-1) - seg.min(-1)]
A += [ecg.max(-1) - ecg.min(-1), np.log(ecg.var(-1) + 1e-12)]
ART = np.concatenate(A, 1)
del X, E, M, Mb, raw
t1 = time.time()
# UBM / PERM
import universal_brain as ub
proc = ub.load_processor("base", device="meg")
inp = proc(fif, starts=list(onsets + TMIN), duration=DUR)
assert inp["x"].shape[-1] == 300, inp["x"].shape
nch = inp["x"].shape[1]
res = {}
for name in ("ubm", "perm"):
    enc = ub.load_encoder("base", device="meg", progress=False).eval()
    if name == "perm":
        g = torch.Generator().manual_seed(7)
        with torch.no_grad():
            for _, p in enc.named_parameters():
                flat = p.data.view(-1); p.data.copy_(flat[torch.randperm(flat.numel(), generator=g)].view_as(p))
    zs = []
    with torch.no_grad():
        for k in range(0, len(onsets), 32):
            z = enc(x=inp["x"][k:k + 32], channel_positions=inp["channel_positions"][k:k + 32])
            zs.append(z.reshape(z.shape[0], nch, 3, -1).mean(1))  # (b, 3, D) channel-mean per time token
    res[name] = torch.cat(zs).numpy().astype(np.float32)
    del enc
t2 = time.time()
np.savez(out + ".tmp.npz", y=y, onset=onsets, head=head, H1=H1.astype(np.float32), H2=H2.astype(np.float32), R=R,
         B50=B50, ART=ART.astype(np.float32), ubm=res["ubm"], perm=res["perm"], nch=nch)
os.replace(out + ".tmp.npz", out)
print(f"{ds} {s} {r} n={len(y)} hand {t1-t0:.0f}s ubm {t2-t1:.0f}s", flush=True)
