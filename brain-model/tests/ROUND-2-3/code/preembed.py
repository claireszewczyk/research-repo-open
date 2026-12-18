"""Cache embeddings for mouse windows and their variants (compute only; no probe or metric)."""
import numpy as np
import analysis as A
from r2lib import WORK, phase_randomise, preprocess_1ch
M = np.load(f"{WORK}/mouse.npz")
A.feats("mouse", M["x"], M["pos"])
A.feats("mouse_surrogate", phase_randomise(M["x"], seed=0), M["pos"], ["UBM", "HAND"])
A.feats("mouse_reversed", np.ascontiguousarray(M["x"][..., ::-1]), M["pos"], ["UBM"])
_, oz = preprocess_1ch(np.random.default_rng(1).standard_normal(128 * 40), 128, [0.0], ch="Oz")
A.feats("mouse_oz", M["x"], np.repeat(oz[:1], len(M["x"]), 0), ["UBM"])
for k in ["0.5", "2", "3"]:
    Wz = np.load(f"{WORK}/mouse_warp{k}.npz"); A.feats(f"mouse_warp{k}", Wz["x"], Wz["pos"], ["UBM", "HAND"])
P = np.load(f"{WORK}/phantom.npz"); A.feats("phantom", P["x"], P["pos"], ["UBM", "HAND"])
print("PREEMBED_DONE")
