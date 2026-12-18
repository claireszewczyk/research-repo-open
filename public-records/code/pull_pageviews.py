"""Fetch daily English Wikipedia pageviews (agent=user) for the Study D supplement list.
One request per article for the full range, slow pacing, backoff on 429. Generic User-Agent."""
import json, time, urllib.request, urllib.error, urllib.parse, os
OUT = os.path.join(os.path.dirname(__file__), '..', 'data', 'raw', 'wiki')
UA = 'public-data-research/1.0 (aggregate research script; low volume)'
ARTICLES = {  # supplement -> candidate titles, first that returns data wins
 'kratom':['Kratom'], 'tianeptine':['Tianeptine'], 'phenibut':['Phenibut'], 'melatonin':['Melatonin'],
 'ashwagandha':['Withania_somnifera'], 'turmeric':['Turmeric'], 'garcinia':['Garcinia_gummi-gutta'],
 'green_tea_extract':['Green_tea_extract'], 'red_yeast_rice':['Red_yeast_rice'], 'elderberry':['Sambucus_nigra'],
 'berberine':['Berberine'], 'cbd':['Cannabidiol'], 'delta8':['Delta-8-tetrahydrocannabinol','Delta-8-Tetrahydrocannabinol','Δ8-THC'],
 'dmaa':['Methylhexanamine','1,3-Dimethylamylamine'], 'yohimbine':['Yohimbine'], 'kava':['Kava'],
 'st_johns_wort':['Hypericum_perforatum'], 'biotin':['Biotin']}
def get(title):
    url = ('https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/en.wikipedia/all-access/user/'
           + urllib.parse.quote(title, safe='') + '/daily/2015070100/2024123100')
    for k in range(60):
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA}), timeout=60))
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
            if e.code == 429:  # honour Retry-After, plus a margin
                time.sleep(int(e.headers.get('retry-after', 60)) + 15); continue
            raise
    raise RuntimeError('gave up ' + title)
for sup, titles in ARTICLES.items():
    f = os.path.join(OUT, sup + '.json')
    if os.path.exists(f): continue
    for t in titles:
        d = get(t); time.sleep(45)
        if d and d.get('items'):
            json.dump({'title': t, 'items': [(i['timestamp'][:8], i['views']) for i in d['items']]}, open(f, 'w'))
            print(sup, t, len(d['items']), flush=True); break
    else: print(sup, 'NO DATA', flush=True)
