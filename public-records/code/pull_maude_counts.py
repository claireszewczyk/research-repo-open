"""Pull aggregate daily MAUDE counts (by date_of_event) from openFDA for PREREG_C. No individual reports are stored."""
import json, os, time, urllib.parse, urllib.request, pandas as pd
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "data", "derived", "maude_daily_counts.parquet")
POWER = ["CAW", "NOU", "NQY", "BZD", "ITI", "LLI", "FNL", "LZH", "JCX", "NPF"]
CONTROL = ["IOR", "FNJ", "GCY"]
OUTAGE_TERMS = '(mdr_text.text:"power outage" OR mdr_text.text:"power outages" OR mdr_text.text:"power failure" OR mdr_text.text:"lost power" OR mdr_text.text:"loss of power" OR mdr_text.text:"blackout")'

def count(search):
    url = "https://api.fda.gov/device/event.json?search=" + urllib.parse.quote(search, safe=':+[]"()') + "&count=date_of_event"
    for i in range(5):
        try:
            return json.load(urllib.request.urlopen(url, timeout=120)).get("results", [])
        except urllib.error.HTTPError as e:
            if e.code == 404: return []
            time.sleep(5 * (i + 1))
        except Exception:
            time.sleep(5 * (i + 1))
    raise RuntimeError(url)

rows = []
for year in range(2015, 2025):
    rng = f"date_of_event:[{year}0101 TO {year}1231]"
    for code in POWER + CONTROL:
        for r in count(f"device.device_report_product_code:{code} AND {rng}"):
            rows.append(dict(series=code, group="power" if code in POWER else "control", date=r["time"], n=r["count"]))
        time.sleep(0.3)
    for r in count(f"{OUTAGE_TERMS} AND {rng}"):
        rows.append(dict(series="OUTAGE_MENTION", group="outage_mention", date=r["time"], n=r["count"]))
    print(year, len(rows), flush=True)
df = pd.DataFrame(rows); df["date"] = pd.to_datetime(df.date, format="%Y%m%d")
df.to_parquet(OUT, index=False); print(df.groupby("series").n.sum())
