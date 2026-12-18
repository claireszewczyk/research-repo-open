# Build results/datasets.csv from survey1/survey2 (+ HF cards)
import json, re, csv, io, collections
S1={r['ds']:r for r in json.load(open('results/survey1.json'))}
S2=json.load(open('results/survey2.json'))
def clean(s,n=200): return re.sub(r'\s+',' ',s or '').strip()[:n]
def readme_summary(t):
    if not t: return ''
    lines=[l.strip() for l in t.splitlines() if l.strip() and not l.strip().startswith(('#','=','-','*','|','!','[','<'))]
    return clean(' '.join(lines),300)
def events_info(h):
    if not h: return '', ''
    rows=list(csv.reader(io.StringIO(h),delimiter='\t'))
    if not rows: return '',''
    cols=rows[0]; vals=collections.Counter()
    for c in ('trial_type','value','event_type','stim_type','condition','description'):
        if c in cols:
            i=cols.index(c)
            for r in rows[1:-1]:
                if len(r)>i: vals[r[i]]+=1
            return ';'.join(cols), f"{c}: "+'|'.join(f'{k}' for k,_ in vals.most_common(8))
    return ';'.join(cols), ''
TAGS=[('sleep',r'\bsleep|hypnogra|polysomno|\bN[123]\b|\bREM\b'),('motor-imagery',r'motor imagery|\bMI\b|imagined movement'),
 ('motor-exec',r'finger tap|movement execution|reach|grasp|button press'),('p300/oddball',r'oddball|\bP300\b|\bP3\b|mismatch negativity|\bMMN\b'),
 ('ssvep',r'SSVEP|steady[- ]state visual'),('resting',r'resting[- ]state|eyes[- ](open|closed)'),('seizure',r'seizure|epilep|ictal'),
 ('anesthesia',r'anesth|propofol|sevoflur'),('auditory',r'auditory|listening|music|speech'),('visual',r'visual|faces?\b|images?'),
 ('memory',r'memory|n-back|working memory|sternberg'),('language',r'language|semantic|word|sentence|reading'),
 ('meditation',r'meditat'),('emotion',r'emotion|affect|valence'),('animal',r'\bmouse|\bmice\b|\brat\b|\brats\b|macaque|monkey|primate|zebrafish'),
 ('phantom/noise',r'phantom|empty[- ]room'),('naturalistic',r'movie|film|naturalistic|podcast|story')]
rows=[]
for r in S2:
    s1=S1.get(r['ds'],{}); d=s1.get('desc') or {}
    mods=[m for m in s1.get('mods',[]) if m in ('eeg','meg','ieeg')]
    other=[m for m in s1.get('mods',[]) if m in ('func','anat','nirs','motion','emg','beh','pet')]
    side={}
    try: side=json.loads(r.get('sidecar') or '{}')
    except Exception: pass
    cols,lab=events_info(r.get('events_head'))
    text=(d.get('Name','')+' '+(r.get('readme') or '')+' '+' '.join(r.get('tasks',[])))
    tags=[t for t,p in TAGS if re.search(p,text,re.I)]
    flags=[]
    if r.get('zero_byte_data'): flags.append(f"ZERO_BYTE:{len(r['zero_byte_data'])}")
    if r.get('tiny_data_files'): flags.append(f"TINY<5%median:{len(r['tiny_data_files'])}")
    if r.get('vhdr_missing_eeg'): flags.append(f"VHDR_NO_EEG:{len(r['vhdr_missing_eeg'])}")
    if r.get('n_events_files',0)==0: flags.append('NO_EVENTS_TSV')
    if not r.get('readme'): flags.append('NO_README')
    if not r.get('listing_complete',True): flags.append('LISTING_CAPPED')
    if 'error' in r: flags.append('SURVEY_ERROR')
    rows.append(dict(source='openneuro-s3',id=r['ds'],title=clean(d.get('Name'),150),modality='+'.join(mods),also=('+'.join(other)),
        tasks='|'.join(r.get('tasks',[])), readme_summary=readme_summary(r.get('readme')), topic_tags='|'.join(tags),
        label_location=('events.tsv ('+str(r.get('n_events_files',0))+' files)') if r.get('n_events_files') else 'none found',
        events_columns=cols, label_values=clean(lab,200), n_subjects=s1.get('n_sub'),
        sfreq=side.get('SamplingFrequency',''), n_channels=side.get('EEGChannelCount',side.get('MEGChannelCount',side.get('ECOGChannelCount',side.get('SEEGChannelCount','')))),
        powerline=side.get('PowerLineFrequency',''), data_formats='|'.join(r.get('data_exts',[])),
        n_data_files=r.get('n_data_files'), data_GB=round((r.get('data_bytes') or 0)/1e9,3), total_GB=round((r.get('total_bytes') or 0)/1e9,3),
        licence=clean(d.get('License'),60), flags='|'.join(flags),
        tiny_examples=';'.join(f"{k.split('/',1)[1]}={s}" for k,s in (r.get('tiny_data_files') or [])[:3]),
        url=f"https://s3.amazonaws.com/openneuro.org/{r['ds']}/"))
for h in json.load(open('results/hf_cards.json')):
    rows.append(dict(source='huggingface',id=h['id'],title='',modality='',licence=h.get('license') or 'none stated',
        n_data_files=h.get('n_files'),total_GB=round((h.get('total_bytes') or 0)/1e9,3),readme_summary=readme_summary(h.get('readme')),
        flags='GATED' if h.get('gated') else '', url=f"https://huggingface.co/datasets/{h['id']}"))
keys=list(rows[0].keys())+['good_for','spot_check','second_dataset_group']
with open('results/datasets_auto.csv','w',newline='') as f:
    w=csv.DictWriter(f,keys); w.writeheader(); [w.writerow(x) for x in rows]
print(len(rows))
c=collections.Counter(t for x in rows for t in (x.get('topic_tags') or '').split('|') if t); print(c)
