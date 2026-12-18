"""Label-free unit lists (written before any label is read)."""
import io, re, subprocess, sys, os
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import s2lib as L
W = L.WORK
# SURREY: every subject with a PSG edf + PSG sleep profile under sourcedata/sub-*/ses-001
keys = L.s3_list("ds005207/"); open(f"{W}/s3_ds005207.txt", "w").write("\n".join(keys))
sur = sorted({k.split("/")[2] for k in keys if re.search(r"sourcedata/sub-\d+/ses-001/VAL\d+_psg\.edf$", k)}
             & {k.split("/")[2] for k in keys if k.endswith("_Sleep profile_psg.txt") and "/ses-001/" in k})
# BOAS: first night (lowest sub number) per person (pid), persons in ascending pid order, first 25
p = pd.read_csv(io.StringIO(subprocess.run(["curl", "-sfS", f"{L.S3}/ds005555/participants.tsv"], capture_output=True,
                                           text=True).stdout), sep="\t")
p["n"] = p.participant_id.str.replace("sub-", "").astype(int)
boas = [r.participant_id for _, r in p.sort_values(["pid", "n"]).groupby("pid").head(1).sort_values("pid").iterrows()][:25]
# EYES ds003478: subjects with a run-01 .set, sorted, first 40
k3 = L.s3_list("ds003478/sub-")
eyes = sorted({k.split("/")[1] for k in k3 if k.endswith("_task-Rest_run-01_eeg.set")})[:40]
for n, v in (("surrey", sur), ("boas", boas), ("eyes", eyes)):
    open(f"{W}/units_{n}.txt", "w").write("\n".join(v) + "\n"); print(n, len(v), v[:5], v[-2:])
