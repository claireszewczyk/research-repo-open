"""Aggregate spot checks, score pre-registered predictions, Holm-correct label sanity, build datasets.csv."""
import json, glob, csv, re, os
import numpy as np

R = 'DATA_DIR/check/results'
spots = []
for f in sorted(glob.glob(f'{R}/spot/*.json')):
    spots.append(json.load(open(f)))

NOTES = {  # one-line human notes written after reading each spot result
}
rows = []
for r in spots:
    lab = r.get('labels') or {}
    san = r.get('sanity') or {}
    ubm = r.get('ubm') or {}
    raw0 = (r.get('raw') or [{}])[0]
    mont = ubm.get('montage') or {}
    rows.append(dict(
        id=r['id'], status=r.get('status'), withheld_reason=r.get('reason', ''),
        picked=';'.join(p['key'].split('/', 1)[-1] for p in r.get('picked', [])) or ';'.join(s['key'] for s in r.get('size_checks', [])[:1]),
        payload_MB=round(sum(p.get('payload_bytes', 0) for p in r.get('picked', [])) / 1e6, 1) if r.get('picked') else '',
        size_ok=r.get('size_ok'), header_ok=r.get('header_ok'), events_beyond_end=r.get('events_beyond_end'),
        n_channels=raw0.get('n_channels', ''), sfreq=raw0.get('sfreq', r.get('sfreq', '')), duration_s=raw0.get('duration_s', ''),
        ch_types='|'.join(raw0.get('ch_types', [])), flat_frac=raw0.get('flat_fraction_mid60s', ''),
        first_channels='|'.join(raw0.get('first_channels', [])[:6]),
        label_column=lab.get('label_column', r.get('label_column', lab.get('source', ''))), events_file=r.get('events_file', ''),
        label_counts=json.dumps(lab.get('value_counts', ''))[:300], label_error=lab.get('error', ''),
        other_markers=json.dumps(lab.get('other_markers', ''))[:120],
        ubm_ok=ubm.get('ok'), ubm_device=ubm.get('device', ''), ubm_err=(ubm.get('err') or '')[:200],
        names_in_1005=mont.get('names_in_standard_1005', ''), biosemi_names=mont.get('biosemi_ABCD_names', ''), numeric_names=mont.get('numeric_names', ''),
        sanity_eligible=san.get('eligible', ''), sanity_classes='|'.join(san.get('classes', [])), sanity_n='|'.join(map(str, san.get('n', []))),
        bal_acc=san.get('bal_acc', ''), ci95='|'.join(map(str, san.get('ci95', []))), null_95=san.get('null_95', ''), p_perm=san.get('p_perm', ''),
        sanity_reason=san.get('reason', ''), exception=(r.get('exception') or '')[:200], seconds=r.get('seconds', ''),
        description=(raw0.get('description') or '')[:200]))

# Holm across eligible sanity tests
elig = [x for x in rows if x['sanity_eligible'] is True]
ps = np.array([x['p_perm'] for x in elig], float)
order = np.argsort(ps); m = len(ps); adj = np.empty(m); run = 0
for rank, i in enumerate(order):
    run = max(run, min(1, (m - rank) * ps[i])); adj[i] = run
for x, a in zip(elig, adj):
    x['p_holm'] = round(float(a), 4); x['sanity_pass_holm'] = bool(a < 0.05)
for x in rows:
    x.setdefault('p_holm', ''); x.setdefault('sanity_pass_holm', '')

keys = list(rows[0].keys())
for x in rows:
    for k in keys + ['p_holm', 'sanity_pass_holm']: x.setdefault(k, '')
with open(f'{R}/spot_summary.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, list(rows[0].keys())); w.writeheader(); [w.writerow(x) for x in rows]

# ---- predictions ----
counted = [x for x in rows if x['status'] != 'WITHHELD']
n = len(counted)
full = sum(x['status'] == 'FULL PASS' for x in counted)
on = [x for x in counted if x['id'].startswith('ds')]
mism = sum(x['size_ok'] is False for x in on)
opened = [x for x in counted if x['n_channels'] != '' or x['ubm_ok'] in (True, False)]
ubm_ok = sum(x['ubm_ok'] is True for x in opened)
san_pass = sum(x['sanity_pass_holm'] is True for x in elig)
san_n = sum(1 for x in elig)
pred = dict(
    n_spot_checked=n, withheld=[x['id'] for x in rows if x['status'] == 'WITHHELD'],
    P1=dict(predicted='22/31 FULL PASS; pass bar >=18/31', observed=f'{full}/{n}', observed_frac=round(full / n, 3),
            bar_scaled=f'>= {int(np.ceil(18 / 31 * n))}/{n}', verdict='PASS' if full >= np.ceil(18 / 31 * n) else 'FAIL'),
    P2=dict(predicted='0 listing/download size mismatches', observed=mism,
            note='but header/event checks found pre-truncated files that a listing match cannot catch', verdict='PASS' if mism == 0 else 'FAIL'),
    P3=dict(predicted='UBM processor accepts >=28 of those that open (scaled: >=90%)', observed=f'{ubm_ok}/{len(opened)}',
            verdict='PASS' if ubm_ok >= 0.9 * len(opened) else 'FAIL'),
    P4=dict(predicted='label sanity beats shuffled null after Holm in >=70% of eligible', observed=f'{san_pass}/{san_n}',
            verdict='PASS' if san_n and san_pass / san_n >= 0.7 else 'FAIL'),
)
json.dump(pred, open(f'{R}/predictions_scored.json', 'w'), indent=1)
print(json.dumps(pred, indent=1))
for x in rows:
    print(f"{x['id']:28s} {x['status']:9s} size={x['size_ok']} hdr={x['header_ok']} beyond={x['events_beyond_end']} ubm={x['ubm_ok']} 1005={x['names_in_1005']} "
          f"ba={x['bal_acc']} p={x['p_perm']} holm={x['p_holm']} {x['sanity_reason'][:40]} {x['ubm_err'][:60]}")
