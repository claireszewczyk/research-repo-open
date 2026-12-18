"""Spot-check one dataset: download one file, size-check, open, parse labels, UBM processor, label sanity.
Usage: python spotcheck.py <dataset_key>   (runs in its own process; writes results/spot/<key>.json atomically)
"""
import sys, os, json, re, time, traceback, urllib.request, urllib.parse
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from s3list import ls

ROOT = 'DATA_DIR/check'
DATA = 'DATA_DIR/check/data'
OUT = f'{ROOT}/results/spot'
S3 = 'https://s3.amazonaws.com/openneuro.org/'
HF = 'https://huggingface.co/datasets/'
CAP = 800e6
os.makedirs(OUT, exist_ok=True)

def head_len(url):
    req = urllib.request.Request(url, method='HEAD')
    with urllib.request.urlopen(req, timeout=60) as r:
        return int(r.headers.get('Content-Length', -1))

def download(url, dest):
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    if os.path.exists(dest):
        return os.path.getsize(dest)
    tmp = dest + '.part'
    with urllib.request.urlopen(url, timeout=120) as r, open(tmp, 'wb') as f:
        while True:
            b = r.read(1 << 22)
            if not b: break
            f.write(b)
    os.replace(tmp, dest)
    return os.path.getsize(dest)

# ---------- configs ----------
# OpenNeuro: task regex, label column, class rule, epoching mode
ON = {
 'ds005555': dict(task=r'acq-psg', col=['stage_hum', 'stage_ai'], mode='dur', classes=None),
 'ds006366': dict(task=r'', col='stage', mode='dur', classes=None),
 'ds007181': dict(task=r'', col='stage', mode='dur', classes=None),
 'ds007221': dict(task=r'task-graz', col='trial_type', mode='point', tmin=0.5, tmax=3.5, classes=['left_hand', 'right_hand']),
 'ds008446': dict(task=r'task-random', col='trial_type', mode='point', tmin=0.5, tmax=3.0, classes=None, collapse_runs=True),
 'ds007056': dict(task=r'', col='value', mode='point', tmin=0.0, tmax=0.8, classes=None, codes=True),
 'ds007069': dict(task=r'', col='value', mode='point', tmin=0.0, tmax=0.5, classes=None, codes=True),
 'ds003061': dict(task=r'', col='value', mode='point', tmin=0.0, tmax=0.8, classes=None),
 'ds004148': dict(task=r'task-(eyesclosed|eyesopen)', mode='files', files=['task-eyesclosed', 'task-eyesopen']),
 'ds005305': dict(task=r'', col='value', mode='block', classes=['RS_EC', 'RS_EO']),
 'ds003478': dict(task=r'', col='trial_type', mode='block', classes=None, rx={'EO': r'Eyes Open', 'EC': r'Eyes Closed'}),
 'ds007823': dict(task=r'', col='trial_type', mode='block', classes=['eyes_closed', 'eyes_open']),
 'ds008081': dict(task=r'^(?!.*derivatives)', col='frequency', mode='dur', classes=None),
 'ds004745': dict(task=r'', col='value', mode='point', tmin=0.5, tmax=4.5, classes=None),
 'ds004100': dict(task=r'task-ictal', col='trial_type', mode='sz', classes=['sz onset', 'sz offset']),
 'ds003876': dict(task=r'task-interictal(asleep|awake)', mode='files', files=['task-interictalasleep', 'task-interictalawake']),
 'ds005873': dict(task=r'', col='eventType', mode='dur', classes=None),
 'ds000117': dict(task=r'task-facerecognition', col='trial_type', mode='point', tmin=0.0, tmax=0.8, classes=None,
                  rx={'face': r'^(Ini|Imm|Del)(F|U)F$', 'scrambled': r'^(Ini|Imm|Del)SF$'}),
 'ds003392': dict(task=r'task-localizer', col='trial_type', mode='point', tmin=0.0, tmax=1.5, classes=None,
                  rx={'coherent': r'^coherent', 'incoherent': r'^incoherent'}),
 'ds007870': dict(task=r'task-Tone', col='trial_type', mode='point', tmin=0.0, tmax=0.5, classes=None),
 'ds001787': dict(task=r'', col='trial_type', mode='point', tmin=-2.0, tmax=0.0, classes=None),
 'ds003029': dict(task=r'sub-umf002.*task-ictal', col='trial_type', mode='point', tmin=0.0, tmax=2.0, classes=None, note='positive control: known truncated on S3'),
 'ds005207': dict(task=r'acq-PSG_', events_from='acq-PSGScoring', col=['staging', 'stage_hum'], epoch_len=30.0, mode='dur', classes=None),
 'ds005342': dict(task=r'', col='value', mode='point', tmin=0.5, tmax=3.5, classes=None),
 'ds007558': dict(task=r'', col='trial_type', mode='block', classes=['Ojos cerrados', 'Ojos abiertos']),
 'ds006036': dict(task=r'', col='trial_type', mode='block', classes=None, rx={'EO': r'^open eyes', 'EC': r'^closed eyes'}),
 'ds004784': dict(task=r'task-(Brain|Eyes)_', mode='files', files=['task-Brain', 'task-Eyes']),
}
DATARX = re.compile(r'_(eeg|meg|ieeg)\.(edf|bdf|vhdr|set|fif)$')

def pick_files(ds, cfg):
    _, keys = ls(ds + '/', delim=None, maxpages=40)
    size = dict(keys)
    data = [(k, s) for k, s in keys if DATARX.search(k) and '/sub-' in k and 'emptyroom' not in k
            and 'crosstalk' not in k and 'calibration' not in k and re.search(cfg.get('task', ''), k)]
    if cfg.get('task', '') .startswith('^(?!'):
        data = [(k, s) for k, s in data if 'derivatives' not in k]
    # payload size: for vhdr/set use the binary
    def payload(k):
        if k.endswith('.vhdr'): return size.get(k[:-5] + '.eeg', 0)
        if k.endswith('.set'): return size.get(k[:-4] + '.fdt', 0) + size[k]
        return size[k]
    data = [(k, payload(k)) for k, _ in data]
    if cfg['mode'] == 'files':
        # same subject, both conditions
        subs = {}
        for k, s in data:
            sub = re.search(r'(sub-[^/_]+)', k).group(1)
            for i, f in enumerate(cfg['files']):
                if f in k: subs.setdefault(sub, {}).setdefault(i, (k, s))
        for sub, d in sorted(subs.items()):
            if len(d) == len(cfg['files']) and sum(s for _, s in d.values()) < CAP:
                return [d[i] for i in range(len(cfg['files']))], size, len(data)
        return [], size, len(data)
    ok = [x for x in data if 0 < x[1] <= CAP]
    if not ok: return [], size, len(data)
    med = np.median([s for _, s in data])
    ok.sort(key=lambda x: abs(x[1] - med))
    return [ok[0]], size, len(data)

def companions(k, size):
    out = [k]
    if k.endswith('.vhdr'): out += [k[:-5] + '.vmrk', k[:-5] + '.eeg']
    if k.endswith('.set') and k[:-4] + '.fdt' in size: out.append(k[:-4] + '.fdt')
    base = re.sub(r'_(eeg|meg|ieeg)\.[a-z]+$', '', k)
    for suf in ('_events.tsv', '_channels.tsv'):
        if base + suf in size: out.append(base + suf)
    if k.endswith('.fif'):
        # split files
        stem = k[:-8]
        out += [x for x in size if x.startswith(stem.replace('_meg', '')) and x.endswith('.fif') and x != k and 'split' in x]
    return out

def fetch_on(ds, k, size, rep):
    files = companions(k, size)
    sizes = []
    for f in files:
        dest = f'{DATA}/{f}'
        got = download(S3 + urllib.parse.quote(f), dest)
        hl = head_len(S3 + urllib.parse.quote(f))
        sizes.append(dict(key=f, listing=size.get(f), head=hl, downloaded=got, match=(got == size.get(f) == hl)))
    # vhdr: check DataFile inside header
    if k.endswith('.vhdr'):
        txt = open(f'{DATA}/{k}', errors='replace').read()
        m = re.search(r'DataFile=(.*)', txt); mm = re.search(r'MarkerFile=(.*)', txt)
        rep['vhdr_datafile'] = m.group(1).strip() if m else None
        d = os.path.dirname(k)
        for name in [x for x in (rep['vhdr_datafile'], mm.group(1).strip() if mm else None) if x]:
            kk = f'{d}/{name}'
            if not os.path.exists(f'{DATA}/{kk}'):
                if kk in size:
                    got = download(S3 + urllib.parse.quote(kk), f'{DATA}/{kk}')
                    sizes.append(dict(key=kk, listing=size[kk], downloaded=got, match=got == size[kk], note='named in vhdr header'))
                else:
                    rep.setdefault('problems', []).append(f'vhdr names {name} which is not on S3')
    return sizes

def header_check(path, raw):
    """compare what the header promises with what the payload holds"""
    out = {}
    try:
        if path.endswith(('.edf', '.bdf')):
            h = open(path, 'rb').read(256)
            nrec = int(h[236:244]); hb = int(h[184:192]); ns = int(h[252:256])
            hdr = open(path, 'rb').read(hb)
            spr = [int(hdr[256 + ns * 216 + i * 8: 256 + ns * 216 + i * 8 + 8]) for i in range(ns)]
            bps = 3 if path.endswith('.bdf') else 2
            expect = hb + nrec * sum(spr) * bps
            out = dict(kind='edf', header_records=nrec, expected_bytes=expect, actual_bytes=os.path.getsize(path), ok=os.path.getsize(path) >= expect)
        elif path.endswith('.set'):
            from scipy.io import loadmat
            try:
                m = loadmat(path, squeeze_me=True, struct_as_record=False, variable_names=['EEG', 'pnts', 'nbchan', 'trials', 'data'])
                E = m.get('EEG', None)
                pnts = int(getattr(E, 'pnts', m.get('pnts', 0))); nb = int(getattr(E, 'nbchan', m.get('nbchan', 0))); tr = int(getattr(E, 'trials', m.get('trials', 1)) or 1)
                fdt = path[:-4] + '.fdt'
                if os.path.exists(fdt):
                    out = dict(kind='set+fdt', expected_bytes=pnts * nb * tr * 4, actual_bytes=os.path.getsize(fdt), ok=os.path.getsize(fdt) >= pnts * nb * tr * 4)
                else:
                    out = dict(kind='set (data inside)', ok=True)
            except NotImplementedError:
                out = dict(kind='set v7.3 (hdf5)', ok=None)
        elif path.endswith('.vhdr'):
            out = dict(kind='vhdr', note='no sample count in header; truncation shows up as events beyond the end', ok=None)
        else:
            out = dict(kind=os.path.splitext(path)[1], ok=None)
    except Exception as e:
        out = dict(ok=None, err=repr(e)[:200])
    return out

def open_raw(path):
    import mne
    try:
        raw = mne.io.read_raw(path, preload=False, verbose='ERROR')
    except ValueError as e:
        if 'MaxShield' in str(e) or 'Internal Active Shielding' in str(e):
            raw = mne.io.read_raw_fif(path, preload=False, verbose='ERROR', allow_maxshield=True)
            raw.info['description'] = 'NOTE: raw IAS/MaxShield data, opened with allow_maxshield=True (needs MaxFilter for clean use)'
        else:
            raise
    # apply BIDS channels.tsv types when present (iEEG EDFs otherwise read as 'eeg')
    ct = re.sub(r'_(eeg|meg|ieeg)\.[a-z]+$', '_channels.tsv', path)
    if os.path.exists(ct) and path.endswith(('.edf', '.vhdr', '.bdf', '.set')):
        import pandas as pd
        t = pd.read_csv(ct, sep='\t', dtype=str, keep_default_na=False, encoding='utf-8-sig')
        mp = {'SEEG': 'seeg', 'ECOG': 'ecog', 'EEG': 'eeg', 'EOG': 'eog', 'ECG': 'ecg', 'EKG': 'ecg', 'EMG': 'emg', 'MISC': 'misc', 'TRIG': 'stim', 'DBS': 'dbs', 'RESP': 'resp'}
        if 'type' in t.columns and 'name' in t.columns:
            def norm(x): return re.sub(r'^(POL|EEG|SEEG|ECOG)\s+', '', x.strip(), flags=re.I).replace(' ', '').upper()
            bynorm = {norm(c): c for c in raw.ch_names}
            ty = {}
            for n, v in zip(t['name'], t['type']):
                if v.upper() not in mp: continue
                if n in raw.ch_names: ty[n] = mp[v.upper()]
                elif norm(n) in bynorm: ty[bynorm[norm(n)]] = mp[v.upper()]
            raw.info['description'] = (raw.info['description'] or '') + f' channels.tsv types applied to {len(ty)}/{len(raw.ch_names)} (exact name match: {sum(n in raw.ch_names for n in t["name"])})'
            if ty:
                try: raw.set_channel_types(ty, on_unit_change='ignore', verbose='ERROR')
                except Exception: pass
    return raw

def raw_summary(raw):
    import mne
    picks = mne.pick_types(raw.info, eeg=True, meg=True, seeg=True, ecog=True, dbs=True, misc=False, exclude=[])
    if len(picks) == 0: picks = np.arange(len(raw.ch_names))
    sf = raw.info['sfreq']
    n = int(min(raw.n_times, 60 * sf))
    st = int(max(0, raw.n_times // 2 - n // 2))
    seg = raw.get_data(picks=picks[:256], start=st, stop=st + n)
    sd = seg.std(axis=1)
    med = np.median(sd[sd > 0]) if np.any(sd > 0) else 0
    sd = np.where(sd < 1e-6 * med, 0, sd)   # relative threshold (works for MEG tesla units)
    return dict(description=raw.info.get('description'), n_channels=len(raw.ch_names), n_data_channels=int(len(picks)), sfreq=sf,
                duration_s=round(raw.n_times / sf, 1), ch_types=sorted(set(raw.get_channel_types())),
                flat_fraction_mid60s=float(np.mean(sd == 0)), first_channels=raw.ch_names[:8],
                nan_in_mid60s=bool(np.isnan(seg).any()))

def ubm_ready(raw, modality):
    import mne, universal_brain as ub
    dev = {'meg': 'meg', 'ieeg': 'ieeg'}.get(modality, 'eeg')
    try:
        r = raw.copy()
        sf = r.info['sfreq']
        t0 = max(0, min(r.times[-1] / 2, r.times[-1] - 62))
        r.crop(t0, min(r.times[-1], t0 + 60))
        types = {'eeg': dict(eeg=True), 'meg': dict(meg=True), 'ieeg': dict(seeg=True, ecog=True, dbs=True)}[dev]
        p = mne.pick_types(r.info, **types, exclude='bads')
        if len(p) == 0:
            return dict(ok=False, device=dev, err='no channels of the device type (types: %s)' % sorted(set(r.get_channel_types())))
        r.pick(p[:8] if dev != 'meg' else p).load_data()
        if dev == 'eeg' and r.get_montage() is None:
            try: r.set_montage('standard_1005', on_missing='ignore', match_case=False)
            except Exception: pass
        names = r.ch_names
        std = set(n.lower() for n in mne.channels.make_standard_montage('standard_1005').ch_names)
        biosemi_like = sum(bool(re.fullmatch(r'[A-H]\d{1,2}', n)) for n in raw.ch_names) > 0.5 * len(raw.ch_names)
        montage_note = dict(n_picked=len(names), names_in_standard_1005=int(sum(n.lower() in std for n in names)),
                            biosemi_ABCD_names=bool(biosemi_like), numeric_names=bool(all(n.strip().isdigit() for n in names)))
        proc = ub.load_processor('small', device=dev)
        x = proc(r, starts=[0.0], duration=8.0)
        X = x['x']
        return dict(ok=bool(np.isfinite(X.numpy()).all()), device=dev, x_shape=list(X.shape),
                    has_positions='channel_positions' in x, montage=montage_note)
    except Exception as e:
        return dict(ok=False, device=dev, err=repr(e)[:400])

# ---------- labels -> epochs ----------
def tsv(path):
    import pandas as pd
    return pd.read_csv(path, sep='\t', dtype=str, keep_default_na=False, encoding='utf-8-sig')

def label_epochs(ev, cfg, dur_total):
    """return list of (start_s, length_s, label) and a parse report"""
    import pandas as pd
    rep = dict(columns=list(ev.columns), n_rows=len(ev))
    col = cfg['col']
    if isinstance(col, list):
        rep['label_columns_present'] = [c for c in col if c in ev.columns]
        col = next((c for c in col if c in ev.columns), col[0])
    rep['label_column'] = col
    if col not in ev.columns:
        rep['error'] = f'label column {col} missing'; return [], rep
    on = pd.to_numeric(ev['onset'], errors='coerce')
    du = pd.to_numeric(ev['duration'], errors='coerce') if 'duration' in ev.columns else pd.Series(np.nan, index=ev.index)
    lab = ev[col].astype(str).str.strip()
    if cfg.get('rx'):
        def m(v):
            for k, p in cfg['rx'].items():
                if re.search(p, v): return k
            return None
        lab = lab.map(m)
    if cfg.get('collapse_runs'):
        # sample-level trigger dumps: keep only the first row of each run of identical values
        rep['rows_before_collapse'] = len(ev)
        gap = on.diff().fillna(1e9)
        first = (lab != lab.shift()) | (gap > 0.1)
        ev, on, du, lab = ev[first], on[first], du[first], lab[first]
        rep['rows_after_collapse'] = int(first.sum())
    rep['value_counts'] = {str(k): int(v) for k, v in lab.value_counts(dropna=True).head(15).items()}
    rep['other_markers'] = {str(k): int(v) for k, v in ev[col].astype(str).value_counts().items() if str(k).lower() in ('boundary', 'discontinuity', 'n/a', '')}
    out = []
    mode = cfg['mode']
    valid = lab.notna() & on.notna() & ~lab.isin(['n/a', 'boundary', '', 'None'])
    rep['onset_outside_recording'] = int(((on[valid] < -0.01) | (on[valid] > dur_total + 0.01)).sum())
    if cfg.get('classes'):
        keep = lab.isin(cfg['classes'])
        if mode == 'block':
            # non-class markers still end a block, but never become a class
            lab = lab.where(keep, '__end__')
        else:
            valid = valid & keep
    if mode == 'point':
        for o, l in zip(on[valid], lab[valid]):
            out.append((o + cfg['tmin'], cfg['tmax'] - cfg['tmin'], l))
    elif mode == 'dur':
        for o, d, l in zip(on[valid], du[valid], lab[valid]):
            if (not np.isfinite(d) or d <= 0) and cfg.get('epoch_len'): d = cfg['epoch_len']
            if not np.isfinite(d) or d <= 0: continue
            w = min(d, 30.0)
            k = 0
            while (k + 1) * w <= d + 1e-6 and k < 200:
                out.append((o + k * w, w, l)); k += 1
    elif mode == 'block':
        oo = on[valid].values; ll = lab[valid].values
        for i in range(len(oo)):
            if ll[i] == '__end__': continue
            end = oo[i + 1] if i + 1 < len(oo) else min(dur_total, oo[i] + 60)
            t = oo[i] + 1.0
            while t + 2 <= end:
                out.append((t, 2.0, ll[i])); t += 2.0
    elif mode == 'sz':
        o_on = on[lab == 'sz onset'].values; o_off = on[lab == 'sz offset'].values
        if len(o_on) and len(o_off):
            a, b = o_on[0], o_off[0]
            t = a
            while t + 4 <= b: out.append((t, 4.0, 'seizure')); t += 4
            t = max(0, a - (b - a) - 10)
            while t + 4 <= a - 5: out.append((t, 4.0, 'pre')); t += 4
    rep['n_epochs'] = len(out)
    return out, rep

def bandpower_features(raw, epochs, maxch=16):
    from scipy.signal import welch
    sf = raw.info['sfreq']
    import mne
    picks = mne.pick_types(raw.info, eeg=True, meg='grad', seeg=True, ecog=True, exclude='bads')
    if len(picks) == 0: picks = np.arange(min(len(raw.ch_names), maxch))
    picks = picks[:maxch]
    bands = [(1, 4), (4, 8), (8, 13), (13, 30), (30, 45)]
    X, y, t = [], [], []
    for (s, L, l) in epochs:
        a = int(s * sf); b = a + int(L * sf)
        if a < 0 or b > raw.n_times or b - a < sf * 0.4: continue
        seg = raw.get_data(picks=picks, start=a, stop=b)
        f, p = welch(seg, sf, nperseg=min(seg.shape[1], int(sf)))
        feats = [np.log(p[:, (f >= lo) & (f < hi)].mean(1) + 1e-30) for lo, hi in bands]
        X.append(np.concatenate(feats)); y.append(l); t.append(s)
    return np.array(X), np.array(y), np.array(t)

def label_sanity(X, y, nperm=200, seed=0):
    from sklearn.linear_model import LogisticRegression
    from sklearn.preprocessing import StandardScaler
    from sklearn.pipeline import make_pipeline
    from sklearn.metrics import balanced_accuracy_score
    rng = np.random.default_rng(seed)
    classes, counts = np.unique(y, return_counts=True)
    top = classes[np.argsort(-counts)][:2]
    m = np.isin(y, top); X, y = X[m], y[m]
    if min(np.sum(y == top[0]), np.sum(y == top[1])) < 15:
        return dict(eligible=False, reason='fewer than 15 epochs in a class', classes=[str(c) for c in top])
    yb = (y == top[1]).astype(int)
    n = len(yb); folds = np.array_split(np.arange(n), 5)   # contiguous blocks in time order
    def cvpred(yy):
        pred = np.zeros(n, int)
        for te in folds:
            tr = np.setdiff1d(np.arange(n), te)
            if len(np.unique(yy[tr])) < 2: pred[te] = yy[tr][0]; continue
            clf = make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000, C=0.1))
            clf.fit(X[tr], yy[tr]); pred[te] = clf.predict(X[te])
        return pred
    pred = cvpred(yb)
    ba = balanced_accuracy_score(yb, pred)
    boots = []
    for _ in range(1000):
        i = rng.integers(0, n, n)
        if len(np.unique(yb[i])) < 2: continue
        boots.append(balanced_accuracy_score(yb[i], pred[i]))
    null = []
    for _ in range(nperm):
        yp = rng.permutation(yb)
        null.append(balanced_accuracy_score(yp, cvpred(yp)))
    null = np.array(null)
    p = (1 + np.sum(null >= ba)) / (1 + nperm)
    return dict(eligible=True, classes=[str(c) for c in top], n=[int(np.sum(yb == 0)), int(np.sum(yb == 1))],
                bal_acc=round(float(ba), 3), ci95=[round(float(np.percentile(boots, 2.5)), 3), round(float(np.percentile(boots, 97.5)), 3)],
                null_mean=round(float(null.mean()), 3), null_95=round(float(np.percentile(null, 95)), 3), p_perm=round(float(p), 4))

def run_openneuro(ds, rep):
    cfg = ON[ds]
    files, size, ndata = pick_files(ds, cfg)
    rep['n_candidate_data_files'] = ndata
    if not files:
        rep['status'] = 'FAIL'; rep['problems'] = rep.get('problems', []) + ['no data file under cap / matching config']; return
    rep['picked'] = [dict(key=k, payload_bytes=int(s)) for k, s in files]
    rep['size_checks'] = []
    raws, all_epochs = [], []
    modality = re.search(r'_(eeg|meg|ieeg)\.', files[0][0]).group(1)
    rep['modality'] = modality
    for i, (k, _) in enumerate(files):
        rep['size_checks'] += fetch_on(ds, k, size, rep)
        try:
            raw = open_raw(f'{DATA}/{k}')
        except Exception as e:
            rep.setdefault('header', []).append(header_check(f'{DATA}/{k}', None))
            raise
        raws.append(raw)
        rep.setdefault('header', []).append(header_check(f'{DATA}/{k}', raw))
        rep.setdefault('raw', []).append(raw_summary(raw))
        if cfg['mode'] == 'files':
            dur = raw.n_times / raw.info['sfreq']
            lab = cfg['files'][i]
            all_epochs.append([(t, 2.0, lab) for t in np.arange(5, min(dur - 5, 300), 2.0)])
    rep['size_ok'] = all(s['match'] for s in rep['size_checks'])
    rep['header_ok'] = all(h.get('ok') is not False for h in rep.get('header', []))
    raw = raws[0]
    dur = raw.n_times / raw.info['sfreq']
    if cfg['mode'] != 'files':
        evk = re.sub(r'_(eeg|meg|ieeg)\.[a-z]+$', '_events.tsv', files[0][0])
        if cfg.get('events_from'):
            evk = re.sub(r'acq-[A-Za-z0-9]+', cfg['events_from'], evk)
            if evk in size and not os.path.exists(f'{DATA}/{evk}'):
                download(S3 + urllib.parse.quote(evk), f'{DATA}/{evk}')
            rep['events_file'] = evk
        if not os.path.exists(f'{DATA}/{evk}'):
            rep['labels'] = dict(error='no events.tsv next to file'); ep = []
        else:
            ev = tsv(f'{DATA}/{evk}')
            if cfg.get('codes') and 'value' in ev.columns:
                # ERP CORE style codes: target if stimulus code's tens digit == units digit (P3) / MMN deviant=70 std=80
                v = ev['value'].astype(str)
                if ds == 'ds007056':
                    def m(x):
                        if not x.isdigit() or len(x) != 2 or int(x) < 11 or int(x) > 55: return None
                        return 'target' if x[0] == x[1] else 'standard'
                    ev['value'] = v.map(m).fillna('n/a')
                if ds == 'ds007069':
                    ev['value'] = v.map(lambda x: {'70': 'deviant', '80': 'standard'}.get(x.strip(), 'n/a'))
            ep, lr = label_epochs(ev, cfg, dur)
            rep['labels'] = lr
    else:
        ep = [e for L in all_epochs for e in L]
        rep['labels'] = dict(source='file-level condition', value_counts={c: sum(1 for e in ep if e[2] == c) for c in cfg['files']})
    rep['ubm'] = ubm_ready(raw, modality)
    # label sanity
    if ep:
        if cfg['mode'] == 'files':
            Xs, ys = [], []
            for r_, L in zip(raws, all_epochs):
                X, y, _ = bandpower_features(r_, L); Xs.append(X); ys.append(y)
            # interleave by time so contiguous folds hold both classes
            X = np.concatenate(Xs); y = np.concatenate(ys)
            order = np.argsort(np.concatenate([np.arange(len(a)) for a in ys]), kind='stable')
            X, y = X[order], y[order]
        else:
            X, y, t = bandpower_features(raw, ep)
            o = np.argsort(t, kind='stable'); X, y = X[o], y[o]
        rep['sanity'] = label_sanity(X, y) if len(X) and len(np.unique(y)) >= 2 else dict(eligible=False, reason='fewer than 2 classes in usable epochs')
    nlab = len((rep.get('labels') or {}).get('value_counts', {}))
    outside = (rep.get('labels') or {}).get('onset_outside_recording', 0)
    rep['events_beyond_end'] = outside
    full = rep['size_ok'] and rep['header_ok'] and not outside and nlab >= 2 and rep['ubm'].get('ok')
    rep['status'] = 'FULL PASS' if full else ('PARTIAL' if raws else 'FAIL')

# ---------------- Hugging Face ----------------
def run_hf(key, rep):
    import pyarrow.parquet as pq
    spec = HFSPEC[key]
    rep['source'] = 'huggingface'
    rep['size_checks'] = []
    paths = []
    for f in spec['files']:
        url = HF + key + '/resolve/main/' + f
        dest = f'{DATA}/hf/{key}/{f}'
        got = download(url, dest)
        try:
            t = json.loads(urllib.request.urlopen(f'https://huggingface.co/api/datasets/{key}/paths-info/main', data=urllib.parse.urlencode({'paths': f}).encode(), timeout=60).read())
            listed = t[0].get('size')
        except Exception:
            listed = None
        rep['size_checks'].append(dict(key=f, listing=listed, downloaded=got, match=(listed is None or listed == got)))
        paths.append(dest)
    rep['size_ok'] = all(s['match'] for s in rep['size_checks'])
    spec['reader'](paths, rep)
    nlab = len((rep.get('labels') or {}).get('value_counts', {}))
    rep['status'] = 'FULL PASS' if (rep['size_ok'] and nlab >= 2 and (rep.get('ubm') or {}).get('ok', spec.get('no_ubm', False))) else 'PARTIAL'

def raw_from_array(x, sf, names=None, kind='eeg'):
    import mne
    x = np.asarray(x, float)
    names = names or [f'ch{i}' for i in range(x.shape[0])]
    info = mne.create_info(list(names), sf, kind)
    r = mne.io.RawArray(x, info, verbose='ERROR')
    if kind == 'eeg':
        try: r.set_montage('standard_1005', on_missing='ignore', match_case=False)
        except Exception: pass
    return r

def parquet_reader(label_hint, sig_hint=None):
    def f(paths, rep):
        import pyarrow.parquet as pq
        pf = pq.ParquetFile(paths[0])
        rep['schema'] = [f'{fld.name}:{fld.type}' for fld in pf.schema_arrow][:40]
        rep['n_rows'] = pf.metadata.num_rows
        tab = pf.read_row_groups(list(range(min(pf.num_row_groups, 3)))).to_pandas()
        lab = [c for c in tab.columns if re.search(label_hint, c, re.I)]
        rep['label_column'] = lab[0] if lab else None
        if lab:
            rep['labels'] = dict(value_counts={str(k): int(v) for k, v in tab[lab[0]].astype(str).value_counts().head(15).items()})
        sigcols = [c for c in tab.columns if isinstance(tab[c].iloc[0], (np.ndarray, list))]
        rep['signal_columns'] = sigcols[:20]
        sf = None
        for c in tab.columns:
            if re.search(r'sfreq|sampling|fs$|sample_rate|freq', c, re.I) and np.issubdtype(tab[c].dtype, np.number):
                sf = float(tab[c].iloc[0]); break
        rep['sfreq'] = sf
        if sigcols:
            first = tab[sigcols[0]].iloc[0]
            arr = np.stack([np.asarray(v, float) for v in first]) if (len(first) and isinstance(first[0], (np.ndarray, list))) else np.asarray(first, float)[None]
            rep['first_row_signal_shape'] = list(arr.shape)
            if len(sigcols) > 1 and arr.shape[0] == 1:
                arr = np.stack([np.asarray(tab[c].iloc[0], float) for c in sigcols if np.asarray(tab[c].iloc[0]).ndim == 1 and len(tab[c].iloc[0]) == arr.shape[1]])
            if sf and not rep.get('no_ubm'):
                try:
                    import universal_brain as ub
                    if arr.shape[1] < 40 * sf:
                        rows = []
                        for v in tab[sigcols[0]].iloc[:200]:
                            rows.append(np.stack([np.asarray(q, float) for q in v]) if (len(v) and isinstance(v[0], (np.ndarray, list))) else np.asarray(v, float)[None])
                            if sum(x.shape[1] for x in rows) >= 40 * sf: break
                        if len({x.shape[0] for x in rows}) == 1: arr = np.concatenate(rows, axis=1)
                        rep['ubm_note'] = 'rows concatenated to reach >=33 s'
                    r = raw_from_array(arr[:8] * (1e-6 if np.nanstd(arr) > 1e-3 else 1), sf)
                    d = min(8.0, r.times[-1] - 0.01)
                    x = ub.load_processor('small', device='eeg')(r, starts=[0.0], duration=d)['x']
                    rep['ubm'] = dict(ok=bool(np.isfinite(x.numpy()).all()), x_shape=list(x.shape))
                except Exception as e:
                    rep['ubm'] = dict(ok=False, err=repr(e)[:300])
            # label sanity on rows: band power of each row
            if lab and sf:
                from scipy.signal import welch
                X, y = [], []
                for _, row in tab.iterrows():
                    v = row[sigcols[0]]
                    a = np.stack([np.asarray(q, float) for q in v]) if (len(v) and isinstance(v[0], (np.ndarray, list))) else np.asarray(v, float)[None]
                    a = a[:16]
                    if a.shape[1] < sf: continue
                    fq, p = welch(a, sf, nperseg=int(sf))
                    X.append(np.concatenate([np.log(p[:, (fq >= lo) & (fq < hi)].mean(1) + 1e-30) for lo, hi in [(1, 4), (4, 8), (8, 13), (13, 30), (30, 45)]]))
                    y.append(str(row[lab[0]]))
                    if len(X) >= 3000: break
                if len(set(y)) >= 2 and len({len(x) for x in X}) == 1:
                    rep['sanity'] = label_sanity(np.array(X), np.array(y))
                    rep['sanity']['note'] = 'rows in file order, contiguous folds; rows may come from one or several recordings'
    return f

def zarr_reader(paths, rep):
    import zarr, pandas as pd
    d = os.path.dirname(paths[0])
    rec = os.path.dirname(paths[2])
    meta = pd.read_csv(f'{rec}/metadata.tsv', sep='\t')
    rep['metadata_columns'] = list(meta.columns)
    z = zarr.open_array(f'{rec}/data', mode='r')
    X = np.asarray(z[:])
    rep['array_shape'] = list(X.shape)
    try:
        attrs = json.load(open(f'{rec}/zarr.json')).get('attributes', {})
        rep['attr_keys'] = list(attrs)[:20]
        sf = None
        for kk in ('sfreq', 'info'):
            if kk in attrs: pass
        txt = json.dumps(attrs)
        m = re.search(r'"sfreq":\s*([0-9.]+)', txt); sf = float(m.group(1)) if m else 200.0
    except Exception: sf = 200.0
    rep['sfreq'] = sf
    tcol = 'target' if 'target' in meta.columns else meta.columns[-1]
    rep['label_column'] = tcol
    rep['labels'] = dict(value_counts={str(k): int(v) for k, v in meta[tcol].astype(str).value_counts().items()})
    try:
        import universal_brain as ub
        a = np.concatenate(list(X[:max(1, int(np.ceil(40 * sf / X.shape[-1])))]), axis=-1) if X.ndim == 3 else X
        r = raw_from_array(a[:8] * (1e-6 if np.nanstd(a) > 1e-3 else 1), sf)
        x = ub.load_processor('small', device='eeg')(r, starts=[0.0], duration=8.0)['x']
        rep['ubm'] = dict(ok=bool(np.isfinite(x.numpy()).all()), x_shape=list(x.shape), note='channel names unknown in zarr chunk; positions from generic names')
    except Exception as e:
        rep['ubm'] = dict(ok=False, err=repr(e)[:300])
    if X.ndim == 3 and len(meta) == X.shape[0]:
        from scipy.signal import welch
        fq, p = welch(X[:, :16], sf, nperseg=int(min(sf, X.shape[-1])))
        F = np.concatenate([np.log(p[:, :, (fq >= lo) & (fq < hi)].mean(-1) + 1e-30) for lo, hi in [(1, 4), (4, 8), (8, 13), (13, 30), (30, 45)]], axis=1)
        rep['sanity'] = label_sanity(F, meta[tcol].astype(str).values)

def npz_reader(paths, rep):
    z = np.load(paths[0], allow_pickle=False)
    rep['npz_keys'] = {k: list(z[k].shape) for k in z.files}
    meta = json.load(open(paths[1]))
    rep['json_meta_keys'] = list(meta)[:30]
    lab = [k for k in z.files if re.search(r'label|target|freq|y$', k, re.I)]
    if lab:
        v = z[lab[0]].ravel()
        rep['labels'] = dict(value_counts={str(k): int(c) for k, c in zip(*np.unique(v, return_counts=True))})
    sig = [k for k in z.files if z[k].ndim >= 2]
    rep['signal_key'] = sig[0] if sig else None
    sf = float(meta.get('fs', meta.get('sfreq', meta.get('sample_rate', 250))))
    rep['sfreq'] = sf
    if sig:
        a = z[sig[0]]
        try:
            import universal_brain as ub
            aa = np.concatenate(list(a), axis=-1) if a.ndim == 3 else a
            if aa.shape[0] > aa.shape[1]: aa = aa.T
            r = raw_from_array(aa[:8] * (1e-6 if np.nanstd(aa) > 1e-3 else 1), sf)
            x = ub.load_processor('small', device='eeg')(r, starts=[0.0], duration=8.0)['x']
            rep['ubm'] = dict(ok=bool(np.isfinite(x.numpy()).all()), x_shape=list(x.shape), note='trials concatenated to reach >=33 s')
        except Exception as e:
            rep['ubm'] = dict(ok=False, err=repr(e)[:300])

def zarr_files(key):
    return [f'sourcedata/braindecode/dataset.zarr/recording_0/{p}' for p in ('data/c/0/0/0', 'data/zarr.json', 'metadata.tsv', 'zarr.json')]

HFSPEC = {
 'dronefreak/HMC-Sleep-Staging': dict(files=['samples/train-00000-of-00001.parquet'], reader=parquet_reader(r'stage|label|annotation')),
 'braindecode/isruc-sleep': dict(files=zarr_files('isruc'), reader=zarr_reader),
 'braindecode/bcic2a': dict(files=zarr_files('bcic2a'), reader=zarr_reader),
 'dronefreak/EEG-Motor-Movement-Imagery': dict(files=['data/train-00015-of-00016.parquet'], reader=parquet_reader(r'label|annotation|event|class|task')),
 'Twu31/ssvep-jfpm-12target': dict(files=['data/ssvep_20260725_171821.npz', 'data/ssvep_20260725_171821.json'], reader=npz_reader),
 'dronefreak/Siena-Scalp-EEG': dict(files=['samples/train-00000-of-00001.parquet'], reader=parquet_reader(r'seiz|label|ictal')),
 'braindecode/arithmetic_zyma2019': dict(files=zarr_files('arith'), reader=zarr_reader),
 'dronefreak/BIDMC-PPG-Respiration': dict(files=['data/train-00000-of-00001.parquet'], reader=parquet_reader(r'resp|rate|label|age|gender'), no_ubm=True),
 'dronefreak/Sleep-Accel': dict(files=['data/train-00000-of-00001.parquet'], reader=parquet_reader(r'stage|label|sleep'), no_ubm=True),
}

if __name__ == '__main__':
    key = sys.argv[1]
    rep = dict(id=key, started=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()))
    t0 = time.time()
    try:
        if key in ON: run_openneuro(key, rep)
        else: run_hf(key, rep)
    except Exception as e:
        rep['status'] = rep.get('status') if rep.get('status') else 'FAIL'
        rep['exception'] = repr(e)[:600]; rep['traceback'] = traceback.format_exc()[-1500:]
    rep['seconds'] = round(time.time() - t0, 1)
    fn = f'{OUT}/{key.replace("/", "__")}.json'
    json.dump(rep, open(fn + '.tmp', 'w'), indent=1, default=str); os.replace(fn + '.tmp', fn)
    print(key, rep.get('status'), rep.get('exception', '')[:200], (rep.get('sanity') or {}).get('bal_acc'), rep['seconds'], 's')
