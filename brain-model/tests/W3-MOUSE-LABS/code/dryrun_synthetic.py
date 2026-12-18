"""Dry run: synthetic mouse/rat arrays with the real shapes; checks analysis.py end to end (NNULL=3)."""
import os, sys, numpy as np
W = os.environ["WORK"]; os.makedirs(W, exist_ok=True)
rng = np.random.default_rng(0); n_m, per = 30, 120
y = rng.choice(3, n_m * per, p=[.45, .47, .08]); g = np.repeat([f"sub-{i:03d}" for i in range(n_m)], per)
lab = np.repeat([f"lab_{i % 5 + 1}" for i in range(n_m)], per); t = np.arange(1024) / 128
amp = np.array([1.0, 3.0, 1.5])[y][:, None]
eeg = rng.standard_normal((len(y), 1024)) * 20 + amp * 30 * np.sin(2 * np.pi * np.where(y == 2, 7, 2)[:, None] * t)
emg = rng.standard_normal((len(y), 1024)) * np.array([3, 1, .5])[y][:, None]
np.savez(f"{W}/mouse.npz", y=y, sub=g, lab=lab, run=np.zeros(len(y), int), trans=(rng.random(len(y)) < .15).astype(int),
         eeg_raw=eeg.astype(np.float32), emg_raw=emg.astype(np.float32))
sys.path.insert(0, "code"); from w3lib import hand_eeg, hand_emg, SWEEP
np.save(f"{W}/mouse_hand_eeg.npy", hand_eeg(eeg, 128.)); np.save(f"{W}/mouse_hand_emg.npy", hand_emg(emg, 128.))
for pos in SWEEP: np.save(f"{W}/emb_mouse_ubm_{pos}.npy", rng.standard_normal((len(y), 16)) + y[:, None] * .3)
np.save(f"{W}/emb_mouse_perm_Cz.npy", rng.standard_normal((len(y), 16))); np.save(f"{W}/emb_mouse_ubm2ch_Cz.npy", rng.standard_normal((len(y), 32)))
ry = rng.choice(2, 6 * 100); rg = np.repeat([f"sub-{i:02d}" for i in range(6)], 100)
reeg = rng.standard_normal((len(ry), 1024)) * 20 + (ry[:, None] * 2 + 1) * 30 * np.sin(2 * np.pi * 2 * t)
np.savez(f"{W}/rat.npz", y=ry, sub=rg); np.save(f"{W}/rat_hand_eeg.npy", hand_eeg(reeg, 128.))
np.save(f"{W}/emb_rat_ubm_Cz.npy", rng.standard_normal((len(ry), 16))); np.save(f"{W}/emb_rat_perm_Cz.npy", rng.standard_normal((len(ry), 16)))
print("synthetic ready")
