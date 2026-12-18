"""Range-extract every Aalborg RPT.csv (no Ageing.csv) from the HF zip; size-check each."""
import json, os, sys, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from remotezip import open_zip
URL = "https://huggingface.co/datasets/bsebench-org/aalborg-forklift-lfp-vilsen-2023-raw/resolve/main/raw/yz4pttm73n-2.zip"
OUT = sys.argv[1] if len(sys.argv) > 1 else "DATA_DIR/data/aalborg"
z = open_zip(URL)
names = [i for i in z.infolist() if i.filename.endswith("/RPT.csv")]
print(len(names), "RPT files", flush=True)
for info in names:
    parts = info.filename.split("/")
    out = os.path.join(OUT, f"{parts[-3]}_{parts[-2]}_RPT.csv")
    if os.path.exists(out) and os.path.getsize(out) == info.file_size:
        continue
    with z.open(info) as src, open(out + ".part", "wb") as dst:
        while True:
            b = src.read(1 << 22)
            if not b: break
            dst.write(b)
    assert os.path.getsize(out + ".part") == info.file_size
    os.replace(out + ".part", out)
print("AALDONE", flush=True)
