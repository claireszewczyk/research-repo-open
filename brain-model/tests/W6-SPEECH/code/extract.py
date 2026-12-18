"""Per-subject EEG extraction (run in a fresh process per subject).
usage: extract.py A sub-001 | extract.py B HK001
Saves per recording: HAND series (32 ch), HAND-full series (all EEG ch), artifact proxy series,
UBM per-time tokens for small/base and PERM-small/PERM-base. Raw files are deleted afterwards."""
import sys, os, json, subprocess, numpy as np, mne
from scipy import signal
from scipy.optimize import linear_sum_assignment
sys.path.insert(0, os.path.dirname(__file__)); import lib
mne.set_log_level("ERROR")

CH32 = ['Fp1', 'Fp2', 'AF3', 'AF4', 'F7', 'F3', 'Fz', 'F4', 'F8', 'FC5', 'FC1', 'FC2', 'FC6', 'T7', 'C3', 'Cz', 'C4', 'T8',
        'CP5', 'CP1', 'CP2', 'CP6', 'P7', 'P3', 'Pz', 'P4', 'P8', 'PO3', 'PO4', 'O1', 'Oz', 'O2']
FRONT = ['Fp1', 'Fp2', 'AF3', 'AF4']; TEMP = ['T7', 'T8']
ENCS = [("small", None), ("base", None), ("small", lib.PERM_SEED), ("base", lib.PERM_SEED)]
S3 = "https://s3.amazonaws.com/openneuro.org"


def fetch(key, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if not os.path.exists(dst):
        subprocess.run(["curl", "-s", "--retry", "4", "-o", dst + ".part", f"{S3}/{key}"], check=True)
        os.replace(dst + ".part", dst)
    return dst


def biosemi_map():
    """Nearest BioSemi-128 electrode (angular, one-to-one) for each CH32 name."""
    bs = mne.channels.make_standard_montage("biosemi128").get_positions()["ch_pos"]
    st = mne.channels.make_standard_montage("standard_1005").get_positions()["ch_pos"]
    bn = list(bs); B = np.array([bs[k] for k in bn]); S = np.array([st[k] for k in CH32])
    B = B - B.mean(0); S = S - S.mean(0)
    B /= np.linalg.norm(B, axis=1, keepdims=True); S /= np.linalg.norm(S, axis=1, keepdims=True)
    cost = 1 - S @ B.T; r, c = linear_sum_assignment(cost)
    ang = np.degrees(np.arccos(np.clip(1 - cost[r, c], -1, 1)))
    return {CH32[i]: bn[j] for i, j in zip(r, c)}, dict(zip([CH32[i] for i in r], ang))


def process_recording(raw, name_map, tag, out):
    """raw: EEG-only Raw (all EEG channels, volts). name_map: CH32 name -> raw channel name."""
    raw = raw.copy().load_data().set_eeg_reference("average", projection=False)
    raw.filter(0.1, None, fir_design="firwin")
    raw.resample(lib.FS)
    full = raw.get_data() * 1e6                                         # uV, all EEG channels
    hf = lib.hand_series(full, lib.FS)
    r32 = raw.copy().pick([name_map[c] for c in CH32])
    r32.rename_channels({name_map[c]: c for c in CH32}); r32.set_montage("standard_1005")
    x32 = r32.get_data() * 1e6
    h32 = lib.hand_series(x32, lib.FS)
    idx = {c: i for i, c in enumerate(CH32)}
    proxy = np.concatenate([h32["lf"][:, [idx[c] for c in FRONT]], h32["env"][:, [idx[c] for c in FRONT + TEMP]]], 1)
    dur = r32.times[-1] + 1 / lib.FS
    starts = np.arange(0, dur - lib.WIN + 1e-9, lib.WIN)
    x, pos = lib.ubm_inputs(r32, starts)
    toks = {}
    for size, perm in ENCS:
        toks[f"{'perm' if perm else 'ubm'}_{size}"] = lib.ubm_time_tokens(x, pos, size, perm).astype(np.float16)
    lib.atomic_savez(f"{out}/{tag}.npz", h32_lf=h32["lf"], h32_env=h32["env"],
                     hf_lf=hf["lf"].astype(np.float32), hf_env=hf["env"].astype(np.float32),
                     proxy=proxy, dur=dur, n_full=full.shape[0], **toks)
    return dur


def run_A(sub):
    out = f"{lib.CACHE}/A/{sub}"; os.makedirs(out, exist_ok=True)
    nm, ang = biosemi_map()
    for r in range(1, 21):
        tag = f"run-{r:02d}"
        if os.path.exists(f"{out}/{tag}.npz"): continue
        base = f"ds004408/{sub}/eeg/{sub}_task-listening_run-{r:02d}_eeg"
        loc = f"DATA_DIR/w6/data/raw/{base}"
        for ext in (".vhdr", ".vmrk", ".eeg"): fetch(base + ext, loc + ext)
        raw = mne.io.read_raw_brainvision(loc + ".vhdr", preload=True)
        raw.pick("eeg")
        dur = process_recording(raw, nm, tag, out)
        for ext in (".vhdr", ".vmrk", ".eeg"): os.remove(loc + ext)
        print(sub, tag, f"{dur:.1f}s", flush=True)
    lib.atomic_json(f"{out}/map.json", {"map": nm, "angle_deg": ang})


def run_B(sub):
    out = f"{lib.CACHE}/B/{sub}"; os.makedirs(out, exist_ok=True)
    if os.path.exists(f"{out}/rec.npz"): return
    base = f"ds004718/sub-{sub}/eeg/sub-{sub}_task-lppHK_eeg"; loc = f"DATA_DIR/w6/data/raw/{base}"
    for ext in (".set", ".fdt"): fetch(base + ext, loc + ext)
    raw = mne.io.read_raw_eeglab(loc + ".set", preload=True)
    ann_codes = list(raw.annotations.description); ann_on = list(raw.annotations.onset)
    eog = raw.copy().pick(["VEO", "HEO"]).get_data() * 1e6
    drop = [c for c in raw.ch_names if c.upper() in ("VEO", "HEO", "TRIGGER", "EKG", "EMG", "ECG")]
    raw.drop_channels(drop); raw.set_channel_types({c: "eeg" for c in raw.ch_names})
    upper = {c.upper(): c for c in raw.ch_names}
    nm = {c: upper[c.upper()] for c in CH32}
    sf = raw.info["sfreq"]
    dur = process_recording(raw, nm, "rec", out)
    # EOG series for K5 (same filtering chain as HAND, own recording)
    eog = mne.filter.filter_data(eog, sf, 0.1, None, verbose=False)
    eog = signal.resample_poly(eog, int(lib.FS), int(sf), axis=-1)
    he = lib.hand_series(eog, lib.FS)
    d = dict(np.load(f"{out}/rec.npz")); d["eog"] = np.concatenate([he["lf"], he["env"]], 1)
    d["ann_codes"] = np.array([str(a) for a in ann_codes]); d["ann_on"] = np.array(ann_on)
    lib.atomic_savez(f"{out}/rec.npz", **d)
    for ext in (".set", ".fdt"): os.remove(loc + ext)
    print(sub, f"{dur:.1f}s n_full={raw.info['nchan']}", flush=True)


if __name__ == "__main__":
    (run_A if sys.argv[1] == "A" else run_B)(sys.argv[2])
