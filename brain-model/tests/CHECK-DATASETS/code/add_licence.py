"""Add licence columns to datasets.csv (HF card licence, original-source licence where verifiable on a reachable host, flag)."""
import csv, json
R = {r['id']: r for r in json.load(open('results/licence_audit_raw.json'))}
OK_FOR_NC = 'compatible with non-commercial research'
# original licence: (licence, where it was verified)
ORIG = {
 'dronefreak/HMC-Sleep-Staging': ('CC BY 4.0', 'original/LICENSE.txt shipped in the HF repo (PhysioNet copy)'),
 'dronefreak/Siena-Scalp-EEG': ('CC BY 4.0', 'original/LICENSE.txt shipped in the HF repo (PhysioNet copy)'),
 'dronefreak/EEG-Motor-Movement-Imagery': ('CC0', 'OpenNeuro ds004362 dataset_description.json (same data)'),
 'braindecode/physionet': ('CC0', 'OpenNeuro ds004362 dataset_description.json (same data, EEGMMI)'),
 'dronefreak/Wearable-Exam-Stress': ('ODC-By 1.0', 'LICENSE.txt shipped in the HF repo from the original package'),
 'dronefreak/BIDMC-PPG-Respiration': ('PhysioNet terms for modified data files (MIMIC II-derived)', 'LICENSE.txt shipped in the HF repo; physionet.org itself blocked'),
 'braindecode/bcic2a': ('CC BY-ND 4.0 (second-hand)', 'BNCI statement quoted on raei/Brunner-2008 card; bnci-horizon-2020.eu blocked'),
 'raei/Brunner-2008-BCICompetition2008GrazDataSetA': ('CC BY-ND 4.0 (second-hand)', 'card quotes BNCI Horizon 2020 listing; host blocked'),
 'Terrycz/ECOG-ds005574': ('CC0', 'OpenNeuro ds005574 dataset_description.json'),
 '247-ECoG/Podcast': ('CC0 (probable)', 'name matches OpenNeuro ds005574 "Podcast" ECoG (CC0); card gives no source, unconfirmed'),
 'Belykh-Lab/hup-multi-center-cleaned-combined-ieeg': ('CC0 for the HUP part', 'OpenNeuro ds004100; other centres not verified'),
 'Twu31/ssvep-jfpm-12target': ('CC BY 4.0', 'original release by its creator (card)'),
 'NeuroTec/SWEC_iEEG_Dataset': ('CDLA-Permissive-2.0', 'original release by the recording lab (card)'),
 'cangyeone/SeismicX-Cont-mini': ('layered terms, NC research', 'original release (LICENSE + LICENSE_CLARIFICATION.md in repo)'),
 'geodynamic-array-lab/broadband-seismic-raw-waveforms': ('CC BY-NC-SA 4.0', 'original release by its creator (card)'),
 'ThomasTheMaker/ptb-xl-ecg': ('CC BY 4.0', 'LICENSE.txt shipped in the HF repo'),
}
FLAG = {}
for i, r in R.items():
    tag = (r.get('card_license_tag') or '').lower()
    if not tag or tag == 'unknown':
        if i in ORIG and ORIG[i][0].startswith(('CC0', 'CC BY 4', 'ODC')):
            FLAG[i] = 'MISSING on mirror card; original licence found (see licence_original) - cite the original'
        elif i in ORIG and 'ND' in ORIG[i][0]:
            FLAG[i] = 'MISSING on mirror card; original is CC BY-ND, and this windowed copy is itself a derivative - research use OK, do not redistribute derived data'
        else:
            FLAG[i] = 'MISSING: no licence on card or in repo, original not verifiable here - do not use until clarified'
    elif tag in ('cc-by-4.0', 'odc-by', 'cc0-1.0', 'mit', 'cdla-permissive-2.0'):
        FLAG[i] = ''
    elif tag == 'cc-by-nd-4.0':
        FLAG[i] = 'CC BY-ND: use for research OK; no redistribution of modified/derived data'
    elif tag == 'cc-by-nc-sa-4.0':
        FLAG[i] = 'NC-SA: ' + OK_FOR_NC + '; derived data must be shared under the same licence'
    elif tag == 'other':
        FLAG[i] = 'custom terms (card: non-commercial scientific research, upstream-compatible) - ' + OK_FOR_NC + '; read LICENSE'
    elif tag == 'cc-by-sa-4.0':
        FLAG[i] = 'card tag (CC BY-SA 4.0) contradicts card text (CC BY 4.0) - treat as CC BY-SA until clarified'
FLAG['dronefreak/BIDMC-PPG-Respiration'] = 'card tag ODC-By does not match the repo LICENSE.txt (PhysioNet modified-data terms, MIMIC II-derived) - check the PhysioNet terms by hand before publishing'
FLAG['braindecode/mdd_mumtaz2016'] = FLAG.get('braindecode/mdd_mumtaz2016', '') + '; also a diagnosis dataset (MDD) - out of scope for this project'
rows = list(csv.DictReader(open('datasets.csv')))
keys = list(rows[0].keys())
new = ['licence_hf_card', 'licence_original', 'licence_original_source', 'licence_flag']
i0 = keys.index('licence') + 1
keys = keys[:i0] + new + keys[i0:]
extra = [i for i in R if i not in {r['id'] for r in rows}]
for i in extra:
    rows.append(dict(source='huggingface', id=i, good_for='HF card only (not opened); added for licence audit',
                     url=f'https://huggingface.co/datasets/{i}'))
for r in rows:
    i = r['id']
    if r['source'] == 'huggingface':
        a = R.get(i, {})
        r['licence_hf_card'] = a.get('card_license_tag') or 'none'
        r['licence_original'], r['licence_original_source'] = ORIG.get(i, ('not verified', 'original host blocked or not identified'))
        r['licence_flag'] = FLAG.get(i, '')
    else:
        r['licence_hf_card'] = ''
        lic = (r.get('licence') or '').strip()
        r['licence_original'] = lic or 'none stated'
        r['licence_original_source'] = 'OpenNeuro dataset_description.json'
        r['licence_flag'] = '' if lic else 'no License field in dataset_description.json (OpenNeuro default is CC0) - confirm before publishing'
with open('datasets.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, keys, extrasaction='ignore'); w.writeheader()
    for r in rows: w.writerow({k: r.get(k, '') for k in keys})
hf = [r for r in rows if r['source'] == 'huggingface']
print(len(rows), 'rows;', len(hf), 'HF;', sum(bool(r['licence_flag']) for r in hf), 'HF flagged;',
      sum(bool(r['licence_flag']) for r in rows if r['source'] != 'huggingface'), 'OpenNeuro flagged')
for r in hf: print(f"{r['id'][:48]:48s} card={r['licence_hf_card'][:14]:14s} orig={r['licence_original'][:34]:34s} FLAG={r['licence_flag'][:70]}")
