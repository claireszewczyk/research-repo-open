"""One BOAS recording -> features npz. Usage: python extract_human.py <sub-N> <datadir> <outdir>"""
import sys, os, numpy as np, pandas as pd, mne, torch
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ubcore as U

torch.set_num_threads(int(os.environ.get("NT", "2")))
sub, dd, od = sys.argv[1:4]
out = os.path.join(od, f"{sub}.npz")
if os.path.exists(out):
    sys.exit(0)
base = os.path.join(dd, sub, "eeg", f"{sub}_task-Sleep_acq-psg")
raw = mne.io.read_raw_edf(base + "_eeg.edf", preload=True, verbose=False)
names = {f"PSG_{c}": c for c in U.CH}
if not all(k in raw.ch_names for k in names):
    print(sub, "missing channels", raw.ch_names); np.savez(out, skip="channels"); sys.exit(0)
emg = raw.copy().pick(["PSG_EMG"]).get_data()[0] if "PSG_EMG" in raw.ch_names else None
sfo = raw.info["sfreq"]
raw.pick(list(names)).rename_channels(names)
sd = raw.get_data().std(1)
if (sd < 0.5e-6).any():
    print(sub, "flat channel", sd); np.savez(out, skip="flat"); sys.exit(0)
raw = U.prep_raw(raw)
ev = pd.read_csv(base + "_events.tsv", sep="\t")
rng = np.random.default_rng(7)
starts, labs = [], []
for code, g in ev.groupby("stage_hum"):
    s = np.concatenate([g.onset.values + o for o in (3.0, 11.0, 19.0)])
    s = s[s + U.WIN <= raw.times[-1]]
    if len(s) > 100:
        s = rng.choice(s, 100, replace=False)
    starts += list(s); labs += [code] * len(s)
order = np.argsort(starts)
starts = np.array(starts)[order]; labs = np.array(labs)[order]
F = U.embed(raw, starts)
emg_rms = np.array([np.sqrt(np.mean(emg[int(s * sfo):int((s + U.WIN) * sfo)] ** 2)) for s in starts]) if emg is not None else np.full(len(starts), np.nan)
np.savez(out, starts=starts, stage=labs, emg=emg_rms, **F)
print(sub, len(starts), dict(zip(*np.unique(labs, return_counts=True))), flush=True)
