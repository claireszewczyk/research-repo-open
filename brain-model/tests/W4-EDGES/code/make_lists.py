"""Make the recording list (pre-registered selection rule; uses only participants.tsv ages, no signals or labels)."""
import pandas as pd, numpy as np, re, json, sys
M = "DATA_DIR/data/meta"
rows = []
p = pd.read_csv(f"{M}/ds005555_participants.tsv", sep="\t")
old = p[p.age >= 65]
for _, r in old.iterrows():
    rows.append(dict(ds="ds005555", sub=r.participant_id, person=f"bo{int(r.pid)}", age=r.age, group="old"))
young = p[p.age <= 35].copy()
young["n"] = young.participant_id.str[4:].astype(int)
first = young.sort_values("n").groupby("pid").head(1)          # one night per young person
rng = np.random.default_rng(7)
pick = sorted(rng.choice(first.pid.unique(), 32, replace=False))
for _, r in first[first.pid.isin(pick)].iterrows():
    rows.append(dict(ds="ds005555", sub=r.participant_id, person=f"bo{int(r.pid)}", age=r.age, group="young"))
q = pd.read_csv(f"{M}/ds007181_participants.tsv", sep="\t")
have = {l.split("\t")[0].split("/")[1] for l in open(f"{M}/ds007181_keys.txt") if "/eeg/" in l and l.split("\t")[0].endswith("_eeg.edf")}
for _, r in q[q.participant_id.isin(have)].iterrows():
    rows.append(dict(ds="ds007181", sub=r.participant_id, person=f"zn{r.participant_id[4:]}", age=r.age,
                     group="old" if r.age >= 65 else "mid"))
df = pd.DataFrame(rows)
df.to_csv("DATA_DIR/w4edges/results/recordings.csv", index=False)
print(df.groupby(["ds", "group"]).agg(n_rec=("sub", "size"), n_person=("person", "nunique"), age_min=("age", "min"), age_max=("age", "max")))
