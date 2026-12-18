import os, json, urllib.request, io
import pandas as pd
ROOT = os.environ.get("PA_ROOT", "DATA_DIR/pa")
S3 = "https://s3.amazonaws.com/openneuro.org/"
DS = {
 "ds000117": dict(subs=[f"{i:02d}" for i in range(1, 17)], runs=["01","02","03"],
     path=lambda s, r, suf: f"ds000117/sub-{s}/ses-meg/meg/sub-{s}_ses-meg_task-facerecognition_run-{r}_{suf}",
     label=lambda tt: 1 if tt in ("IniFF","ImmFF","DelFF","IniUF","ImmUF","DelUF") else (0 if tt in ("IniSF","ImmSF","DelSF") else None)),
 "ds006012": dict(subs=[f"{i:02d}" for i in range(1, 21)], runs=["01","02","03","04"],
     path=lambda s, r, suf: f"ds006012/sub-{s}/meg/sub-{s}_task-POGS_run-{r}_{suf}",
     label=lambda tt: 1 if "/outlier" in str(tt) else (0 if str(tt).endswith("/reference") else None)),
}
CAP = 150
TMIN, DUR = -0.5, 1.5

def fetch(key):
    return urllib.request.urlopen(S3 + key, timeout=120).read()

def events(ds, s, r):
    b = fetch(DS[ds]["path"](s, r, "events.tsv"))
    df = pd.read_csv(io.BytesIO(b), sep="\t", encoding="utf-8-sig")
    return df

def atomic_write_bytes(path, data):
    tmp = path + ".tmp"
    with open(tmp, "wb") as f: f.write(data)
    os.replace(tmp, path)
