"""D3 fix: recompute HAND-full series (float32) for A subjects extracted before the dtype fix. No UBM."""
import sys, os, numpy as np, mne
sys.path.insert(0, os.path.dirname(__file__)); import lib, extract
mne.set_log_level("ERROR")
for sub in sys.argv[1:]:
    for r in range(1, 21):
        p = f"{lib.CACHE}/A/{sub}/run-{r:02d}.npz"; d = dict(np.load(p))
        if d["hf_lf"].dtype == np.float32 and np.isfinite(d["hf_lf"]).all(): continue
        base = f"ds004408/{sub}/eeg/{sub}_task-listening_run-{r:02d}_eeg"; loc = f"DATA_DIR/w6/data/raw/{base}"
        for ext in (".vhdr", ".vmrk", ".eeg"): extract.fetch(base + ext, loc + ext)
        raw = mne.io.read_raw_brainvision(loc + ".vhdr", preload=True); raw.pick("eeg")
        raw.set_eeg_reference("average", projection=False); raw.filter(0.1, None, fir_design="firwin"); raw.resample(lib.FS)
        hf = lib.hand_series(raw.get_data() * 1e6, lib.FS)
        d["hf_lf"], d["hf_env"] = hf["lf"].astype(np.float32), hf["env"].astype(np.float32)
        lib.atomic_savez(p, **d)
        for ext in (".vhdr", ".vmrk", ".eeg"): os.remove(loc + ext)
        print(sub, r, "ok", flush=True)
