"""Study D outcome: CAERS reports per supplement (brand-name text match), 2015-07-01..2024-12-31.
Stores only date_created, date_started, outcomes, plus the supplement label. No consumer fields."""
import json, time, urllib.request, urllib.parse, urllib.error, os
import pandas as pd
D = os.path.join(os.path.dirname(__file__), '..', 'data', 'derived')
TERMS = {'kratom':'kratom','tianeptine':'tianeptine','phenibut':'phenibut','melatonin':'melatonin',
 'ashwagandha':'ashwagandha','turmeric':'turmeric','garcinia':'garcinia','green_tea_extract':'"green tea"',
 'red_yeast_rice':'"red yeast"','elderberry':'elderberry','berberine':'berberine','cbd':'cbd',
 'delta8':'"delta 8"','dmaa':'dmaa','yohimbine':'yohimbe','kava':'kava','st_johns_wort':'"st john"','biotin':'biotin'}
def get(params):
    url = 'https://api.fda.gov/food/event.json?' + urllib.parse.urlencode(params)
    for k in range(6):
        try: return json.load(urllib.request.urlopen(url, timeout=60))
        except urllib.error.HTTPError as e:
            if e.code == 404: return {'results': [], 'meta': {'results': {'total': 0}}}
            time.sleep(10 * (k + 1))
        except Exception: time.sleep(10 * (k + 1))
    raise RuntimeError(url)
rows = []
for sup, term in TERMS.items():
    for y0, y1 in [('20150701','20171231'),('20180101','20201231'),('20210101','20241231')]:
        q = f'products.name_brand:{term} AND date_created:[{y0} TO {y1}]'
        skip = 0
        while True:
            d = get({'search': q, 'limit': 1000, 'skip': skip}); time.sleep(0.5)
            res = d.get('results', [])
            for r in res:
                rows.append((sup, r.get('report_number'), r.get('date_created'), r.get('date_started'), '|'.join(r.get('outcomes', []))))
            tot = d['meta']['results']['total']; skip += 1000
            if skip >= tot or not res: break
            if skip >= 25000: print('TRUNCATED', sup, y0); break
    print(sup, sum(1 for r in rows if r[0] == sup), flush=True)
df = pd.DataFrame(rows, columns=['supplement', 'report_number', 'date_created', 'date_started', 'outcomes'])
df.to_parquet(os.path.join(D, 'caers_supplement_reports.parquet'))
print('done', len(df))
