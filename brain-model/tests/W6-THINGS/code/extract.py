"""Per-subject feature extraction (run in a fresh process per subject).
usage: extract.py SUB hand | extract.py SUB ubm SIZE {real,perm} [eog]"""
import os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tcommon as T


def save(path, arr):
    tmp = path + ".tmp.npy"
    np.save(tmp, arr)
    os.replace(tmp, path)


def main():
    sub, mode = sys.argv[1], sys.argv[2]
    os.makedirs(T.CACHE, exist_ok=True)
    ev = T.read_events(sub)
    meta = f"{T.CACHE}/sub-{sub}_meta.npz"
    if not os.path.exists(meta):
        np.savez(meta + ".tmp.npz", **ev)
        os.replace(meta + ".tmp.npz", meta)
    t0 = time.time()
    if mode == "hand":
        raw_all = T.load_raw(sub)
        allch = [c for c in raw_all.ch_names if c != "Cz"]
        out = f"{T.CACHE}/sub-{sub}_HAND32.npy"
        if not os.path.exists(out):
            save(out, T.hand_features(raw_all.copy().pick(T.CH32), ev["onset"]))
        out = f"{T.CACHE}/sub-{sub}_HAND63.npy"
        if not os.path.exists(out):
            save(out, T.hand_features(raw_all.copy().pick(allch), ev["onset"]))
        out = f"{T.CACHE}/sub-{sub}_HAND32eog.npy"
        if not os.path.exists(out):
            save(out, T.hand_features(T.eog_regress(raw_all, T.CH32), ev["onset"]))
    else:
        import torch
        torch.set_num_threads(4)
        from universal_brain import load_encoder, load_processor
        size, kind = sys.argv[3], sys.argv[4]
        eog = len(sys.argv) > 5 and sys.argv[5] == "eog"
        name = f"{T.CACHE}/sub-{sub}_UBM-{size}-{kind}{'-eog' if eog else ''}.npy"
        if os.path.exists(name):
            print("exists", name); return
        raw_all = T.load_raw(sub)
        raw = T.eog_regress(raw_all, T.CH32) if eog else raw_all.copy().pick(T.CH32)
        raw.set_montage("standard_1020")
        assert raw.ch_names == T.CH32
        starts, win, patch = T.window_plan(ev, rec_end=raw.times[-1])
        assert (win >= 0).all() and patch.min() >= 2 and patch.max() <= 14
        assert starts.min() >= 0 and starts.max() + 8 <= raw.times[-1]
        inputs = load_processor(size, device="eeg")(raw, starts=list(starts), duration=8.0)
        enc = load_encoder(size, device="eeg", progress=False).eval()
        if kind == "perm":
            enc = T.permuted(enc, T.PERM_SEED)
        feats = T.ubm_stim_features(enc, inputs, win, patch, len(T.CH32))
        save(name, feats)
    print(f"sub-{sub} {' '.join(sys.argv[2:])} done in {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
