"""Metadata-only scan: per shard of every H/D/R config, read filename/date/time columns (no audio)."""
import json, sys, os, requests, pandas as pd, pyarrow.parquet as pq
from concurrent.futures import ThreadPoolExecutor
from huggingface_hub import HfFileSystem
REPO = "bens-bots/marrs-global-coral-reef-soundscapes"
API = f"https://huggingface.co/api/datasets/{REPO}/tree/main"
out = sys.argv[1]
cfgs = [x["path"] for x in requests.get(API).json() if x["path"].startswith("raw_") and x["path"].split("_")[-1][0] in "HDR"]
shards = []
for c in cfgs:
    for x in requests.get(f"{API}/{c}").json():
        if x["path"].endswith(".parquet"): shards.append((c, x["path"], x["size"]))
print(len(cfgs), "configs", len(shards), "shards", sum(s[2] for s in shards) / 1e9, "GB", flush=True)
fs = HfFileSystem()
CACHE = out + ".parts"; os.makedirs(CACHE, exist_ok=True)
done = [0]
def one(s):
    c, p, size = s
    cf = os.path.join(CACHE, c + "__" + os.path.basename(p) + ".csv")
    if os.path.exists(cf):
        return pd.read_csv(cf, dtype=str)
    for attempt in range(4):
        try:
            with fs.open(f"datasets/{REPO}/{p}", "rb", block_size=2**20) as f:
                d = pq.ParquetFile(f).read(columns=["filename", "site", "date", "time"]).to_pandas()
            d["config"] = c; d["shard"] = os.path.basename(p); d["shard_bytes"] = size
            d.to_csv(cf + ".tmp", index=False); os.replace(cf + ".tmp", cf)
            done[0] += 1
            if done[0] % 25 == 0: print("done", done[0], flush=True)
            return d
        except Exception as e:
            err = e
    print("FAIL", p, err, flush=True); return None
with ThreadPoolExecutor(8) as ex:
    res = [r for r in ex.map(one, shards) if r is not None]
df = pd.concat(res)
df.to_csv(out + ".tmp", index=False); os.replace(out + ".tmp", out)
print("rows", len(df))
