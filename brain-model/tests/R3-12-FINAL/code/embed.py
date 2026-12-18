"""Embed windows from extract.py with the frozen UBM small/eeg encoder (+PERM seed 7) and HAND.

Usage: python embed.py <win.npz> <out.npz> [workers]
Each trace: components demeaned, upsampled 100->200 Hz, mirror-padded 16 s each side
(window samples only), MAD-scaled to EEG-like volts, then the official processor
(window at 16 s, 8 s long). Same preprocessing as R3-12 code/embed.py.
Feature sets (token mean, 384-d):
  UBM_z / PERM_z   : Z only at Cz            (primary, as in R3-12's primary)
  UBM_3c / PERM_3c : E,N,Z at C3,C4,Cz       (secondary)
Env CAP_P (default 1.0): keep an event if crc32(event_id)/2^32 < CAP_P (CPU cap, label-blind).
"""
import copy, os, sys, time, warnings, zlib
from multiprocessing import Pool

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hand import hand, BASE_COLS, RATIO_COLS  # noqa: E402

warnings.filterwarnings("ignore")
SF, PAD = 200.0, 3200
NAMES = ["C3", "C4", "Cz"]
_P = None


def _prep(sig):
    from scipy.signal import resample_poly
    s = np.asarray(sig, np.float64)
    s = s - s.mean()
    s = resample_poly(s, 2, 1)
    return np.pad(s, PAD, mode="symmetric")


def _proc(w):
    """w: (3, 800) -> x (3, 1600) processed, channel positions (3, d)."""
    global _P
    import mne, logging
    mne.set_log_level("ERROR"); logging.getLogger("neuralset").setLevel(logging.ERROR)
    if _P is None:
        import torch; torch.set_num_threads(1)
        from universal_brain import load_processor
        _P = load_processor("small", device="eeg")
    sig = np.stack([_prep(w[i]) for i in range(3)])
    mad = np.median(np.abs(sig - np.median(sig, 1, keepdims=True)), 1, keepdims=True) + 1e-12
    sig = sig / mad * 1e-5
    raw = mne.io.RawArray(sig, mne.create_info(NAMES, SF, "eeg"), verbose=False)
    raw.set_montage("standard_1020")
    inp = _P(raw, starts=[PAD / SF], duration=1600 / SF)
    return inp["x"][0].numpy().astype(np.float32), inp["channel_positions"][0].numpy().astype(np.float32)


def permuted(enc, seed):
    import torch
    e = copy.deepcopy(enc)
    g = torch.Generator().manual_seed(seed)
    with torch.no_grad():
        for p in e.parameters():
            flat = p.data.view(-1)
            p.data.copy_(flat[torch.randperm(flat.numel(), generator=g)].view_as(p))
    return e.eval()


def encode(enc, x, pos, bs=256):
    import torch
    outs = []
    with torch.no_grad():
        for i in range(0, len(x), bs):
            outs.append(enc(x=torch.from_numpy(x[i:i + bs]), channel_positions=torch.from_numpy(pos[i:i + bs]))
                        .mean(dim=1).float().numpy())
    return np.concatenate(outs) if outs else np.zeros((0, 384), np.float32)


def main(win, out, workers=4):
    import torch
    d0 = np.load(win, allow_pickle=False)
    p_keep = float(os.environ.get("CAP_P", "1.0"))
    keep = np.array([zlib.crc32(e.encode()) / 2 ** 32 < p_keep for e in d0["event_id"]], bool)
    d = {k: d0[k][keep] for k in d0.files}
    W = d["W"]; n = len(W)
    t0 = time.time()
    with Pool(workers) as pool:
        res = pool.map(_proc, list(W), chunksize=16)
    print(f"{win}: processed {n} in {time.time() - t0:.0f}s", flush=True)
    X3 = np.stack([r[0] for r in res]) if n else np.zeros((0, 3, 1600), np.float32)
    ref = res[0][1] if n else _proc(np.random.default_rng(0).standard_normal((3, 800)))[1]
    P3 = np.repeat(ref[None], n, 0)
    Xz = X3[:, 2:3].copy(); Pz = P3[:, 2:3].copy()
    torch.set_num_threads(workers)
    from universal_brain import load_encoder
    base = load_encoder("small", device="eeg", progress=False).eval()
    perm = permuted(base, 7)
    F = {}
    t0 = time.time()
    F["UBM_z"] = encode(base, Xz, Pz); F["PERM_z"] = encode(perm, Xz, Pz)
    print(f"  z encoded in {time.time() - t0:.0f}s", flush=True)
    if os.environ.get("NO3C") is None:
        F["UBM_3c"] = encode(base, X3, P3); F["PERM_3c"] = encode(perm, X3, P3)
        print(f"  3c encoded in {time.time() - t0:.0f}s", flush=True)
    B, R = hand(W, d["distance_km"].astype(float), d["snr_z"].astype(float), d["depth_km"].astype(float))
    meta = {k: d[k] for k in d if k != "W"}
    tmp = out + ".tmp.npz"
    np.savez_compressed(tmp, **F, **meta, HAND_BASE=B, HAND_RATIO=R,
                        base_cols=np.array(BASE_COLS), ratio_cols=np.array(RATIO_COLS))
    os.replace(tmp, out)
    print(f"{out}: done, {n} traces", flush=True)


if __name__ == "__main__":
    a = sys.argv[1:]
    main(a[0], a[1], int(a[2]) if len(a) > 2 else 4)
