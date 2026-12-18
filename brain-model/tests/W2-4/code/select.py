"""Build the pre-registered DCLDE subsample and DORI segment table (label-only work)."""
import sys, json, numpy as np, pandas as pd
META = sys.argv[1]; OUT = sys.argv[2]
d = pd.concat([pd.read_csv(f'{META}/dclde_annotations.{s}.csv') for s in ['train', 'valid', 'test']], ignore_index=True)
d['prov'] = d.group.str.split('/').str[0]; s2 = d.group.str.split('/').str[1]
d['site'] = np.where(d.prov == 'UAF_NGOS', d.prov + '/' + s2.str.split('_').str[0], d.prov + '/' + s2)
d['eco'] = d.label.map({'SRKW': 'R', 'NRKW': 'R', 'SAR': 'R', 'TKW': 'T', 'OKW': 'O'})
d['dur'] = d.end - d.begin
parts = []
for (site, eco), g in d.groupby(['site', 'eco']):
    g = g.groupby('group', group_keys=False).apply(lambda x: x.sample(min(len(x), 60), random_state=1))
    parts.append(g.sample(min(len(g), 400), random_state=2))
s = pd.concat(parts).reset_index(drop=True)
s['repo_path'] = 'clips/' + s.path.str.split('/').str[-2] + '/' + s.path.str.split('/').str[-1]
s['uid'] = 'D' + s.index.astype(str).str.zfill(5)
s.to_csv(f'{OUT}/dclde_sample.csv', index=False)
pd.crosstab(s.site, s.eco).to_csv(f'{OUT}/sample_counts.csv')
# DORI
fs = json.load(open(f'{META}/dori_files.json')); names = {x['path'].split('/')[-1]: x['path'] for x in fs}
o = pd.read_csv(f'{META}/dori_DORI.csv'); o = o[o.filename.isin(names)].copy()
o['repo_path'] = o.filename.map(names)
hum = 'DORI (human-generated)'
eco, sp = o.ecotype_label_clean, o.species_label_clean
call = o.call_annotation_clean.fillna('')
o['cls'] = None
o.loc[(eco == 'srkw') & (o.ecotype_label_source == hum), 'cls'] = 'resident'
o.loc[(eco == 'transient') & (o.ecotype_label_source == hum), 'cls'] = 'transient'
o.loc[eco.isna() & sp.isna() & (o.species_label_source == hum) & ~call.str.contains('uncertain'), 'cls'] = 'background'
o.loc[eco.isna() & sp.isin(['humpback', 'gray', 'minke']), 'cls'] = 'other_species'
o = o[o.cls.notna() & o.segment_start.notna() & o.segment_end.notna()].reset_index(drop=True)
o['hp'] = o.filename.str.extract(r'^(rpi-[a-z-]+|OS)')[0]
o['day'] = o.filename.str.extract(r'(\d{4}_\d{2}_\d{2})')[0].fillna(o.filename.str.extract(r'OS_(\d+_\d+_\d+)')[0])
o['hpday'] = o.hp + '/' + o.day
o['uid'] = 'S' + o.index.astype(str).str.zfill(5)
o.to_csv(f'{OUT}/dori_segments.csv', index=False)
print(len(s), s.eco.value_counts().to_dict()); print(o.cls.value_counts().to_dict(), o.filename.nunique(), o.hpday.nunique())
print(o.groupby('cls').apply(lambda x: (x.segment_end - x.segment_start).describe()[['mean', 'min', 'max']]))
# fix (logged as D5): pandas 3 groupby.apply drops the grouping column; restore `group` from the annotations by path.
s['group'] = s.path.map(d.drop_duplicates('path').set_index('path').group)
s.to_csv(f'{OUT}/dclde_sample.csv', index=False)
