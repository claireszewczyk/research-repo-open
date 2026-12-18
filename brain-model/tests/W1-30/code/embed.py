"""Turn V(q) curves into UBM / PERM / HAND / raw features for one lab+variant.

Usage: embed.py <npz_dir> <lab> <variant> <out.npz> [workers]
Each 64-pt (or 32-pt) curve -> cubic-spline to 1600 samples -> one 8-s window at 200 Hz on Cz,
mirror-padded 16 s each side -> official UBM processor (window at 16 s) -> encoders.
"""
import copy, glob, json, os, sys, time, warnings
from multiprocessing import Pool

import numpy as np

warnings.filterwarnings("ignore")
SF, WIN, PAD = 200.0, 1600, 3200


def to_signal(curve):
    from scipy.interpolate import CubicSpline
    g = np.linspace(0, 1, len(curve))
    sig = CubicSpline(g, curve)(np.linspace(0, 1, WIN))
    return np.pad(sig, PAD, mode="symmetric")


_P = None


def _proc(curve):
    global _P
    import mne, logging
    mne.set_log_level("ERROR"); logging.getLogger("neuralset").setLevel(logging.ERROR)
    if _P is None:
        import torch; torch.set_num_threads(1)
        from universal_brain import load_processor
        _P = load_processor("small", device="eeg")
    raw = mne.io.RawArray(to_signal(curve)[None, :], mne.create_info(["Cz"], SF, "eeg"), verbose=False)
    raw.set_montage("standard_1020")
    inp = _P(raw, starts=[PAD / SF], duration=WIN / SF)
    return inp["x"][0].numpy().astype(np.float32), inp["channel_positions"][0].numpy().astype(np.float32)


def hand_features(x, curve, qgrid, dur):
    """round-1 9 feats on preprocessed window + 5 battery feats on raw curve + DUR = 15."""
    from scipy import signal, stats
    xx = np.asarray(x, np.float64)
    f, p = signal.welch(xx, fs=SF, nperseg=400, axis=-1)
    bands = [(0.5, 4), (4, 8), (8, 13), (13, 30), (30, 75)]
    tot = p[..., (f >= 0.5) & (f <= 75)].sum(-1) + 1e-12
    feats = [np.log(p[..., (f >= lo) & (f < hi)].sum(-1) / tot + 1e-12) for lo, hi in bands]
    feats += [np.log(xx.var(-1) + 1e-12), np.log(np.abs(np.diff(xx, axis=-1)).mean(-1) + 1e-12),
              stats.skew(xx, axis=-1), stats.kurtosis(xx, axis=-1)]
    r1 = np.nan_to_num(np.stack(feats, -1).mean(1))            # (N, 9)
    dv = np.abs(np.gradient(curve, qgrid, axis=1))
    bat = np.stack([curve.mean(1), curve[:, -1] - curve[:, 0], curve.std(1), dv.max(1),
                    dv.argmax(1) / (curve.shape[1] - 1)], 1)
    return np.concatenate([r1, bat, np.asarray(dur, float)[:, None]], 1)


def permuted(enc, seed):
    import torch
    e = copy.deepcopy(enc)
    g = torch.Generator().manual_seed(seed)
    with torch.no_grad():
        for p in e.parameters():
            flat = p.data.view(-1)
            p.data.copy_(flat[torch.randperm(flat.numel(), generator=g)].view_as(p))
    return e.eval()


def main(npz_dir, lab, variant, out, workers=4):
    import torch
    VAR = {"main": (0.10, 0.60), "k2": (0.05, 0.45), "k5": (0.10, 0.60)}
    files = sorted(glob.glob(os.path.join(npz_dir, f"{lab}_*.npz")))
    C, soh, cyc, dur, cell = [], [], [], [], []
    for f in files:
        d = np.load(f, allow_pickle=False)
        ok = d[f"ok_{variant}"]
        C.append(d[f"curve_{variant}"][ok]); soh.append(d["soh"][ok]); cyc.append(d["cycle"][ok])
        dur.append(d["dur"][ok]); cell += [str(d["cell"])] * int(ok.sum())
    C = np.concatenate(C); soh = np.concatenate(soh); cyc = np.concatenate(cyc); dur = np.concatenate(dur)
    cell = np.array(cell)
    t0 = time.time()
    with Pool(workers) as pool:
        res = pool.map(_proc, list(C), chunksize=32)
    X = np.stack([r[0] for r in res]); pos = np.stack([r[1] for r in res])
    print(f"{lab}/{variant}: processed {len(X)} windows in {time.time() - t0:.0f}s", flush=True)
    torch.set_num_threads(4)
    from universal_brain import load_encoder
    base = load_encoder("small", device="eeg", progress=False).eval()
    feats = {}
    for name, seed in (("UBM", None), ("PERM0", 0), ("PERM1", 1), ("PERM2", 2)):
        enc = base if seed is None else permuted(base, seed)
        outs = []
        t0 = time.time()
        with torch.no_grad():
            for i in range(0, len(X), 256):
                tok = enc(x=torch.from_numpy(X[i:i + 256]), channel_positions=torch.from_numpy(pos[i:i + 256]))
                outs.append(tok.mean(dim=1).float().numpy())
        feats[name] = np.concatenate(outs)
        print(f"  {name}: {time.time() - t0:.0f}s", flush=True)
        if seed is not None:
            del enc
    lo, hi = VAR[variant]
    qgrid = np.linspace(lo, hi, C.shape[1])
    feats["HAND"] = hand_features(X, C, qgrid, dur)
    tmp = out + ".tmp.npz"
    np.savez_compressed(tmp, **feats, RAW=C, soh=soh, cycle=cyc, dur=dur, cell=cell,
                        xstd=X.std(-1)[:, 0], lab=np.array(lab), variant=np.array(variant))
    os.replace(tmp, out)


if __name__ == "__main__":
    a = sys.argv[1:]
    main(a[0], a[1], a[2], a[3], int(a[4]) if len(a) > 4 else 4)
