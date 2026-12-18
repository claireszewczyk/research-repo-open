"""build_base.py <lab> <unit> [src]: EXPLORATORY (deviation D5 E-a). UBM-base and PERM-base (seed 7) token-mean
embeddings for <=60 of the night's already-cached epochs (deterministic subset), one central 8-s window
(onset+11 s), 35 Hz low-pass as in the primary pipeline. Writes WORK_BASE/<lab>/<unit>.npz."""
import os, sys, time, zlib
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import w3lib as L  # noqa: E402
import build as B  # noqa: E402

WB = f"{L.DATA}/work_w3_base"


def main(lab, unit, src=None):
    t0 = time.time()
    out = f"{WB}/{lab}/{unit}.npz"
    os.makedirs(os.path.dirname(out), exist_ok=True)
    if os.path.exists(out):
        return
    z = np.load(f"{L.WORK}/{lab}/{unit}.npz")
    n = len(z["y"])
    rng = np.random.default_rng(zlib.crc32(f"base/{lab}/{unit}".encode()))
    rows = np.sort(rng.choice(n, min(60, n), replace=False))
    fn, pdir = B.LOADERS[lab]
    night = fn(unit, src if lab == "HMC" else pdir)
    on = z["onset"][rows]
    assert np.allclose(night.onsets[z["epoch_idx"][rows]], on)
    import torch, universal_brain as ub
    torch.set_num_threads(int(os.environ.get("NTHREADS", "4")))
    proc = ub.load_processor("base", device="eeg")
    raw = L.make_raw(L.mne_lowpass(night.eeg, night.fs, L.LP_HZ), night.fs)
    o = proc(raw, starts=[float(s) for s in on + 11.0], duration=8.0)
    x, pos = o["x"].float(), o["channel_positions"].float()
    enc = ub.load_encoder("base", device="eeg", progress=False).eval()
    res = {}
    for tag, e in (("base", enc), ("permbase", L.permuted(enc, L.PERM_SEED).eval())):
        tm = []
        with torch.no_grad():
            for i in range(0, len(x), 16):
                tm.append(e(x=x[i:i + 16], channel_positions=pos[i:i + 16]).float().mean(1).numpy())
        res[tag] = np.concatenate(tm)
    if not all(np.isfinite(v).all() for v in res.values()):
        raise RuntimeError("non-finite")
    L.atomic_savez(out, rows=rows, y=z["y"][rows], **res)
    print("saved", lab, unit, res["base"].shape, f"{time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
