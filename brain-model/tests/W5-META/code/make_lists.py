"""make_lists.py: fixed, seeded night order per lab (written before any score). One night per person.
Writes meta/order_<lab>.txt (ordered; the build takes the first N_PER_LAB that load and pass QC, in this order)."""
import re, sys, urllib.request, io
import numpy as np, pandas as pd
M = "DATA_DIR/w5m/meta"
SEED = 20261217
S3 = "https://s3.amazonaws.com/openneuro.org"
def keys(ds): return [l.split("\t")[0] for l in open(f"{M}/s3_{ds}.tsv")]
def shuffled(lab, items):
    rng = np.random.default_rng([SEED, sum(map(ord, lab))])
    items = sorted(items); return [items[i] for i in rng.permutation(len(items))]
out = {}
# BOAS: person = pid; that person's lowest-numbered night that has a PSG EDF + events
pt = pd.read_csv(io.StringIO(urllib.request.urlopen(f"{S3}/ds005555/participants.tsv").read().decode()), sep="\t")
ks = set(keys("ds005555"))
ok = [s for s in pt.participant_id if f"ds005555/{s}/eeg/{s}_task-Sleep_acq-psg_eeg.edf" in ks and f"ds005555/{s}/eeg/{s}_task-Sleep_acq-psg_events.tsv" in ks]
pt = pt[pt.participant_id.isin(ok)].assign(n=lambda d: d.participant_id.str[4:].astype(int)).sort_values("n")
first = pt.groupby("pid").participant_id.first()
out["BOAS"] = [f"{u}|pid{p}" for p, u in zip(first.index, first.values)]
# ZAN ds007181: one night per person already
out["ZAN"] = sorted({re.search(r"(sub-\d+)", k).group(1) for k in keys("ds007181") if k.endswith("acq-PSG_events.tsv")})
# Surrey ds005207: the 19 PSG nights listed by the UBMz session's rule (EDF + Sleep profile present)
ks = keys("ds005207")
out["SURREY"] = sorted({re.search(r"sourcedata/(sub-\d+)/", k).group(1) for k in ks if re.search(r"sourcedata/sub-\d+/ses-001/VAL\d+_psg\.edf$", k)}
                       & {re.search(r"sourcedata/(sub-\d+)/", k).group(1) for k in ks if k.endswith("_Sleep profile_psg.txt")})
# EESM19 ds005185: person; candidate PSG nights ses-001..004 in order (build takes the first that passes QC)
ks = set(keys("ds005185"))
subs = sorted({re.search(r"(sub-\d+)", k).group(1) for k in ks if "acq-PSG_eeg.set" in k})
out["EESM19"] = []
for s in subs:
    ses = [f"ses-00{i}" for i in range(1, 5) if f"ds005185/{s}/ses-00{i}/eeg/{s}_ses-00{i}_task-sleep_acq-PSG_eeg.set" in ks
           and f"ds005185/{s}/ses-00{i}/eeg/{s}_ses-00{i}_task-sleep_acq-scoring1_events.tsv" in ks]
    if ses: out["EESM19"].append(s + "|" + ",".join(ses))
# HMC (Hugging Face mirror, CC BY 4.0): 151 recordings, one per patient
rec = pd.read_parquet("DATA_DIR/data/hmc/recordings/train-00000-of-00001.parquet")
out["HMC"] = list(rec.recording)
for lab, items in out.items():
    o = shuffled(lab, items)
    open(f"{M}/order_{lab}.txt", "w").write("\n".join(o) + "\n")
    print(lab, len(o), o[:3])
