"""build.py <lab> <unit> [src] [--dry]: one fresh process per night (W5 trained head cross-lab sleep).
Loads one night with W3's loaders, picks <=120 epochs (proportional stage-stratified, pre-registered §2),
computes W3 HAND (390, 35 Hz LP) over the whole night, and UBM-base + PERM-base (seed 7) token sequences
(64 x 768, float16) for one 8-s window at onset+11 s, 35 Hz LP. Writes WORK/<lab>/<unit>{.npz,_base.npy,_perm.npy}."""
import os, sys, time, zlib
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import w3lib as L  # noqa: E402

D = L.DATA
WORK = f"{D}/work_w5th"
LOADERS = {"BOAS": (L.load_boas, f"{D}/ds005555"), "ZAN": (L.load_zan, f"{D}/ds007181"),
           "SURREY": (L.load_surrey, f"{D}/ds005207"), "HMC": (L.load_hmc, None)}
MAXEP, WIN_OFF, WIN = 120, 11.0, 8.0


def allocate(counts, n):
    """Largest-remainder proportional allocation of n over stages, >=1 per present stage."""
    counts = np.asarray(counts, float); tot = counts.sum()
    if n >= tot:
        return counts.astype(int)
    q = counts / tot * n
    a = np.floor(q).astype(int)
    for i in np.argsort(-(q - a), kind="stable")[: n - a.sum()]:
        a[i] += 1
    for s in np.where((counts > 0) & (a == 0))[0]:   # at least one per present stage, taken from the largest
        a[np.argmax(a)] -= 1; a[s] = 1
    return np.minimum(a, counts.astype(int))


def select_epochs(night):
    dur = night.eeg.shape[1] / night.fs
    scored = (night.stages >= 0) & (night.onsets >= 0) & (night.onsets + 30 <= dur)
    elig = scored & (night.onsets + WIN_OFF + WIN <= dur)
    rng = np.random.default_rng(zlib.crc32(f"w5th/{night.lab}/{night.unit}".encode()))
    cnt = np.bincount(night.stages[elig], minlength=5)
    alloc = allocate(cnt, min(MAXEP, int(elig.sum())))
    idx = []
    for s in range(5):
        pool = np.where(elig & (night.stages == s))[0]
        if alloc[s]:
            idx.extend(rng.choice(pool, alloc[s], replace=False))
    return np.sort(np.array(idx, int)), scored


def save_npy(path, arr):
    tmp = path + ".tmp.npy"; np.save(tmp, arr); os.replace(tmp, path)


def build(lab, unit, src=None, dry=False):
    t0 = time.time()
    out = f"{WORK}/{lab}/{unit}.npz"
    os.makedirs(os.path.dirname(out), exist_ok=True)
    if os.path.exists(out) and not dry:
        print("exists", out); return
    fn, pdir = LOADERS[lab]
    night = fn(unit, src if lab == "HMC" else pdir)
    idx, scored = select_epochs(night)
    if dry:
        idx = idx[:10]
    X, names, ok = L.hand_features(night, lowpass=True)
    H, hn = L.hand_full(X, names, scored & ok)
    on = night.onsets[idx]
    import torch, universal_brain as ub
    torch.set_num_threads(int(os.environ.get("NTHREADS", "2")))
    proc = ub.load_processor("base", device="eeg")
    raw = L.make_raw(L.mne_lowpass(night.eeg, night.fs, L.LP_HZ), night.fs)
    o = proc(raw, starts=[float(s) for s in on + WIN_OFF], duration=WIN)
    x, pos = o["x"].float(), o["channel_positions"].float()
    enc = ub.load_encoder("base", device="eeg", progress=False).eval()
    toks = {}
    for tag, e in (("base", enc), ("perm", L.permuted(enc, L.PERM_SEED).eval())):
        tl = []
        with torch.no_grad():
            for i in range(0, len(x), 32):
                tl.append(e(x=x[i:i + 32], channel_positions=pos[i:i + 32]).float().numpy())
        t = np.concatenate(tl)
        if not np.isfinite(t).all():
            raise RuntimeError(f"non-finite {tag}")
        toks[tag] = t.astype(np.float16)
    first = night.onsets[scored].min()
    meta = dict(y=night.stages[idx], onset=on, t_hours=(on - first) / 3600.0, epoch_idx=idx, hand=H[idx].astype(np.float32),
                hand_names=np.array(hn), lab=np.array(lab), unit=np.array(unit), n_scored=np.array(int(scored.sum())),
                stage_counts_night=np.bincount(night.stages[scored], minlength=5),
                hmc_lp=np.array(night.meta.get("hmc_lp", "na")), sfreq=np.array(night.meta["sfreq"]),
                proc_rms=np.sqrt((x.numpy() ** 2).mean(-1)))
    if not np.isfinite(meta["hand"]).all():
        raise RuntimeError("non-finite hand")
    if dry:
        print({k: getattr(v, "shape", v) for k, v in meta.items()}, toks["base"].shape, "y", meta["y"], round(time.time() - t0, 1))
        return
    save_npy(f"{WORK}/{lab}/{unit}_base.npy", toks["base"])
    save_npy(f"{WORK}/{lab}/{unit}_perm.npy", toks["perm"])
    L.atomic_savez(out, **meta)   # written last = completion marker
    print("saved", lab, unit, toks["base"].shape, np.bincount(meta["y"], minlength=5), f"{time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    lab, unit = sys.argv[1], sys.argv[2]
    src = sys.argv[3] if len(sys.argv) > 3 and not sys.argv[3].startswith("--") else None
    build(lab, unit, src, dry="--dry" in sys.argv)
