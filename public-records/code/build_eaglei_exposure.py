"""Stream EAGLE-I county outage snapshots (15-min, UTC) and build two exposure tables, then delete the raw file.

Outputs (data/derived/):
  eaglei_county_hour_{year}.parquet : fips, hour_utc, max_out (max customers_out over the hour's snapshots)
                                      kept only where max_out >= 1% of county customers (MCC) or >= 500 customers
  eaglei_national_day_{year}.parquet: date_utc, mean_out (mean over snapshots of national customers_out),
                                      n_snapshots
Source: Brelsford et al., EAGLE-I outage data 2014-2025, figshare 10.6084/m9.figshare.24237376 (CC BY 4.0).
No outcome data is used here.
"""
import os, sys, subprocess, pandas as pd

FILES = {2015: 42547822, 2016: 42547825, 2017: 42547828, 2018: 42547879, 2019: 42547885,
         2020: None, 2021: None, 2022: None, 2023: None, 2024: None}
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
RAW = os.path.join(ROOT, "data", "raw", "eaglei"); DER = os.path.join(ROOT, "data", "derived")
os.makedirs(RAW, exist_ok=True); os.makedirs(DER, exist_ok=True)

import json, urllib.request
lst = json.load(urllib.request.urlopen("https://api.figshare.com/v2/articles/24237376/files?page_size=50"))
for f in lst:
    if f["name"].startswith("eaglei_outages_"):
        y = int(f["name"][15:19]);
        if y in FILES: FILES[y] = f["id"]
mcc = pd.read_csv(os.path.join(RAW, "MCC.csv"), encoding="utf-8-sig")
mcc = mcc[pd.to_numeric(mcc.County_FIPS, errors="coerce").notna()]
mcc["fips"] = mcc.County_FIPS.astype(int)
cust = mcc.set_index("fips").Customers

for year in [int(a) for a in sys.argv[1:]] or sorted(FILES):
    out_ch = os.path.join(DER, f"eaglei_county_hour_{year}.parquet")
    if os.path.exists(out_ch):
        print("skip", year); continue
    path = os.path.join(RAW, f"eaglei_outages_{year}.csv")
    subprocess.run(["curl", "-sL", "--retry", "5", "-o", path, f"https://ndownloader.figshare.com/files/{FILES[year]}"], check=True)
    ch_parts, nat_parts = [], []
    hdr = open(path).readline().strip().split(",")
    oc = "customers_out" if "customers_out" in hdr else "sum"   # 2023 file names the column 'sum'
    for ch in pd.read_csv(path, chunksize=5_000_000, dtype={"fips_code": "str", oc: "float64"},
                          usecols=["fips_code", oc, "run_start_time"]):
        ch = ch.rename(columns={oc: "customers_out"})
        ch = ch[pd.to_numeric(ch.fips_code, errors="coerce").notna()].copy(); ch["fips_code"] = ch.fips_code.astype(int)
        t = pd.to_datetime(ch.run_start_time)
        ch = ch.assign(hour_utc=t.dt.floor("h"), snap=t)
        ch_parts.append(ch.groupby(["fips_code", "hour_utc"]).customers_out.max())
        nat_parts.append(ch.groupby("snap").customers_out.sum())
    chh = pd.concat(ch_parts).groupby(level=[0, 1]).max().rename("max_out").reset_index().rename(columns={"fips_code": "fips"})
    chh["customers"] = chh.fips.map(cust)
    chh = chh[(chh.max_out >= 500) | (chh.max_out >= 0.01 * chh.customers)]
    chh.to_parquet(out_ch, index=False)
    nat = pd.concat(nat_parts).groupby(level=0).sum()
    natd = nat.groupby(nat.index.floor("D")).agg(["mean", "size"]).rename(columns={"mean": "mean_out", "size": "n_snapshots"})
    natd.index.name = "date_utc"; natd.reset_index().to_parquet(os.path.join(DER, f"eaglei_national_day_{year}.parquet"), index=False)
    os.remove(path)
    print(year, len(chh), "county-hours kept;", len(natd), "days", flush=True)
