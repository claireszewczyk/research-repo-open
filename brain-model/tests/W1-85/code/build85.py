"""Per-recording feature builder. One fresh process per call (memory hygiene).

usage: python build85.py psg <sub-XXX>     # ds005207 probe-training windows
       python build85.py an  <sub-XX>      # ds004541 primary
       python build85.py sd  <sub-XXXX>    # ds005620 second dataset
       python build85.py synth <name>      # synthetic dry run
Writes $WORK/<kind>_<sub>_<variant>.npz plus a meta json.
"""
import os, sys, json, glob
import numpy as np, pandas as pd, mne
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib85 import *

DATA = os.environ.get('DATA', 'DATA_DIR/data')
WORK = os.environ.get('WORK', 'DATA_DIR/data/work')
os.makedirs(WORK, exist_ok=True)
rng = np.random.default_rng(SEED)


def save(kind, sub, variant, feats, **extra):
    atomic_save_npz(f'{WORK}/{kind}_{sub}_{variant}.npz', **feats, **extra)


# ---------------------------------------------------------------- ds005207
def build_psg(sub):
    d = f'{DATA}/ds005207'
    setf = f'{d}/{sub}_ses-001_task-sleep_acq-PSG_eeg.set'
    sc = pd.read_csv(f'{d}/{sub}_ses-001_task-sleep_acq-PSGScoring_events.tsv', sep='\t')
    raw0 = mne.io.read_raw_eeglab(setf, preload=True)
    names = {t: [c for c in raw0.ch_names if c.split(':')[0] == t][0] for t in TARGETS}
    dur = raw0.n_times / raw0.info['sfreq']
    lab_map = {1: 'W', 2: 'REM', 3: 'N1', 4: 'N2', 5: 'N3'}
    rows = []
    for on, st in zip(sc['onset'], sc['staging']):
        try:
            st = int(st)
        except Exception:
            continue
        if st in lab_map and on + 30 <= dur:
            for off in (3, 11, 19):
                rows.append((on + off, lab_map[st]))
    df = pd.DataFrame(rows, columns=['start', 'stage'])
    keep = []
    for st, g in df.groupby('stage'):
        idx = g.index.values
        keep += list(rng.choice(idx, min(400, len(idx)), replace=False))
    df = df.loc[sorted(keep)]
    sf = raw0.info['sfreq']
    for variant, chans in (('base', TARGETS), ('post', POSTERIOR)):
        data = raw0.get_data(picks=[names[c] for c in chans])
        raw = finalize_raw(data, chans, sf)
        feats = embed_raw(raw, df['start'].values)
        save('psg', sub, variant, feats, stage=df['stage'].values.astype('U3'), start=df['start'].values)
    atomic_json(f'{WORK}/psg_{sub}_meta.json', {'sub': sub, 'n': len(df), 'counts': df['stage'].value_counts().to_dict(), 'channels': names, 'sfreq': sf})


# ---------------------------------------------------------------- ds004541
NEIGH = {'F3': ['F3', 'F1', 'F5', 'FC3', 'AF3'], 'F4': ['F4', 'F2', 'F6', 'FC4', 'AF4'],
         'C3': ['C3', 'C1', 'C5', 'CP3', 'FC3'], 'C4': ['C4', 'C2', 'C6', 'CP4', 'FC4'],
         'O1': ['O1', 'PO3', 'PO7', 'P3', 'P5'], 'O2': ['O2', 'PO4', 'PO8', 'P4', 'P6']}


def qc_ok(sig_v, sf):
    """sig in volts, baseline segment. robust SD of 0.5-45 Hz in [2,150] uV; flat = fraction of 1-s blocks with peak-to-peak < 1 uV, must be < 1% (D1)."""
    x = mne.filter.filter_data(sig_v[None].astype(np.float64), sf, 0.5, 45, verbose=False)[0] * 1e6
    rsd = 1.4826 * np.median(np.abs(x - np.median(x)))
    n = int(sf); blk = sig_v[:len(sig_v) // n * n].reshape(-1, n) * 1e6
    flat = np.mean(np.ptp(blk, axis=1) < 1.0) if len(blk) else 1.0
    return bool(2 <= rsd <= 150 and flat < 0.01), float(rsd), float(flat)


def build_an(sub, variants=('base', 'eogreg', 'post', 'cropD', 'cropU')):
    d = f'{DATA}/ds004541'
    edf = f'{d}/{sub}_ses-01_task-anesthesia_eeg.edf'
    ch = pd.read_csv(f'{d}/{sub}_ses-01_task-anesthesia_channels.tsv', sep='\t')
    ev = pd.read_csv(f'{d}/{sub}_ses-01_task-anesthesia_events.tsv', sep='\t')
    ev.columns = [c.strip().lstrip('﻿') for c in ev.columns]
    t = {k: float(ev.loc[ev.trial_type == k, 'onset'].iloc[0]) for k in ('start', 'loc', 'roc')}
    flag = dict(zip(ch['name'], ch['status']))
    cand = sorted({c for v in NEIGH.values() for c in v} | {'M1', 'M2', 'TP7', 'TP8', 'Fp1', 'Fpz', 'Fp2', 'AF3', 'AF4'})
    raw0 = mne.io.read_raw_edf(edf, include=[c for c in cand if c in flag], preload=True)
    sf = raw0.info['sfreq']
    b0, b1 = int(max(0, t['start'] - 180) * sf), int(t['start'] * sf)
    usable, qc = {}, {}
    for c in raw0.ch_names:
        ok, rsd, flat = qc_ok(raw0.get_data(picks=[c])[0, b0:b1], sf)
        qc[c] = {'flag': flag.get(c), 'qc_ok': ok, 'rsd_uV': rsd, 'flat': flat}
        usable[c] = (flag.get(c) == 'good') or ok
    chosen, degraded, used = {}, [], set()
    for tgt in TARGETS:
        pick = next((c for c in NEIGH[tgt] if c in usable and usable[c] and c not in used), None)
        if pick is None:
            pick = next(c for c in NEIGH[tgt] if c in raw0.ch_names and c not in used)
            degraded.append(tgt)
        chosen[tgt] = pick; used.add(pick)
    U = lambda cs: [c for c in cs if c in usable and usable[c]]
    if len(U(['M1', 'M2'])):
        ref = U(['M1', 'M2'])
    elif len(U(['TP7', 'TP8'])):
        ref = U(['TP7', 'TP8'])
    else:
        ref = [c for c in raw0.ch_names if usable[c]]
    eogc = U(['Fp1', 'Fpz', 'Fp2']) or U(['AF3', 'AF4'])
    allx = raw0.get_data()
    refsig = allx[[raw0.ch_names.index(c) for c in ref]].mean(0)
    sig = {tg: allx[raw0.ch_names.index(c)] - refsig for tg, c in chosen.items()}
    eog = allx[[raw0.ch_names.index(c) for c in eogc]].mean(0) - refsig if eogc else None
    del allx, raw0
    dur = len(refsig) / sf
    meta = {'sub': sub, 'events': t, 'chosen': chosen, 'degraded': degraded, 'ref': ref, 'eog_proxy': eogc,
            'qc': qc, 'duration': dur}
    for variant in variants:
        chans = POSTERIOR if variant == 'post' else TARGETS
        data = np.vstack([sig[c] for c in chans])
        t0, t1 = 0.0, dur
        if variant == 'eogreg':
            if eog is None:
                meta['eogreg'] = 'skipped: no usable proxy'; continue
            data = regress_out(bandlimit(data, sf), bandlimit(eog[None], sf))
        if variant in ('cropD', 'cropU'):
            c = t['loc'] if variant == 'cropD' else t['roc']
            t0, t1 = max(0.0, c - 600), min(dur, c + 600)
            data = data[:, int(t0 * sf):int(t1 * sf)]
        raw = finalize_raw(data, chans, sf)
        starts = win_starts(0, t1 - t0)
        feats = embed_raw(raw, starts)
        save('an', sub, variant, feats, center=starts + t0 + WIN / 2)
    atomic_json(f'{WORK}/an_{sub}_meta.json', meta)


# ---------------------------------------------------------------- ds005620
def build_sd(sub):
    d = f'{DATA}/ds005620'
    files = sorted(glob.glob(f'{d}/{sub}_task-*_eeg.vhdr'))
    meta = {'sub': sub, 'files': []}
    for vh in files:
        tag = os.path.basename(vh).split('_task-')[1].replace('_eeg.vhdr', '')
        raw0 = mne.io.read_raw_brainvision(vh, preload=False)
        need = TARGETS + ['TP9', 'TP10', 'VEOG', 'HEOG']
        if any(c not in raw0.ch_names for c in need):
            meta['files'].append({'tag': tag, 'skipped': 'missing channels'}); continue
        raw0.pick(need).load_data()
        sf = raw0.info['sfreq']
        x = raw0.get_data()
        ref = x[6:8].mean(0)
        sig = x[:6] - ref
        eog = x[8:10]
        del raw0, x
        dur = sig.shape[1] / sf
        if dur < 60:  # D2: too short for the processor's 0.1 Hz FIR
            meta['files'].append({'tag': tag, 'duration': dur, 'skipped': 'shorter than 60 s'}); continue
        for variant in ('base', 'eogreg'):
            data = sig if variant == 'base' else regress_out(bandlimit(sig, sf), bandlimit(eog, sf))
            raw = finalize_raw(data, TARGETS, sf)
            starts = win_starts(0, dur)
            feats = embed_raw(raw, starts)
            save('sd', sub, f'{tag}_{variant}', feats, center=starts + WIN / 2)
        meta['files'].append({'tag': tag, 'duration': dur, 'sfreq': sf})
    atomic_json(f'{WORK}/sd_{sub}_meta.json', meta)


# ---------------------------------------------------------------- synthetic
def build_synth(name):
    """Fake 'anesthesia' recording + fake PSG subjects to exercise the full pipeline."""
    sf = 250.0
    r = np.random.default_rng(abs(hash(name)) % 2**32)
    if name.startswith('psg'):
        stages = ['W', 'N1', 'N2', 'N3', 'REM']
        rows, sig = [], []
        for i in range(150):
            st = stages[i % 5]
            f0 = {'W': 10, 'N1': 6, 'N2': 13, 'N3': 2, 'REM': 5}[st]
            tt = np.arange(int(30 * sf)) / sf
            sig.append(20e-6 * np.sin(2 * np.pi * f0 * tt)[None] + 10e-6 * r.standard_normal((6, len(tt))))
            for off in (3, 11, 19): rows.append((i * 30 + off, st))
        data = np.concatenate(sig, 1)
        df = pd.DataFrame(rows, columns=['start', 'stage'])
        for variant, chans in (('base', TARGETS), ('post', POSTERIOR)):
            raw = finalize_raw(data[[TARGETS.index(c) for c in chans]], chans, sf)
            feats = embed_raw(raw, df['start'].values)
            save('psg', name, variant, feats, stage=df['stage'].values.astype('U3'), start=df['start'].values)
        atomic_json(f'{WORK}/psg_{name}_meta.json', {'sub': name})
    else:
        dur = 1500; tt = np.arange(int(dur * sf)) / sf
        data = 10e-6 * r.standard_normal((6, len(tt))) + 20e-6 * np.sin(2 * np.pi * 10 * tt)
        t = {'start': 200.0, 'loc': 500.0, 'roc': 1200.0}
        if 'pos' in name:  # positive control: REM-like 5 Hz only around LOC
            m = (tt >= 320) & (tt < 680)
            data[:, m] = 10e-6 * r.standard_normal((6, m.sum())) + 20e-6 * np.sin(2 * np.pi * 5 * tt[m])
        for variant in ('base', 'eogreg', 'post', 'cropD', 'cropU'):
            chans = POSTERIOR if variant == 'post' else TARGETS
            dd = data[[TARGETS.index(c) for c in chans]]; t0, t1 = 0, dur
            if variant == 'eogreg':
                dd = regress_out(bandlimit(dd, sf), bandlimit(dd[:1] * 0.5 + 1e-6 * r.standard_normal((1, dd.shape[1])), sf))
            if variant in ('cropD', 'cropU'):
                c = t['loc'] if variant == 'cropD' else t['roc']; t0, t1 = max(0.0, c - 600), min(dur, c + 600)
                dd = dd[:, int(t0 * sf):int(t1 * sf)]
            raw = finalize_raw(dd, chans, sf)
            starts = win_starts(0, t1 - t0)
            feats = embed_raw(raw, starts)
            save('an', name, variant, feats, center=starts + t0 + WIN / 2)
        atomic_json(f'{WORK}/an_{name}_meta.json', {'sub': name, 'events': t, 'duration': dur})
        for tag in ('awake_acq-EC', 'sed_acq-rest_run-1'):
            raw = finalize_raw(data[:, :int(300 * sf)] * (1 if 'awake' in tag else 2), TARGETS, sf)
            starts = win_starts(0, 300)
            feats = embed_raw(raw, starts)
            for v in ('base', 'eogreg'):
                save('sd', name, f'{tag}_{v}', feats, center=starts + 4)
        atomic_json(f'{WORK}/sd_{name}_meta.json', {'sub': name})


if __name__ == '__main__':
    kind, sub = sys.argv[1], sys.argv[2]
    {'psg': build_psg, 'an': build_an, 'sd': build_sd, 'synth': build_synth}[kind](sub)
    print('built', kind, sub)
