"""Pre-pass (filename/date/time columns only) of the selected shards, then the pre-registered
clip selection: strict (date, hour) matching within country, cap 300 per H/D site, 200 per R; seed 0.
Also builds the hour-only-matched set (K4b sensitivity) from the same downloaded shards.
Out: work/clips_selected.csv (filename, config, shard, country, site, cls, date, hour, set)."""
import os, sys, numpy as np, pandas as pd, pyarrow.parquet as pq
from concurrent.futures import ThreadPoolExecutor
from huggingface_hub import HfFileSystem
REPO = "bens-bots/marrs-global-coral-reef-soundscapes"
sel = pd.read_csv("work/selected_shards.csv")
fs = HfFileSystem()
def one(r):
    for k in range(5):
        try:
            with fs.open(f"datasets/{REPO}/{r.config}/{r.shard}", "rb", block_size=2**20) as f:
                d = pq.ParquetFile(f).read(columns=["filename", "site", "date", "time", "country"]).to_pandas()
            d["config"] = r.config; d["shard"] = r.shard
            return d
        except Exception as e:
            err = e
    raise err
if not os.path.exists("work/shard_files.csv"):
    with ThreadPoolExecutor(8) as ex:
        allc = pd.concat(list(ex.map(one, sel.itertuples())))
    allc.to_csv("work/shard_files.csv", index=False)
allc = pd.read_csv("work/shard_files.csv", dtype=str)
allc["cfg_site"] = allc.config.str.split("_").str[2]
allc["cfg_country"] = allc.config.str.split("_").str[1]
# K-int checks
bad = (allc.site != allc.cfg_site) | (allc.filename.str.split("_").str[1] != allc.cfg_site)
dup = allc.filename.duplicated(keep=False)
print("K-int: site/prefix mismatches", int(bad.sum()), "duplicate filenames", int(dup.sum()))
assert bad.sum() == 0 and dup.sum() == 0
allc["hour"] = allc.time.str.zfill(6).str[:2].astype(int)
allc["cls"] = allc.cfg_site.str[0]
rng = np.random.default_rng(0)
def pick(df, keycols, cap):
    """round-robin over cells in a seeded shuffled order"""
    out = []
    groups = {k: g.sample(frac=1, random_state=0).filename.tolist() for k, g in df.groupby(keycols)}
    keys = list(groups); order = rng.permutation(len(keys))
    i = 0
    while len(out) < cap and any(groups.values()):
        for j in order:
            if groups[keys[j]] and len(out) < cap:
                out.append(groups[keys[j]].pop())
        i += 1
    return out
rows = []
for mode, keys in [("date_hour", ["date", "hour"]), ("hour_only", ["hour"])]:
    for country, g in allc.groupby("cfg_country"):
        hd = g[g.cls.isin(["H", "D"])]
        cellsets = [set(map(tuple, gg[keys].values)) for _, gg in hd.groupby("cfg_site")]
        common = set.intersection(*cellsets)
        incommon = g[[tuple(v) in common for v in g[keys].values]]
        nmin = incommon[incommon.cls.isin(["H", "D"])].groupby("cfg_site").size().min()
        print(mode, country, "common cells", len(common), "min clips/site in common", nmin)
        for site, gs in incommon.groupby("cfg_site"):
            cap = 200 if site[0] == "R" else 300
            for fn in pick(gs, keys, cap):
                rows.append(dict(filename=fn, set=mode))
out = pd.DataFrame(rows).merge(allc[["filename", "config", "shard", "cfg_country", "cfg_site", "cls", "date", "hour"]], on="filename")
out = out.rename(columns={"cfg_country": "country", "cfg_site": "site"})
out.to_csv("work/clips_selected.csv", index=False)
print(out.groupby(["set", "country", "cls"]).size().unstack())
u = out.drop_duplicates("filename")
print("unique clips to extract", len(u))
