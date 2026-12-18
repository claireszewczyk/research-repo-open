"""Deterministic file lists per task from S3 listings in meta/ -> meta/files_<task>.tsv (key, size)."""
import random, re, csv, io, urllib.request
import pandas as pd
B = "https://s3.amazonaws.com/openneuro.org"
def listing(ds):
    return pd.read_csv(f"meta/{ds}.tsv", sep="\t", header=None, names=["key", "size"])
def side(df, stems, exts):
    keep = []
    for s in stems:
        for e in exts:
            m = df[df.key == s + e]
            keep += m.values.tolist()
    return keep
out = {}
# sleep: one PSG night per distinct person (pid), 40 people, seed 0
L = listing("ds005555"); P = pd.read_csv(f"{B}/ds005555/participants.tsv", sep="\t")
first = P.sort_values("participant_id", key=lambda s: s.str[4:].astype(int)).groupby("pid").first().reset_index()
random.seed(0); pick = sorted(random.sample(list(first.participant_id), 40), key=lambda s: int(s[4:]))
stems = [f"ds005555/{s}/eeg/{s}_task-Sleep_acq-psg" for s in pick]
out["sleep"] = side(L, stems, ["_eeg.edf", "_events.tsv", "_channels.tsv"])
# seizure: all ds003029 ieeg runs + sidecars
L = listing("ds003029")
out["seizure"] = L[L.key.str.contains(r"/ieeg/.*_(ieeg\.(vhdr|vmrk|eeg|json)|events\.tsv|channels\.tsv)$")].values.tolist()
# eo/ec: ds004148 session1 eyesopen + eyesclosed, all subjects
L = listing("ds004148")
out["eoec"] = L[L.key.str.contains(r"ses-session1/eeg/.*task-eyes(open|closed)_(eeg\.(vhdr|vmrk|eeg)|channels\.tsv)$")].values.tolist()
# MI: ds004362 runs 4, 8, 12 (imagined left/right fist), all subjects
L = listing("ds004362")
out["mi"] = L[L.key.str.contains(r"_run-(4|8|12)_(eeg\.(set|fdt)|events\.tsv|channels\.tsv)$")].values.tolist() + L[L.key.str.endswith("_electrodes.tsv")].values.tolist()
# age: ds005385 ses-1 EyesClosed acq-pre, 300 random subjects with that file, seed 0
L = listing("ds005385")
ec = L[L.key.str.contains(r"ses-1/eeg/.*task-EyesClosed_acq-pre_eeg\.edf$")]
subs = sorted(set(ec.key.str.extract(r"(sub-\d+)")[0]))
random.seed(0); pick = sorted(random.sample(subs, 300))
stems = [f"ds005385/{s}/ses-1/eeg/{s}_ses-1_task-EyesClosed_acq-pre" for s in pick]
out["age"] = side(L, stems, ["_eeg.edf", "_channels.tsv"])
# P300: ds003061 all runs
L = listing("ds003061")
out["p300"] = L[L.key.str.contains(r"/eeg/.*_(eeg\.(set|fdt)|events\.tsv|channels\.tsv)$")].values.tolist()
for t, rows in out.items():
    with open(f"meta/files_{t}.tsv", "w") as f:
        for k, s in rows: f.write(f"{k}\t{s}\n")
    print(t, len(rows), "files", round(sum(s for _, s in rows) / 1e9, 2), "GB")
