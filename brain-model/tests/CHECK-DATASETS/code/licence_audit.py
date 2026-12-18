"""Licence audit for Hugging Face rows: card licence tag, licence statements in the card text, and any LICENSE file in the repo (original source terms)."""
import json, re, urllib.request, csv, os
from concurrent.futures import ThreadPoolExecutor
H = {h['id']: h for h in json.load(open('results/hf_cards.json'))}
EXTRA = ['dronefreak/Apnea-ECG', 'maia-grupo25/sleep-edfx-data', 'braindecode/physionet', 'braindecode/chbmit', 'dronefreak/EEG-Mental-Arithmetic']
def j(u): return json.loads(urllib.request.urlopen(u, timeout=60).read())
def txt(u, n=20000):
    try: return urllib.request.urlopen(u, timeout=60).read(n).decode('utf-8', 'replace')
    except Exception: return None
def one(i):
    o = {'id': i}
    try:
        m = j(f'https://huggingface.co/api/datasets/{i}')
        o['card_license_tag'] = (m.get('cardData') or {}).get('license')
        sib = [s['rfilename'] for s in m.get('siblings', [])]
    except Exception as e:
        o['err'] = repr(e); return o
    rd = txt(f'https://huggingface.co/datasets/{i}/raw/main/README.md', 60000) or ''
    lines = [l.strip() for l in rd.splitlines() if re.search(r'licen[cs]e|ODC|Open Data Commons|CC[ -]BY|creative commons|non-?commercial|terms of use|citation required', l, re.I)]
    o['card_licence_lines'] = [re.sub(r'\s+', ' ', l)[:300] for l in lines[:8]]
    lic_files = [s for s in sib if re.search(r'(^|/)(LICEN[CS]E[^/]*|COPYING[^/]*)$', s, re.I)][:3]
    o['licence_files'] = {}
    for f in lic_files:
        t = txt(f'https://huggingface.co/datasets/{i}/raw/main/{f}', 4000) or ''
        o['licence_files'][f] = re.sub(r'\s+', ' ', t)[:600]
    return o
ids = list(H) + [e for e in EXTRA if e not in H]
with ThreadPoolExecutor(8) as ex: res = list(ex.map(one, ids))
json.dump(res, open('results/licence_audit_raw.json', 'w'), indent=1)
for r in res:
    print('##', r['id'], '| tag:', r.get('card_license_tag'), '| files:', list(r.get('licence_files', {})), r.get('err', ''))
    for l in r.get('card_licence_lines', [])[:4]: print('   L:', l[:220])
    for f, t in r.get('licence_files', {}).items(): print('   F:', f, t[:220])
