"""Study E exposure: HMS smoke over the 100 pre-specified airports, daily 2006-01-01..2025-01-14.
Downloads each daily zip into memory, tests airport points, keeps only the airport-day table."""
import io, zipfile, datetime as dt, urllib.request, urllib.error, os, sys, time
from concurrent.futures import ThreadPoolExecutor
import pandas as pd, shapefile
from shapely.geometry import shape, Point
from shapely.prepared import prep
D = os.path.join(os.path.dirname(__file__), '..', 'data')
isd = sys.argv[1]
s = pd.read_csv(isd, dtype=str); s = s[(s.CTRY == 'US') & s.ICAO.notna() & s.LAT.notna()]
s = s.sort_values('END').drop_duplicates('ICAO', keep='last')
s['lat'] = s.LAT.astype(float); s['lon'] = s.LON.astype(float)
s = s[(s.lat > 24) & (s.lat < 50) & (s.lon > -125) & (s.lon < -66)]  # contiguous US
f = pd.read_parquet(os.path.join(D, 'derived', 'faa_strikes_deid.parquet'))
f['date'] = pd.to_datetime(f.INCIDENT_DATE, format='%m/%d/%y %H:%M:%S', errors='coerce')
disc = f[(f.date >= '2006-01-01') & (f.date <= '2014-12-31') & f.AIRPORT_ID.isin(s.ICAO)]
top = disc.AIRPORT_ID.value_counts().head(100).index.tolist()
ap = s.set_index('ICAO').loc[top, ['lat', 'lon']].reset_index()
ap.to_csv(os.path.join(D, 'derived', 'studyE_airports.csv'), index=False)
pts = [(r.ICAO, Point(r.lon, r.lat)) for r in ap.itertuples()]
BASE = 'https://satepsanone.nesdis.noaa.gov/pub/FIRE/web/HMS/Smoke_Polygons/Shapefile/'
def one(day):
    u = f'{BASE}{day:%Y}/{day:%m}/hms_smoke{day:%Y%m%d}.zip'
    for k in range(5):
        try:
            b = urllib.request.urlopen(u, timeout=60).read(); break
        except urllib.error.HTTPError as e:
            if e.code == 404: return [(day, i, None, None) for i, _ in pts]  # missing file
            time.sleep(5 * (k + 1))
        except Exception: time.sleep(5 * (k + 1))
    else: return [(day, i, None, None) for i, _ in pts]
    try:
        z = zipfile.ZipFile(io.BytesIO(b)); n = z.namelist()
        g = lambda e: io.BytesIO(z.read([x for x in n if x.lower().endswith(e)][0]))
        r = shapefile.Reader(shp=g('.shp'), dbf=g('.dbf'), shx=g('.shx'))
        polys = []
        for sr in r.iterShapeRecords():
            try: geo = shape(sr.shape.__geo_interface__)
            except Exception: continue
            if not geo.is_valid: geo = geo.buffer(0)
            dens = str(sr.record['Density']).strip() if 'Density' in r.fields[1:][-1] or True else 'NA'
            polys.append((prep(geo), dens))
    except Exception:
        return [(day, i, None, None) for i, _ in pts]
    out = []
    for i, p in pts:
        hit = [d for g_, d in polys if g_.contains(p)]
        out.append((day, i, int(bool(hit)), int(any(d in ('Medium', 'Heavy') for d in hit)) if hit else 0))
    return out
days = [dt.date(2006, 1, 1) + dt.timedelta(n) for n in range((dt.date(2025, 1, 14) - dt.date(2006, 1, 1)).days + 1)]
rows = []
with ThreadPoolExecutor(4) as ex:
    for k, res in enumerate(ex.map(one, days)):
        rows += res
        if k % 365 == 0: print(days[k], flush=True)
df = pd.DataFrame(rows, columns=['date', 'airport', 'smoke', 'heavy'])
df.to_parquet(os.path.join(D, 'derived', 'hms_airport_day.parquet'))
print('done', len(df), df.smoke.isna().groupby(df.date.map(lambda d: d.year)).mean().round(3).to_dict())
