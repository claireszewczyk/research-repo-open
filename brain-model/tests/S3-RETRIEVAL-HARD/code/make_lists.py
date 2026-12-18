"""Label-free unit lists (written before any label is read). Excludes every unit W6 or S2 used."""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import s3lib as L
W = L.WORK
lists = {}
# HMC (HF mirror, CC BY 4.0): recordings in shards 3-5 (W6 used shards 0-2), sorted, first 20
lists["hmc"] = [f"SN{i:03d}" for i in range(26, 46)]
# ds007181: PSG nights sorted by subject; W6 used the first 20 -> take the next 20
z = sorted({k.split("/")[1] for k in L.s3_list("ds007181/sub-") if k.endswith("_task-sleep_acq-PSG_eeg.edf")})
lists["zan"] = z[20:40]
# EESM19 ds005185: every subject with a ses-001 PSG sleep .set + scoring1 events
k5 = L.s3_list("ds005185/sub-")
a = {k.split("/")[1] for k in k5 if k.endswith("_ses-001_task-sleep_acq-PSG_eeg.set")}
b = {k.split("/")[1] for k in k5 if k.endswith("_ses-001_task-sleep_acq-scoring1_events.tsv")}
lists["eesm"] = sorted(a & b)
# FRANCE ds005305: subjects with a restingstate .set, sorted, first 40
k3 = L.s3_list("ds005305/sub-")
lists["france"] = sorted({k.split("/")[1] for k in k3 if k.endswith("_task-restingstate_eeg.set")})[:40]
# CUBA ds007823: subjects with task-COVID edf; ids that are the same person under two names (suffix variants of one
# base id) are collapsed to the first; sorted, first 40. No phenotype / participants file is read.
k7 = L.s3_list("ds007823/sub-")
cu = sorted({k.split("/")[1] for k in k7 if k.endswith("_task-COVID_eeg.edf")})
seen, cu2 = set(), []
for s in cu:
    base = re.match(r"(sub-[A-Za-z]+\d+)", s).group(1)
    if base not in seen:
        seen.add(base); cu2.append(s)
lists["cuba"] = cu2[:40]
lists["cuba_all_ids"] = cu
for n, v in lists.items():
    open(f"{W}/units_{n}.txt", "w").write("\n".join(v) + "\n"); print(n, len(v), v[:3], v[-2:])
