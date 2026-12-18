"""Deterministic file lists per task from S3 listings in meta/ -> meta/files_<task>.tsv (key, size).
Adapted from CHECK home-turf make_filelists.py. Subject choice is seeded and fixed before any signal is read."""
import random
import pandas as pd
B = "https://s3.amazonaws.com/openneuro.org"
def listing(ds):
    return pd.read_csv(f"meta/{ds}.tsv", sep="\t", header=None, names=["key", "size"])
def side(df, stems, exts):
    keep = []
    for s in stems:
        for e in exts:
            keep += df[df.key == s + e].values.tolist()
    return keep
out = {}
# sleep: one PSG night per distinct person (pid, first night), 56 people, seed 4
L = listing("ds005555"); P = pd.read_csv(f"{B}/ds005555/participants.tsv", sep="\t")
have = set(L[L.key.str.endswith("_acq-psg_eeg.edf")].key.str.extract(r"(sub-\d+)/")[0])
P = P[P.participant_id.isin(have)]
first = P.sort_values("participant_id", key=lambda s: s.str[4:].astype(int)).groupby("pid").first().reset_index()
random.seed(4); pick = sorted(random.sample(list(first.participant_id), 56), key=lambda s: int(s[4:]))
stems = [f"ds005555/{s}/eeg/{s}_task-Sleep_acq-psg" for s in pick]
out["sleep"] = side(L, stems, ["_eeg.edf", "_events.tsv", "_channels.tsv"])
print("sleep distinct people available", len(first))
# eo/ec: ds004148 session1 eyesopen + eyesclosed, all subjects
L = listing("ds004148")
out["eoec"] = L[L.key.str.contains(r"ses-session1/eeg/.*task-eyes(open|closed)_(eeg\.(vhdr|vmrk|eeg)|channels\.tsv)$")].values.tolist()
# MI: ds004362 runs 4, 8, 12 (imagined left/right fist), all subjects
L = listing("ds004362")
out["mi"] = L[L.key.str.contains(r"_run-(4|8|12)_(eeg\.(set|fdt)|events\.tsv|channels\.tsv)$")].values.tolist()
for t, rows in out.items():
    with open(f"meta/files_{t}.tsv", "w") as f:
        for k, s in rows: f.write(f"{k}\t{s}\n")
    print(t, len(rows), "files", round(sum(s for _, s in rows) / 1e9, 2), "GB")
