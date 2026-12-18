"""Metadata-only shard scan: parquet footer row-group min/max of `filename` (no audio read).
Out: CSV config, shard, bytes, rg, n, fmin, fmax."""
import requests, struct, io, os, sys, pandas as pd, pyarrow.parquet as pq
from concurrent.futures import ThreadPoolExecutor
REPO = "bens-bots/marrs-global-coral-reef-soundscapes"
API = f"https://huggingface.co/api/datasets/{REPO}/tree/main"
RES = f"https://huggingface.co/datasets/{REPO}/resolve/main/"
out = sys.argv[1]
cfgs = [x["path"] for x in requests.get(API).json() if x["path"].startswith("raw_") and x["path"].split("_")[-1][0] in "HDR"]
shards = [(c, x["path"], x["size"]) for c in cfgs for x in requests.get(f"{API}/{c}").json() if x["path"].endswith(".parquet")]
print(len(cfgs), "configs", len(shards), "shards", flush=True)
def one(s):
    c, p, size = s
    for k in range(5):
        try:
            b = requests.get(RES + p, headers={"Range": "bytes=-131072"}, timeout=60).content
            flen = struct.unpack("<I", b[-8:-4])[0]
            assert b[-4:] == b"PAR1" and flen + 8 <= len(b)
            m = pq.ParquetFile(io.BytesIO(b"PAR1" + b[-(flen + 8):])).metadata
            fi = [m.schema.column(i).path for i in range(m.num_columns)].index("filename")
            rows = []
            for g in range(m.num_row_groups):
                st = m.row_group(g).column(fi).statistics
                rows.append(dict(config=c, shard=os.path.basename(p), bytes=size, rg=g, n=m.row_group(g).num_rows,
                                 fmin=st.min, fmax=st.max))
            return rows
        except Exception as e:
            err = e
    print("FAIL", p, err, flush=True); return []
with ThreadPoolExecutor(8) as ex:
    res = [r for rr in ex.map(one, shards) for r in rr]
pd.DataFrame(res).to_csv(out + ".tmp", index=False); os.replace(out + ".tmp", out)
print("rowgroups", len(res))
