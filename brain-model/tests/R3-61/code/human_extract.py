"""One BOAS recording -> features. Usage: python human_extract.py <sub_number>
Downloads acq-psg EDF + events from OpenNeuro S3 (public), human-scored stage_hum only."""
import os, sys, json, time, urllib.request
import numpy as np, pandas as pd, mne
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ubcore as u

sub = int(sys.argv[1])
OUT = os.environ.get("HFEAT", "DATA_DIR/feat/human")
TMP = f"DATA_DIR/data/boas/sub-{sub}"
os.makedirs(TMP, exist_ok=True)
out = f"{OUT}/sub-{sub}.npz"
if os.path.exists(out):
    sys.exit(0)
base = f"https://s3.amazonaws.com/openneuro.org/ds005555/sub-{sub}/eeg/sub-{sub}_task-Sleep_acq-psg"
status = {"sub": sub}
try:
    for ext in ["_eeg.edf", "_events.tsv", "_channels.tsv"]:
        p = f"{TMP}/{os.path.basename(base)}{ext}"
        if not os.path.exists(p):
            urllib.request.urlretrieve(base + ext, p + ".part"); os.replace(p + ".part", p)
    ch = pd.read_csv(f"{TMP}/sub-{sub}_task-Sleep_acq-psg_channels.tsv", sep="\t")
    names = {n.replace("PSG_", ""): n for n in ch["name"]}
    if not all(e in names for e in u.ELECTRODES):
        raise RuntimeError(f"missing EEG channels: {sorted(names)}")
    raw = mne.io.read_raw_edf(f"{TMP}/sub-{sub}_task-Sleep_acq-psg_eeg.edf",
                              include=[names[e] for e in u.ELECTRODES], preload=True, verbose=False)
    raw.reorder_channels([names[e] for e in u.ELECTRODES])
    sf = raw.info["sfreq"]
    data = u.robust_scale(raw.get_data())
    nsamp = data.shape[1]
    del raw
    ev = pd.read_csv(f"{TMP}/sub-{sub}_task-Sleep_acq-psg_events.tsv", sep="\t")
    ev = ev[ev["stage_hum"].isin([0, 1, 2, 3, 4])]
    ev = ev[(ev["onset"] + 30) * sf <= nsamp]
    rng = np.random.default_rng([0, sub])
    pick = []
    for st in [0, 1, 2, 3, 4]:
        e = ev[ev["stage_hum"] == st]
        if len(e) > 40:
            e = e.iloc[np.sort(rng.choice(len(e), 40, replace=False))]
        pick.append(e)
    pick = pd.concat(pick).sort_values("onset")
    starts = (pick["onset"].values + 11.0)
    r = u.make_raw(data, u.ELECTRODES, sf)
    res = u.embed_all(r, starts)
    u.atomic_save_npz(out, real=res["real"], perm=res["perm"], hand=res["hand"],
                      stage=pick["stage_hum"].values.astype(int), starts=starts)
    status.update(ok=True, n=len(starts), counts=pick["stage_hum"].value_counts().to_dict())
except Exception as ex:
    status.update(ok=False, err=repr(ex)[:300])
finally:
    for f in os.listdir(TMP):
        if f.endswith(".edf") or f.endswith(".part"):
            os.remove(os.path.join(TMP, f))
with open(f"{OUT}/sub-{sub}.status.json", "w") as fh:
    json.dump(status, fh, default=str)
print(json.dumps(status, default=str))
