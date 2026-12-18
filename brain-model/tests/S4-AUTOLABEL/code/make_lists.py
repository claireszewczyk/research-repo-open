"""Label-free unit lists (written before any label is read). 16 nights per lab (Surrey: all 19 PSG nights).
BOAS: persons ranked 26-41 by pid (first night each) -> disjoint from S2's 25 persons.
ZAN ds007181: first 16 subjects (sorted) with a PSG EDF + events.tsv, excluding sub-51 (truncated upload, W3 D4).
HMC: SN001..SN0xx in the first HF shards, first 16 recordings by id.
"""
import io, re, subprocess, sys, os, json
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import s4lib as L
W = L.WORK
N = 16
keys = L.s3_list("ds005207/"); open(f"{W}/s3_ds005207.txt", "w").write("\n".join(keys))
sur = sorted({k.split("/")[2] for k in keys if re.search(r"sourcedata/sub-\d+/ses-001/VAL\d+_psg\.edf$", k)}
             & {k.split("/")[2] for k in keys if k.endswith("_Sleep profile_psg.txt") and "/ses-001/" in k})
p = pd.read_csv(io.StringIO(subprocess.run(["curl", "-sfS", f"{L.S3}/ds005555/participants.tsv"], capture_output=True,
                                           text=True).stdout), sep="\t")
p["n"] = p.participant_id.str.replace("sub-", "").astype(int)
firsts = [r.participant_id for _, r in p.sort_values(["pid", "n"]).groupby("pid").head(1).sort_values("pid").iterrows()]
boas = firsts[25:25 + N]
kz = L.s3_list("ds007181/sub-")
zs = sorted({k.split("/")[1] for k in kz if k.endswith("_task-sleep_acq-PSG_eeg.edf")}
            & {k.split("/")[1] for k in kz if k.endswith("_task-sleep_acq-PSG_events.tsv")})
zan = [u for u in zs if u != "sub-51"][:N]
# HMC: recordings per shard from the small recordings table + shard row counts (label-free metadata only)
import pyarrow.parquet as pq
hmc, shard_of = [], {}
for s in range(3):
    url = f"{L.HF}/data/train-{s:05d}-of-00019.parquet"
    dest = f"{L.DL}/hmc/s{s:02d}.parquet"; os.makedirs(os.path.dirname(dest), exist_ok=True)
    L.fetch(url, dest)
    recs = sorted(pq.read_table(dest, columns=["recording"]).column(0).unique().to_pylist())
    for r in recs:
        shard_of[r] = s
hmc = sorted(shard_of)[:N]
json.dump({u: shard_of[u] for u in hmc}, open(f"{W}/hmc_shards.json", "w"))
for n, v in (("surrey", sur), ("boas", boas), ("zan", zan), ("hmc", hmc)):
    open(f"{W}/units_{n}.txt", "w").write("\n".join(v) + "\n"); print(n, len(v), v[:3], v[-2:])
