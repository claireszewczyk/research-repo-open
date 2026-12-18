"""Pre-flight step 3: middle 60 s of EEG1/EMG in 2 files per lab: flat, NaN, amplitude scale. No labels used."""
import glob, numpy as np, pandas as pd, mne
mne.set_log_level("ERROR")
df = pd.read_csv("results/preflight_mssv_files.tsv", sep="\t")
rows = []
for lab, d in df.groupby("lab"):
    for _, r in d.head(2).iterrows():
        f = glob.glob(f"DATA_DIR/data/ds006366/{r['sub']}/eeg/{r['file']}")[0]
        raw = mne.io.read_raw_edf(f, preload=False); n = raw.n_times; a = n // 2
        x = raw.get_data(picks=["EEG1", "EMG"], start=a, stop=a + 60 * 128) * 1e6
        rows.append(dict(lab=lab, sub=r["sub"], eeg_sd_uv=x[0].std(), emg_sd_uv=x[1].std(), nan=bool(np.isnan(x).any()),
                         eeg_flat=bool(x[0].std() < 1e-3), emg_flat=bool(x[1].std() < 1e-3)))
out = pd.DataFrame(rows); out.to_csv("results/preflight_mssv_signal.tsv", sep="\t", index=False); print(out.round(2).to_string())
