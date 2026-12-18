"""Pre-flight checks (CHECK dataset pre-flight checklist steps 1-4) on MSSV. Reads metadata/labels only; no model, no effect sizes."""
import glob, json, os, sys
import numpy as np, pandas as pd
D = "DATA_DIR/data/ds006366"
out = {}
lst = dict(l.rstrip("\n").split("\t") for l in open("DATA_DIR/data/mssv_list.tsv"))
labs = pd.read_csv(f"{D}/participants.tsv", sep="\t").set_index("participant_id")["lab"].to_dict()
rows = []
for edf in sorted(glob.glob(f"{D}/sub-*/eeg/*_eeg.edf")):
    sub = edf.split("/")[-3]; key = edf.replace("DATA_DIR/data/", "")
    size = os.path.getsize(edf)
    with open(edf, "rb") as f:
        h = f.read(256); ns = int(h[252:256]); hdr = int(h[184:192]); nrec = int(h[236:244]); dur = float(h[244:252])
        f.seek(256); sh = f.read(256 * ns)
        labels = [sh[i*16:(i+1)*16].decode().strip() for i in range(ns)]
        off = 256 * ns - 256  # after labels(16)... compute samples per record field
        base = ns * (16 + 80 + 8 * 5 + 80)  # label, transducer, physdim, physmin, physmax, digmin, digmax, prefilter
        spr = [int(sh[base + i*8: base + (i+1)*8]) for i in range(ns)]
        reserved = h[192:236].decode().strip()
    expect = hdr + nrec * sum(spr) * 2
    ev = pd.read_csv(edf.replace("_eeg.edf", "_events.tsv"), sep="\t")
    st = ev["stage"].astype(int).values
    sf = spr[0] / dur
    n_ep = len(st); rec_s = nrec * dur
    rows.append(dict(sub=sub, lab=labs[sub], file=os.path.basename(edf), size_ok=(size == int(lst[key])), header_payload_ok=(expect == size),
                     edf_plus=reserved, channels="|".join(labels), sfreq=sf, rec_hours=rec_s / 3600, n_epochs=n_ep, epochs_x4_minus_rec_s=n_ep * 4 - rec_s,
                     onset_first=float(ev["onset"].iloc[0]), onset_last=float(ev["onset"].iloc[-1]), dur_unique="|".join(map(str, sorted(ev["duration"].unique())[:3])),
                     **{f"n_code{c}": int((st == c).sum()) for c in [1, 2, 3, 4]}, other_codes="|".join(map(str, sorted(set(st) - {1, 2, 3, 4}))),
                     n_label_changes=int((st[1:] != st[:-1]).sum())))
df = pd.DataFrame(rows); df.to_csv("results/preflight_mssv_files.tsv", sep="\t", index=False)
print(df.groupby("lab").agg(n_files=("file", "size"), n_mice=("sub", "nunique"), sfreq=("sfreq", lambda s: sorted(set(s))), hours=("rec_hours", "median"),
                            size_ok=("size_ok", "all"), hdr_ok=("header_payload_ok", "all"), edfplus=("edf_plus", lambda s: sorted(set(s))),
                            frac_w=("n_code1", "sum"), frac_n=("n_code2", "sum"), frac_r=("n_code3", "sum"), c4=("n_code4", "sum")).to_string())
print("columns of one events file:", list(ev.columns)); print(ev.head(3).to_string())
print("channel sets:", df.channels.value_counts().to_dict()); print("other codes:", df.other_codes.value_counts().to_dict())
print("epochs*4 - rec seconds:", df.epochs_x4_minus_rec_s.describe().to_dict())
print("files with fewer than 5 label changes:", df[df.n_label_changes < 5][["sub", "file"]].values.tolist())
med = df["size"] if "size" in df else None
