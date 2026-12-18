"""Check proc_lib reproduces the official processor (both past-run harnesses)."""
import sys, numpy as np, mne, json
sys.path.insert(0, "DATA_DIR/check/code"); import proc_lib as P
import universal_brain as ub
proc = ub.load_processor("small", device="eeg"); rng = np.random.default_rng(0)
res = {}
# concat harness, 16 ch x 400 samples, 40 windows, 200 Hz
CH = ["T7","C5","C3","C1","Cz","C2","C4","C6","T8","TP7","CP5","CP3","CP1","CPz","CP2","CP4"]
W = (np.cumsum(rng.standard_normal((40, 16, 400)), -1) * 0.1 + rng.standard_normal((40, 16, 400))).astype(np.float32)
data = np.concatenate(list(W * 20e-6), -1).astype(np.float64)
raw = mne.io.RawArray(data, mne.create_info(CH, 200.0, "eeg"), verbose=False); raw.set_montage("standard_1020")
off = proc(raw, starts=[i * 2.0 for i in range(40)], duration=2.0)["x"].numpy()
mine = P.process_concat(W * 20e-6, 200.0, chunk=40, seed=0)  # one chunk; order irrelevant? no -> use identity
# identity order: emulate by concatenating in natural order
d = P.filter_rec(data, 200.0, P.DEFAULT); mine = P.scale_and_cut(d, [i * 400 for i in range(40)], 400, P.DEFAULT)
res["concat_maxabs"] = float(np.abs(off - mine).max()); res["concat_rms_off"] = float(off.std())
# isolated harness at 1000 Hz input (tests resample path), 1 ch
x = np.cumsum(rng.standard_normal(1000 * 8)) * 1e-6
xp = np.pad(x, 16000, mode="symmetric")
raw = mne.io.RawArray(xp[None], mne.create_info(["Cz"], 1000.0, "eeg"), verbose=False); raw.set_montage("standard_1020")
off = proc(raw, starts=[16.0], duration=8.0)["x"].numpy()[0]
mine = P.process_isolated(x[None, None], 1000.0)[0]
res["isolated_1000Hz_maxabs"] = float(np.abs(off - mine).max()); res["shape"] = [list(off.shape), list(mine.shape)]
pos = proc(raw, starts=[16.0], duration=8.0)["channel_positions"].numpy()[0]
res["pos_match"] = bool(np.allclose(pos, P.positions(["Cz"])))
res["pos_Cz"] = pos.tolist()
print(json.dumps(res, indent=1)); json.dump(res, open("DATA_DIR/check/results/verify_equivalence.json", "w"), indent=1)
