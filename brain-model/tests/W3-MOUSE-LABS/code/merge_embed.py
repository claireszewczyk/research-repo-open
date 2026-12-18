"""Merge per-animal parts and cache embeddings once (one item per process call).
Usage: merge_embed.py merge_mouse | mouse_ubm_<POS> | mouse_perm_Cz | mouse_ubm2ch_Cz | merge_rat | rat_ubm_Cz | rat_perm_Cz | hand"""
import glob, os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from w3lib import WORK, POS_PRIMARY, POS_EMG, PERM_SEED, embed, posvec, hand_eeg, hand_emg

item = sys.argv[1]; T0 = time.time()


def save(name, arr):
    p = f"{WORK}/{name}.npy"; np.save(p + ".tmp.npy", arr); os.replace(p + ".tmp.npy", p)
    print(name, arr.shape, f"{time.time() - T0:.0f}s", "finite", bool(np.isfinite(arr).all()), "sd", float(arr.std()), flush=True)


if item == "merge_mouse":
    parts = sorted(p for p in glob.glob(f"{WORK}/mouse_parts/sub-*.npz") if "tmp" not in p and "SYN" not in p)
    Z = [np.load(p) for p in parts]
    cols = ["x1", "x2", "eeg_raw", "emg_raw", "y", "trans", "run", "t0", "sub", "lab"]
    np.savez(f"{WORK}/mouse.npz", **{c: np.concatenate([z[c] for z in Z]) for c in cols},
             n_candidates=np.array([int(z["n_candidates"]) for z in Z]), part_subs=np.array([os.path.basename(p)[:-4] for p in parts]))
    print("merged", len(parts))
elif item == "hand":
    for sp in ["mouse", "rat"]:
        if not os.path.exists(f"{WORK}/{sp}.npz"): continue
        M = np.load(f"{WORK}/{sp}.npz")
        save(f"{sp}_hand_eeg", hand_eeg(M["eeg_raw"], 128.0))
        if sp == "mouse": save("mouse_hand_emg", hand_emg(M["emg_raw"], 128.0))
elif item.startswith("mouse_") or item.startswith("rat_"):
    sp, kind, pos = item.split("_")
    M = np.load(f"{WORK}/{sp}.npz")
    if kind == "ubm2ch":
        x = M["x2"]; save(f"emb_{item}", embed(x, posvec([pos, POS_EMG], len(x)), per_channel=True))
    else:
        x = M["x1"]; save(f"emb_{item}", embed(x, posvec([pos], len(x)), perm=PERM_SEED if kind == "perm" else None))
