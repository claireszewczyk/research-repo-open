"""Pre-registered, metadata-only shard selection (no audio, no labels beyond config names).
Rule:
 1. Row-group filename min/max (parquet footer) -> each row group covers a continuous interval at the
    4-min duty cycle. A (date, hour) cell is 'covered' by a row group if any 4-min slot of the interval
    falls in it.
 2. Per country, common cells = cells covered by every H and D site of the country, excluding each
    site's first and last calendar day of recording.
 3. Each H and D site: the 2 shards with the most 4-min slots inside the common cells (ties -> lower index).
    Each R site: the 1 shard with the most slots inside the common cells.
Output: work/selected_shards.csv, work/common_cells.csv
"""
import sys, pandas as pd, numpy as np

d = pd.read_csv(sys.argv[1])
d["country"] = d.config.str.split("_").str[1]
d["site"] = d.config.str.split("_").str[2]
d["cls"] = d.site.str[0]
d["tmin"] = pd.to_datetime(d.fmin.str.extract(r"(\d{8}_\d{6})")[0], format="%Y%m%d_%H%M%S")
d["tmax"] = pd.to_datetime(d.fmax.str.extract(r"(\d{8}_\d{6})")[0], format="%Y%m%d_%H%M%S")


def slots(row):
    return pd.date_range(row.tmin, row.tmax, freq="4min")


cells_by_site = {}
for cfg, g in d.groupby("config"):
    ts = pd.DatetimeIndex(np.concatenate([slots(r).values for r in g.itertuples()]))
    days = sorted(set(ts.date))
    ts = ts[(ts.date != days[0]) & (ts.date != days[-1])]
    cells_by_site[cfg] = set(zip(ts.date.astype(str), ts.hour))

sel, common_rows = [], []
for country, g in d.groupby("country"):
    hd = sorted(c for c in g.config.unique() if c.split("_")[2][0] in "HD")
    common = set.intersection(*[cells_by_site[c] for c in hd])
    for (dt, hr) in sorted(common):
        common_rows.append(dict(country=country, date=dt, hour=hr))
    for cfg, gs in g.groupby("config"):
        k = 2 if cfg.split("_")[2][0] in "HD" else 1
        score = {}
        for shard, gg in gs.groupby("shard"):
            ts = pd.DatetimeIndex(np.concatenate([slots(r).values for r in gg.itertuples()]))
            score[shard] = sum((str(t.date()), t.hour) in common for t in ts)
        order = sorted(score, key=lambda s: (-score[s], s))[:k]
        for s in order:
            sel.append(dict(config=cfg, country=country, site=cfg.split("_")[2], shard=s,
                            slots_in_common=score[s], bytes=int(gs[gs.shard == s].bytes.iloc[0])))
sel = pd.DataFrame(sel)
sel.to_csv("work/selected_shards.csv", index=False)
pd.DataFrame(common_rows).to_csv("work/common_cells.csv", index=False)
print(sel.groupby("country").agg(n=("shard", "size"), GB=("bytes", lambda x: x.sum() / 1e9),
                                 min_slots=("slots_in_common", "min")))
cc = pd.DataFrame(common_rows)
print(cc.groupby("country").agg(cells=("hour", "size"), days=("date", "nunique"), hours=("hour", "nunique")))
print("total GB", sel.bytes.sum() / 1e9, "shards", len(sel))
