"""Survey seizure onset/offset markers in ds003029 and ds004100 sidecars -> results/label_survey.tsv"""
import glob, json, re, os, sys
import pandas as pd
ON = re.compile(r"(sz event|eeg sz|seizure onset|sz onset|^onset|eeg onset|ictal onset|\bsz\b(?!.*(off|end)))", re.I)
OFF = re.compile(r"(offset|\bend\b|sz off|electrographic end|seizure end|eeg off|szoff)", re.I)
rows = []
for ds in ["ds003029", "ds004100"]:
    for js in sorted(glob.glob(f"meta/{ds}/sub-*/ses-*/ieeg/*_ieeg.json")):
        base = js[:-len("_ieeg.json")]
        j = json.load(open(js))
        task = re.search(r"task-([a-z]+)", base).group(1)
        ev = base + "_events.tsv"
        on = off = None; n_on = 0
        if os.path.exists(ev):
            e = pd.read_csv(ev, sep="\t")
            for _, r in e.iterrows():
                t = str(r["trial_type"])
                if OFF.search(t) and on is not None and off is None:
                    off = float(r["onset"])
                elif ON.search(t) and not OFF.search(t):
                    n_on += 1
                    if on is None:
                        on = float(r["onset"])
        if not os.path.exists(base + "_channels.tsv"): continue
        ch = pd.read_csv(base + "_channels.tsv", sep="\t")
        good = ch[(ch.get("status", "good") != "bad") & ch["type"].str.upper().isin(["ECOG", "SEEG", "EEG"])]
        rows.append(dict(ds=ds, sub=base.split("/")[2], task=task, run=os.path.basename(base), sfreq=j.get("SamplingFrequency"),
                         dur=j.get("RecordingDuration"), onset=on, offset=off, n_onset_marks=n_on, n_good=len(good)))
df = pd.DataFrame(rows)
df.to_csv("DATA_DIR/w2/results/label_survey.tsv", sep="\t", index=False)
for ds, d in df.groupby("ds"):
    ic = d[d.task == "ictal"]
    print(ds, "subjects", d["sub"].nunique(), "ictal runs", len(ic), "with onset", ic.onset.notna().sum(),
          "with offset", ic.offset.notna().sum(), "pre-onset>=60s", (ic.onset >= 60).sum(),
          "interictal runs", (d.task == "interictal").sum(), "subs w/ interictal", d[d.task == "interictal"]["sub"].nunique())
    print("  sfreq", d.sfreq.value_counts().to_dict())
