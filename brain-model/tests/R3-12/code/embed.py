"""Embed windows from extract.py with the frozen UBM small/eeg encoder (+PERM seed 7) and HAND.

Usage: python embed.py <win.npz> <out.npz> [workers]
Each trace: the components present (E,N,Z -> C3,C4,Cz) are demeaned, upsampled 100->200 Hz,
mirror-padded 16 s each side (window samples only), MAD-scaled to EEG-like volts, then the
official processor (window at 16 s, 8 s long). Missing components are not fed.
Feature sets (token mean, 384-d):
  UBM_z / PERM_z      : Z only at Cz  (all traces)
  UBM_zC3             : Z only at C3  (position check on Z)
  UBM_3c / PERM_3c    : E,N,Z at C3,C4,Cz (3-component traces; NaN otherwise)
  UBM_3c_perm         : same x, positions permuted E->Cz, N->C3, Z->C4
  UBM_3c_allCz        : same x, all three positions = Cz
"""
import copy, os, sys, time, warnings
from multiprocessing import Pool

import numpy as np

warnings.filterwarnings("ignore")
SF_IN, SF, PAD = 100.0, 200.0, 3200          # PAD in 200-Hz samples (16 s)
NAMES = ["C3", "C4", "Cz"]                   # E, N, Z
_P = None


def _prep(sig):
    from scipy.signal import resample_poly
    s = np.asarray(sig, np.float64)
    s = s - s.mean()
    s = resample_poly(s, 2, 1)
    return np.pad(s, PAD, mode="symmetric")


def _proc(w):
    """w: (3, 800) with NaN rows for missing comps -> x (k,1600), list of comp idx."""
    global _P
    import mne, logging
    mne.set_log_level("ERROR"); logging.getLogger("neuralset").setLevel(logging.ERROR)
    if _P is None:
        import torch; torch.set_num_threads(1)
        from universal_brain import load_processor
        _P = load_processor("small", device="eeg")
    idx = [i for i in range(3) if np.isfinite(w[i]).all()]
    sig = np.stack([_prep(w[i]) for i in idx])
    mad = np.median(np.abs(sig - np.median(sig, 1, keepdims=True)), 1, keepdims=True) + 1e-12
    sig = sig / mad * 1e-5
    raw = mne.io.RawArray(sig, mne.create_info([NAMES[i] for i in idx], SF, "eeg"), verbose=False)
    raw.set_montage("standard_1020")
    inp = _P(raw, starts=[PAD / SF], duration=1600 / SF)
    return inp["x"][0].numpy().astype(np.float32), idx, inp["channel_positions"][0].numpy().astype(np.float32)


def permuted(enc, seed):
    import torch
    e = copy.deepcopy(enc)
    g = torch.Generator().manual_seed(seed)
    with torch.no_grad():
        for p in e.parameters():
            flat = p.data.view(-1)
            p.data.copy_(flat[torch.randperm(flat.numel(), generator=g)].view_as(p))
    return e.eval()


def hand(W, dist, snr):
    """HAND from Z (velocity, 1e-6 m/s) over P..P+3 s; P at sample 500."""
    from scipy.signal import butter, sosfiltfilt, welch
    sos = butter(4, 0.075, "highpass", fs=SF_IN, output="sos")
    out = []
    for w in W:
        v = w[2].astype(np.float64) * 1e-6
        v = v - v[:500].mean()
        u = np.cumsum(v) / SF_IN
        u = sosfiltfilt(sos, u)
        vf = sosfiltfilt(sos, v)
        vs, us = vf[500:800], u[500:800]
        r = np.sum(vs ** 2) / (np.sum(us ** 2) + 1e-30)
        tau_c = 2 * np.pi / np.sqrt(r + 1e-30)
        pd_ = np.max(np.abs(us))
        pv = np.max(np.abs(v[500:800]))
        f, p = welch(v[500:800], fs=SF_IN, nperseg=128)
        hi = p[(f >= 5) & (f <= 15)].sum(); lo = p[(f >= 0.5) & (f <= 3)].sum() + 1e-40
        m = (f >= 1) & (f <= 20)
        slope = np.polyfit(np.log10(f[m]), np.log10(p[m] + 1e-40), 1)[0]
        out.append([np.log10(tau_c), np.log10(pd_ + 1e-30), np.log10(pv + 1e-30),
                    np.log10(hi / lo + 1e-30), slope])
    H = np.array(out)
    return np.column_stack([H, np.log10(snr), np.log10(np.maximum(dist, 0.5))])


HAND_COLS = ["log_tau_c", "log_Pd", "log_peakv", "log_corner_ratio", "spec_slope", "log_snr", "log_dist"]


def encode(enc, xs, poss, bs=256):
    import torch
    outs = []
    with torch.no_grad():
        for i in range(0, len(xs), bs):
            x = torch.from_numpy(np.stack(xs[i:i + bs])); p = torch.from_numpy(np.stack(poss[i:i + bs]))
            outs.append(enc(x=x, channel_positions=p).mean(dim=1).float().numpy())
    return np.concatenate(outs) if outs else np.zeros((0, 384), np.float32)


def main(win, out, workers=4):
    import torch
    import zlib
    d0 = np.load(win, allow_pickle=False)
    net = str(d0["net"][0]) if len(d0["net"]) else "NC"
    mt = {"NC": "D", "SC": "l"}[net]
    p_keep = float(os.environ.get(f"SAMPLE_P_{net}", "1.0"))
    # cap implemented per event (seeded hash), all 3-comp traces of the kept magnitude type retained
    selev = np.array([zlib.crc32(e.encode()) / 2**32 < p_keep for e in d0["event_id"]], bool)
    keep = (d0["mag_type"] == mt) & (selev | ((d0["ncomp"] == 3) & (net == "NC")))
    if os.environ.get("BB_ONLY"):
        keep &= np.isin(d0["instrument"], ["HH", "BH"])
    d = {k: d0[k][keep] for k in d0.files}
    d["sel"] = selev[keep]
    W = d["W"]
    n = len(W)
    t0 = time.time()
    with Pool(workers) as pool:
        res = pool.map(_proc, list(W), chunksize=16)
    print(f"{win}: processed {n} in {time.time() - t0:.0f}s", flush=True)
    # reference positions for C3, C4, Cz from any 3-comp trace (montage is fixed)
    ref = None
    for x, idx, pos in res:
        if idx == [0, 1, 2]:
            ref = pos; break
    if ref is None:
        _, _, ref = _proc(np.random.default_rng(0).standard_normal((3, 800)))
    Cz, C3 = ref[2], ref[0]
    xz = [x[idx.index(2)][None] for x, idx, _ in res]
    pz = [Cz[None] for _ in res]
    pc3 = [C3[None] for _ in res]
    three = np.array([idx == [0, 1, 2] for _, idx, _ in res])
    x3 = [res[i][0] for i in np.where(three)[0]]
    p3 = [ref for _ in x3]
    # E row gets Cz, N row gets C3, Z row gets C4
    p3perm = [np.stack([ref[2], ref[0], ref[1]]) for _ in x3]
    p3cz = [np.stack([ref[2]] * 3) for _ in x3]
    torch.set_num_threads(workers)
    from universal_brain import load_encoder
    base = load_encoder("small", device="eeg", progress=False).eval()
    perm = permuted(base, 7)
    F = {}
    t0 = time.time()
    F["UBM_z"] = encode(base, xz, pz); F["PERM_z"] = encode(perm, xz, pz)
    F["UBM_zC3"] = encode(base, xz, pc3)
    def full(a):
        o = np.full((n, 384), np.nan, np.float32); o[three] = a; return o
    F["UBM_3c"] = full(encode(base, x3, p3)); F["PERM_3c"] = full(encode(perm, x3, p3))
    F["UBM_3c_perm"] = full(encode(base, x3, p3perm)); F["UBM_3c_allCz"] = full(encode(base, x3, p3cz))
    print(f"  encoded in {time.time() - t0:.0f}s", flush=True)
    F["HAND"] = hand(W, d["distance_km"].astype(float), d["snr_z"].astype(float))
    meta = {k: d[k] for k in d if k != "W"}
    tmp = out + ".tmp.npz"
    np.savez_compressed(tmp, **F, **meta, three=three, hand_cols=np.array(HAND_COLS))
    os.replace(tmp, out)


if __name__ == "__main__":
    a = sys.argv[1:]
    main(a[0], a[1], int(a[2]) if len(a) > 2 else 4)
