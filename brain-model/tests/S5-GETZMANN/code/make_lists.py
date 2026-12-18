"""Label-free unit lists for S5 (written before any feature or label is read).
Getzmann ds005385: eligible = session1 == yes, late_ses1 == 0 (README: late triggers -> probably not continuous),
and both ses-1 acq-pre EyesClosed / EyesOpen EDFs present on S3. Seeded draw (seed 20261218) stratified by age band
[20,30) [30,40) [40,50) [50,60) [60,71): N_PER per band; the rest of each band's permutation is the ranked reserve
(used, in order, only to replace a unit whose files fail to load). Age is used ONLY for this stratified draw.
Reference labs for P2: ds004148 (first 40 sorted subjects with ses-session1 eyesclosed+eyesopen), ds003478 (S2's
list: first 40 sorted subjects with a run-01 .set)."""
import io, json, os, re, subprocess, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import s5lib as L

N_PER = int(os.environ.get("S5_N_PER", "60"))
SEED = 20261218
W = L.WORK
keys = L.s3_list("ds005385/sub-")
have = {}
for k in keys:
    m = re.search(r"ds005385/(sub-\d+)/ses-1/eeg/sub-\d+_ses-1_task-(EyesClosed|EyesOpen)_acq-pre_eeg\.edf$", k)
    if m:
        have.setdefault(m.group(1), set()).add(m.group(2))
p = pd.read_csv(io.StringIO(subprocess.run(["curl", "-sfS", f"{L.S3}/ds005385/participants.tsv"], capture_output=True,
                                           text=True, check=True).stdout), sep="\t")
p["both"] = p.participant_id.map(lambda s: have.get(s, set()) == {"EyesClosed", "EyesOpen"})
el = p[(p.session1 == "yes") & (pd.to_numeric(p.late_ses1, errors="coerce") == 0) & p.both].copy()
el["band"] = pd.cut(el.age, [20, 30, 40, 50, 60, 71], right=False)
rng = np.random.default_rng(SEED)
chosen, reserve, counts = [], {}, {}
for b, g in el.groupby("band", observed=True):
    ids = sorted(g.participant_id)
    perm = [ids[i] for i in rng.permutation(len(ids))]
    chosen += perm[:N_PER]; reserve[str(b)] = perm[N_PER:]
    counts[str(b)] = dict(eligible=len(ids), drawn=min(N_PER, len(ids)))
summary = dict(n_participants=int(len(p)), n_session1=int((p.session1 == "yes").sum()),
               n_late_trigger_excluded=int(((p.session1 == "yes") & (pd.to_numeric(p.late_ses1, errors="coerce") > 0)).sum()),
               n_missing_files=int(((p.session1 == "yes") & ~p.both).sum()), n_eligible=int(len(el)),
               bands=counts, n_drawn=len(chosen), seed=SEED, n_per_band=N_PER)
k4 = L.s3_list("ds004148/sub-")
s4 = {}
for k in k4:
    m = re.search(r"ds004148/(sub-\d+)/ses-session1/eeg/sub-\d+_ses-session1_task-(eyesclosed|eyesopen)_eeg\.eeg$", k)
    if m:
        s4.setdefault(m.group(1), set()).add(m.group(2))
ref4 = sorted(u for u, v in s4.items() if v == {"eyesclosed", "eyesopen"})[:40]
k3 = L.s3_list("ds003478/sub-")
ref3 = sorted({k.split("/")[1] for k in k3 if k.endswith("_task-Rest_run-01_eeg.set")})[:40]
for n, v in (("getz", sorted(chosen)), ("ds004148", ref4), ("eyes", ref3)):
    open(f"{W}/units_{n}.txt", "w").write("\n".join(v) + "\n")
json.dump(dict(summary=summary, reserve=reserve), open(f"{W}/draw_getz.json", "w"), indent=1)
print(json.dumps(summary, indent=1)); print("ds004148", len(ref4), ref4[:3], "ds003478", len(ref3), ref3[:3])
