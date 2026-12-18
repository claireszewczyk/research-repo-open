"""Dedicated readers for the owner-approved HF mirrors (deviation 15/16). Usage: python mirrorcheck.py <hf id>
Same rules as spotcheck.py: size check vs HF listing, parse labels, UBM processor on >=40 s, within-file band-power label sanity.
"""
import sys, os, json, time, traceback, urllib.request, urllib.parse
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import spotcheck as S

BANDS = [(1, 4), (4, 8), (8, 13), (13, 30), (30, 45)]

def bp(a, sf):
    from scipy.signal import welch
    f, p = welch(a, sf, nperseg=int(min(sf * 2, a.shape[-1])))
    return np.concatenate([np.log(p[..., (f >= lo) & (f < min(hi, sf / 2))].mean(-1) + 1e-30) for lo, hi in BANDS], axis=-1)

def ubm(arr, sf, names=None, device='eeg'):
    import universal_brain as ub
    try:
        r = S.raw_from_array(arr[:8] * 1e-6, sf, names=names[:8] if names else None)
        x = ub.load_processor('small', device=device)(r, starts=[0.0], duration=8.0)['x']
        return dict(ok=bool(np.isfinite(x.numpy()).all()), x_shape=list(x.shape), seconds_given=round(arr.shape[1] / sf, 1))
    except Exception as e:
        return dict(ok=False, err=repr(e)[:300])

def fetch(key, files, rep):
    paths = []
    rep['size_checks'] = []
    for f in files:
        got = S.download(S.HF + key + '/resolve/main/' + f, f'{S.DATA}/hf/{key}/{f}')
        try:
            t = json.loads(urllib.request.urlopen(f'https://huggingface.co/api/datasets/{key}/paths-info/main',
                           data=urllib.parse.urlencode({'paths': f}).encode(), timeout=60).read())
            listed = t[0].get('size')
        except Exception:
            listed = None
        rep['size_checks'].append(dict(key=f, listing=listed, downloaded=got, match=(listed == got)))
        paths.append(f'{S.DATA}/hf/{key}/{f}')
    rep['size_ok'] = all(s['match'] for s in rep['size_checks'])
    return paths

def scaled(row):
    sig = np.array([np.asarray(s, float) for s in row['signal']])
    pmin, pmax = np.array(row['phys_min']), np.array(row['phys_max'])
    dmin, dmax = np.array(row['dig_min'], float), np.array(row['dig_max'], float)
    return (sig - dmin[:, None]) * ((pmax - pmin) / (dmax - dmin))[:, None] + pmin[:, None]   # in units (uV)

def epoch_table(tab, sf_of, label_col, rep, group_col):
    """rows are epochs; features from band power; contiguous folds in file order"""
    X, y = [], []
    for _, row in tab.iterrows():
        a = scaled(row) if 'phys_min' in row else np.array([np.asarray(s, float) for s in row['eeg']])
        X.append(bp(a[:16], sf_of(row)).ravel()); y.append(str(row[label_col]))
    lens = {len(x) for x in X}
    if len(lens) != 1: return None
    return np.array(X), np.array(y)

def run(key, rep):
    import pyarrow.parquet as pq, pandas as pd
    if key == 'dronefreak/HMC-Sleep-Staging':
        p = fetch(key, ['samples/train-00000-of-00001.parquet'], rep)[0]
        tab = pq.read_table(p).to_pandas()
        rep['n_rows'] = len(tab); rep['label_column'] = 'stage'; sf = tab['n_samples'].iloc[0] / 30.0; rep['sfreq'] = sf
        rep['channels'] = list(tab['channels'].iloc[0]); rep['recordings'] = int(tab['recording'].nunique())
        rep['labels'] = dict(value_counts={str(k): int(v) for k, v in tab['stage'].value_counts().items()})
        rec = tab[tab['recording'] == tab['recording'].iloc[0]].sort_values('onset_s')
        a = np.concatenate([scaled(r) for _, r in rec.head(3).iterrows()], axis=1)
        rep['ubm'] = ubm(a, sf, names=[c.replace('EEG ', '').split('-')[0] for c in rep['channels']])
        X, y = epoch_table(tab, lambda r: sf, 'stage', rep, 'recording')
        rep['sanity'] = S.label_sanity(X, y); rep['sanity']['note'] = 'sample epochs drawn across recordings (not within one file)'
    elif key == 'dronefreak/EEG-Motor-Movement-Imagery':
        p = fetch(key, ['data/train-00015-of-00016.parquet'], rep)[0]
        tab = pq.read_table(p).to_pandas()
        rep['n_rows'] = len(tab); rep['label_column'] = 'label'; rep['subjects'] = sorted(map(int, tab['subject'].unique()))[:20]
        rep['labels'] = dict(value_counts={str(k): int(v) for k, v in tab['label'].value_counts().items()})
        rep['run_types'] = {str(k): int(v) for k, v in tab['run_type'].value_counts().items()}
        sf = float(tab['sampling_rate'].iloc[0]); rep['sfreq'] = sf
        base = tab[tab['n_samples'] >= 40 * sf]
        rep['ubm'] = ubm(np.array([np.asarray(s, float) for s in base['eeg'].iloc[0]]), sf) if len(base) else dict(ok=False, err='no segment >= 40 s')
        # sanity within ONE subject's imagery runs: left vs right fist imagery
        sub = tab['subject'].iloc[0]
        rep['condition_values'] = {str(k): int(v) for k, v in tab['condition'].value_counts().items()}
        t = tab[(tab['subject'] == sub) & tab['label'].isin(['left_fist', 'right_fist'])].sort_values(['run', 'onset_s'])
        rep['sanity_subset'] = f'subject {sub}, left_fist vs right_fist segments (imagery and execution runs pooled; see condition_values)'
        if len(t) and t['label'].nunique() >= 2:
            X = np.array([bp(np.array([np.asarray(s, float) for s in r['eeg']])[:16, :int(4 * sf)], sf).ravel() for _, r in t.iterrows()])
            rep['sanity'] = S.label_sanity(X, t['label'].astype(str).values)
        else:
            rep['sanity'] = dict(eligible=False, reason=f'imagery labels in this shard/subject: {t["label"].unique().tolist() if len(t) else []}')
    elif key == 'dronefreak/Siena-Scalp-EEG':
        p = fetch(key, ['samples/train-00000-of-00001.parquet'], rep)[0]
        tab = pq.read_table(p).to_pandas().sort_values(['recording', 'start_s'])
        rep['n_rows'] = len(tab); rep['label_column'] = 'seizure'; sf = tab['n_samples'].iloc[0] / 10.0; rep['sfreq'] = sf
        rep['labels'] = dict(value_counts={str(k): int(v) for k, v in tab['seizure'].value_counts().items()}, kinds={str(k): int(v) for k, v in tab['kind'].value_counts().items()})
        rep['channels'] = list(tab['channels'].iloc[0]); rep['patients'] = int(tab['patient'].nunique())
        a = np.concatenate([scaled(r) for _, r in tab.head(5).iterrows()], axis=1)
        rep['ubm'] = ubm(a, sf, names=rep['channels']); rep['ubm']['note'] = '5 non-contiguous 10-s sample windows joined (format test only; full recordings are in data/PN*/ shards)'
        X, y = epoch_table(tab, lambda r: sf, 'seizure', rep, 'recording')
        rep['sanity'] = S.label_sanity(X, y); rep['sanity']['note'] = 'sample windows across patients; seizure windows were sampled by the uploader'
    elif key == 'dronefreak/BIDMC-PPG-Respiration':
        p = fetch(key, ['data/train-00000-of-00001.parquet'], rep)[0]
        tab = pq.read_table(p).to_pandas()
        rep['n_rows'] = len(tab); sf = float(tab['sampling_rate'].iloc[0]); rep['sfreq'] = sf
        rep['signal_names'] = list(tab['signal_names'].iloc[0]); rep['numerics_names'] = list(tab['numerics_names'].iloc[0])
        dur = tab['n_samples'] / sf
        br = tab['breaths_ann1'].map(len) / (dur / 60)
        rep['label_column'] = 'breaths_ann1 (breath annotations) -> breaths/min'
        rep['labels'] = dict(value_counts={'records': len(tab), 'breath_rate_min': round(br.min(), 1), 'breath_rate_median': round(br.median(), 1), 'breath_rate_max': round(br.max(), 1)},
                             note='continuous label (breathing rate), not classes')
        i = rep['signal_names'].index('PLETH')
        g, b0 = tab['adc_gain'].iloc[0][i], tab['adc_baseline'].iloc[0][i]
        ppg = (np.asarray(tab['signal'].iloc[0][i], float) - b0) / g
        rep['ubm'] = ubm(np.vstack([ppg, ppg])[:, :int(120 * sf)] * 1e3, sf)
        rep['sanity'] = dict(eligible=False, reason='continuous target; within-file class test not defined')
    elif key == 'dronefreak/Sleep-Accel':
        p = fetch(key, ['data/train-00000-of-00001.parquet'], rep)[0]
        pf = pq.ParquetFile(p)
        tab = pq.read_table(p, columns=['subject', 'epoch', 'in_psg', 'stage', 'stage_name', 'n_acc', 'n_hr']).to_pandas()
        rep['n_rows'] = len(tab); rep['subjects'] = int(tab['subject'].nunique()); rep['label_column'] = 'stage_name'
        rep['labels'] = dict(value_counts={str(k): int(v) for k, v in tab['stage_name'].value_counts(dropna=False).items()},
                             rows_outside_psg=int((~tab['in_psg']).sum()))
        rep['ubm'] = dict(ok=None, note='not run: irregularly sampled wrist accelerometer (~50 Hz, timestamps per sample); must be resampled first')
        rep['sanity'] = dict(eligible=False, reason='irregular sampling; band-power rule not applicable without resampling')
    elif key == 'braindecode/arithmetic_zyma2019':
        import zarr
        recs = []
        for k in range(4):
            files = [f'sourcedata/braindecode/dataset.zarr/recording_{k}/{q}' for q in ('data/c/0/0/0', 'data/zarr.json', 'metadata.tsv', 'zarr.json')]
            ps = fetch(key, files, rep if k == 0 else {})
            if k: rep['size_checks'] += []
            meta = pd.read_csv(ps[2], sep='\t'); X = np.asarray(zarr.open_array(os.path.dirname(ps[1]), mode='r')[:])
            recs.append((k, X, meta['target'].astype(str).values))
        rep['per_recording_labels'] = {f'recording_{k}': sorted(set(y)) for k, _, y in recs}
        rep['labels'] = dict(value_counts={c: int(sum((y == c).sum() for _, _, y in recs)) for c in sorted(set(np.concatenate([y for _, _, y in recs])))},
                             note='each recording holds ONE condition: the label is a file label')
        rep['label_column'] = 'target'; sf = 200.0; rep['sfreq'] = sf
        X0 = recs[0][1]
        rep['ubm'] = ubm(np.concatenate(list(X0[:max(1, int(np.ceil(40 * sf / X0.shape[-1])))]), axis=-1), sf)
        F = np.concatenate([bp(X[:, :16], sf).reshape(len(X), -1) for _, X, _ in recs]); Y = np.concatenate([y for _, _, y in recs])
        order = np.argsort(np.concatenate([np.arange(len(y)) for _, _, y in recs]), kind='stable')
        rep['sanity'] = S.label_sanity(F[order], Y[order]); rep['sanity']['note'] = 'across 4 recordings; file-level label (recording identity confound)'
    nlab = len((rep.get('labels') or {}).get('value_counts', {}))
    u = (rep.get('ubm') or {}).get('ok')
    rep['status'] = 'FULL PASS' if (rep['size_ok'] and nlab >= 2 and u is not False) else 'PARTIAL'

if __name__ == '__main__':
    key = sys.argv[1]
    rep = dict(id=key, source='huggingface-mirror (owner approved)', reader='mirrorcheck.py', started=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()))
    t0 = time.time()
    try:
        run(key, rep)
    except Exception as e:
        rep['status'] = 'FAIL'; rep['exception'] = repr(e)[:600]; rep['traceback'] = traceback.format_exc()[-1500:]
    rep['seconds'] = round(time.time() - t0, 1)
    fn = f'{S.OUT}/{key.replace("/", "__")}.json'
    json.dump(rep, open(fn + '.tmp', 'w'), indent=1, default=str); os.replace(fn + '.tmp', fn)
    print(key, rep.get('status'), rep.get('exception', '')[:200], (rep.get('sanity') or {}).get('bal_acc'), rep['seconds'], 's')
