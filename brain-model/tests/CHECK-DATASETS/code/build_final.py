"""Final datasets.csv: survey table + spot-check outcome + pair group + good-for note + known-bad flag."""
import csv, json, re
R = 'DATA_DIR/check/results'
rows = list(csv.DictReader(open(f'{R}/datasets_auto.csv')))
spot = {r['id']: r for r in csv.DictReader(open(f'{R}/spot_summary.csv'))}
traps = json.load(open(f'{R}/title_modality_traps.json'))
dups = json.load(open(f'{R}/duplicate_names.json'))
dupof = {}
for name, L in dups.items():
    ids = [x[0] for x in L]
    for i in ids: dupof[i] = '|'.join(j for j in ids if j != i)

PAIR = {  # group name used in second_dataset_pairs.md
 'sleep-human': 'ds005555 ds007181 ds005207 ds005185 ds005178 ds004348 braindecode/isruc-sleep dronefreak/HMC-Sleep-Staging dronefreak/Sleep-Accel',
 'sleep-animal': 'ds006366 ds006269',
 'eyes-closed-open': 'ds003478 ds005305 ds007823 ds007558 ds004148 ds006036 ds005385',
 'motor-imagery': 'ds007221 ds004362 ds005342 ds008446 ds008465 dronefreak/EEG-Motor-Movement-Imagery braindecode/bcic2a',
 'scalp-seizure': 'dronefreak/Siena-Scalp-EEG ds005873',
 'breathing-ppg': 'dronefreak/BIDMC-PPG-Respiration ds002785 ds003592',
 'mental-arithmetic': 'braindecode/arithmetic_zyma2019',
 'p300': 'ds007056 ds003190 ds003061 ds003490',
 'mmn': 'ds007069 ds005429 ds008198 ds004837',
 'ern-flanker': 'ds007139 ds004602 ds004883',
 'n400': 'ds007052 ds004940 ds004860',
 'n170-faces': 'ds007096 ds000117',
 'ssvep': 'ds008081 ds004745 Twu31/ssvep-jfpm-12target',
 'seizure-ieeg': 'ds004100 ds003029 ds007445',
 'ieeg-sleep-wake': 'ds003876 ds003498',
 'wearable-seizure': 'ds005873',
 'tms-eeg': 'ds002094 ds008037 ds005779 ds004024',
 'meditation': 'ds008836 ds001787 ds003969 ds006110',
 'sedation': 'ds005620 ds004541 ds003380',
 'infant': 'ds005106 ds003825 ds004635 ds005343 ds002181',
 'speech-meg': 'ds007870 ds007523 ds006468',
 'meg-visual': 'ds003392',
 'phantom': 'ds004784',
}
grp = {}
for g, ids in PAIR.items():
    for i in ids.split(): grp.setdefault(i, []).append(g)

KNOWN_BAD = {
 'dronefreak/EEG-Motor-Movement-Imagery': 'same data as ds004362 on OpenNeuro: never use the two as two datasets',
 'braindecode/arithmetic_zyma2019': 'one condition per recording: label = file',
 'dronefreak/Sleep-Accel': 'old R&K scoring (N4) mixed with AASM; 27% of rows outside PSG; irregular sampling',
 'ds003570': 'listening oddball not performance; 10/40 truncated', 'ds008427': 'S3 objects 403', 'ds003059': 'fMRI only', 'ds006072': 'fMRI only',
 'ds004577': 'mostly eyes-closed/sleep, not infant wake', 'ds006695': '3-electrode forehead patch only', 'ds004040': 'rating mapping unconfirmed; rest is imagery',
 'ds005620': 'no continuous induction', 'ds004541': 'n=7; duplicate session; channels.tsv errors', 'ds003029': 'UMF centre truncated on S3',
 'ds004572': 'sub-52 missing trials; eye-state confound', 'ds006437': 'no sham; n=9', 'ds006890': 'no accelerometer; EMG confound; run order = label',
 'ds004473': 'contacts far from hand cortex', 'ds004770': 'rest is separate recording', 'ds003838': 'no breathing channel', 'ds006848': 'no breathing channel',
 'ds003592': 'some recordings ~30 s; only site 1 usable', 'ds002094': 'no sham', 'ds004120': 'sub-04 all channels flat', 'ds008446': 'events.tsv is a per-sample trigger dump',
 'ds008082': 'duplicate of ds007823', 'ds009198': 'duplicate of ds007823', 'ds005207': 'stages only in acq-PSGScoring_events.tsv',
 'ds003876': 'EDF names "POL X" vs channels.tsv "X"; sleep/wake is a file label', 'ds003392': 'raw MaxShield MEG (needs MaxFilter / allow_maxshield)',
 'ds000117': 'MEG runs 860-885 MB each', 'ds004745': 'channels named 1..8 (no positions); n=6',
}
GOOD = {
 'ds005555': 'human sleep staging (use stage_hum from acq-psg; split by person; rename PSG_ channels)',
 'ds007181': 'human sleep staging, second lab (stages only; clinical cohort, no group claims)',
 'ds005207': 'sleep staging PSG + cEEGrid device pair (labels in *Scoring_events.tsv)',
 'ds006366': 'mouse sleep W/NREM/REM, 5 labs (stage key undocumented)',
 'braindecode/isruc-sleep': 'windowed human sleep (6 ch, 200 Hz); needs concatenation; licence unknown',
 'ds007221': 'motor imagery L/R/feet, 84 people, two environments',
 'ds005342': 'lower-limb motor imagery (sit/stand)',
 'ds008446': 'finger motor imagery (collapse per-sample events first)',
 'ds007056': 'P300 visual oddball, 3 sites, ~286 people (site-wise holdout)',
 'ds007069': 'MMN auditory oddball, 3 sites, ~281 people',
 'ds003061': 'auditory P300 (meditators, India)',
 'ds004148': 'EO/EC + cognitive states, 60 people x 3 sessions (EO/EC are separate files)',
 'ds005305': 'EO/EC within-file blocks, 165 people (BioSemi names)',
 'ds003478': 'EO/EC within-file 1-min blocks, 122 people',
 'ds007823': 'EO/EC, 173 people (duplicated as ds008082/ds009198; EDF discontinuities)',
 'ds007558': 'EO/EC + photic + hyperventilation, 67 people',
 'ds006036': 'EO/EC + photic stimulation (clinical protocol; integrity only)',
 'ds008081': 'SSVEP 10/12/15 Hz with realistic backgrounds, 30 people',
 'ds004745': 'SSVEP 2/4/8 Hz with artefact trials, 6 people',
 'Twu31/ssvep-jfpm-12target': 'SSVEP debug set, single person',
 'ds004100': 'iEEG seizure onset/offset, 58 patients (apply channels.tsv types)',
 'ds003029': 'iEEG seizures, multi-centre (drop UMF: truncated)',
 'ds003876': 'iEEG interictal asleep vs awake, 39 patients (file-level label)',
 'ds005873': 'wearable 2-ch behind-ear EEG seizure monitoring, 125 people (seizures rare per run)',
 'ds000117': 'MEG/EEG faces vs scrambled, 16 people (large files)',
 'ds003392': 'MEG visual motion localizer (raw MaxShield)',
 'ds007870': 'MEG audiobook listening (tone runs small; audiobook runs ~2 GB)',
 'ds001787': 'meditation with probe questions (ratings in code/ logs; 9 usable)',
 'ds004784': 'EEG phantom with artefact conditions (danger/negative control)',
 'dronefreak/HMC-Sleep-Staging': 'human sleep staging, 151 PSG nights (HMC, NL); samples file = 60 balanced uploader-picked epochs, full data in data/ shards (~15 GB)',
 'dronefreak/EEG-Motor-Movement-Imagery': 'EEGMMI motor imagery/execution, 109 people, 160 Hz; SAME DATA as OpenNeuro ds004362 (not a second dataset)',
 'dronefreak/Siena-Scalp-EEG': 'scalp EEG seizures, 14 patients, 512 Hz, 10-20 names; samples = uploader-picked 10-s windows',
 'dronefreak/BIDMC-PPG-Respiration': 'PPG/ECG/resp with breath annotations, 53 ICU records x 8 min, 125 Hz (continuous breathing-rate target)',
 'dronefreak/Sleep-Accel': 'Apple Watch accel + HR with PSG stages, 31 people (R&K N4 and unscored present; irregular sampling)',
 'braindecode/arithmetic_zyma2019': 'mental arithmetic vs rest, 36 people; one condition per recording (file-level label)',
 'braindecode/bcic2a': 'BCI IV-2a motor imagery, 9 people, 4 classes (windowed release)',
}
out = []
for r in rows:
    i = r['id']; s = spot.get(i, {})
    r['spot_check'] = s.get('status', '') if s else ''
    if s and s.get('status') != 'WITHHELD':
        bits = [f"size_ok={s['size_ok']}", f"header_ok={s['header_ok']}", f"events_beyond_end={s['events_beyond_end']}", f"ubm_ok={s['ubm_ok']}",
                f"label_col={s['label_column']}", f"names_in_10-05={s['names_in_1005']}"]
        if s['bal_acc'] != '': bits.append(f"label_sanity_balacc={s['bal_acc']} p_holm={s['p_holm']}")
        r['spot_check'] += ' (' + '; '.join(bits) + ')'
    r['second_dataset_group'] = '|'.join(grp.get(i, []))
    r['known_bad'] = KNOWN_BAD.get(i, '')
    if i in dupof: r['known_bad'] = (r['known_bad'] + '; ' if r['known_bad'] else '') + 'same name as ' + dupof[i]
    if i in GOOD: r['good_for'] = GOOD[i]
    elif r['source'] == 'openneuro-s3':
        tags = r.get('topic_tags', '')
        lab = 'labels in events.tsv' if r['label_location'].startswith('events') else 'NO events.tsv labels'
        r['good_for'] = f"auto: {tags.replace('|', ', ') or 'untagged'}; {lab}; n={r['n_subjects']}" + (' [check flags]' if r['flags'] else '')
    else:
        r['good_for'] = 'HF card only (not opened)'
    if r['source'] == 'huggingface' and re.match(r'dronefreak/|maia-grupo25/|braindecode/(physionet|chbmit|arithmetic|mdd)', i):
        r['known_bad'] = (r['known_bad'] + '; ' if r['known_bad'] else '') + 'third-party HF mirror of a blocked host (physionet/BNCI); owner approved use 2026-12-16'
    out.append(r)
for t in traps:
    out.append(dict(source='openneuro-s3', id=t[0], title=t[3], modality='NONE (' + '+'.join(t[1]) + ')', n_subjects=t[2],
                    known_bad='title implies EEG/MEG/sleep but no eeg/meg/ieeg folders on S3', good_for='trap: not ephys',
                    url=f'https://s3.amazonaws.com/openneuro.org/{t[0]}/'))
keys = ['source', 'id', 'title', 'modality', 'also', 'tasks', 'readme_summary', 'topic_tags', 'label_location', 'events_columns', 'label_values',
        'n_subjects', 'sfreq', 'n_channels', 'powerline', 'data_formats', 'n_data_files', 'data_GB', 'total_GB', 'licence', 'flags', 'tiny_examples',
        'known_bad', 'spot_check', 'second_dataset_group', 'good_for', 'url']
with open('DATA_DIR/check/datasets.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, keys, extrasaction='ignore'); w.writeheader()
    for r in out: w.writerow({k: r.get(k, '') for k in keys})
print(len(out), 'rows')
