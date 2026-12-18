"""Shared code for idea #85 (propofol REM-like hysteresis in UBM space).

Re-implements the round-1/2 building blocks from their written description:
UBM = frozen universal_brain 'small' EEG encoder, mean-pooled tokens;
PERM = same architecture with every parameter tensor's entries permuted (seed 85);
HAND = handcrafted spectral/Hjorth features computed on the same model input x.
"""
import os, json, tempfile
import numpy as np
import torch
import mne
from scipy.signal import welch

TARGETS = ['F3', 'F4', 'C3', 'C4', 'O1', 'O2']
POSTERIOR = ['C3', 'C4', 'O1', 'O2']
WIN = 8.0
SFREQ = 200.0
BANDS = [(0.5, 4), (4, 8), (8, 12), (12, 16), (16, 30), (30, 45)]
SEED = 85
mne.set_log_level('ERROR')


def atomic_save_npz(path, **arrs):
    d = os.path.dirname(path) or '.'
    fd, tmp = tempfile.mkstemp(dir=d, suffix='.npz')
    os.close(fd)
    np.savez_compressed(tmp, **arrs)
    os.replace(tmp, path)


def atomic_json(path, obj):
    d = os.path.dirname(path) or '.'
    fd, tmp = tempfile.mkstemp(dir=d, suffix='.json')
    with os.fdopen(fd, 'w') as f:
        json.dump(obj, f, indent=2, default=float)
    os.replace(tmp, path)


_ENC = {}


def get_models():
    import universal_brain as ub
    if 'proc' not in _ENC:
        torch.set_num_threads(int(os.environ.get('NTHREADS', '4')))
        _ENC['proc'] = ub.load_processor('small', device='eeg')
        enc = ub.load_encoder('small', device='eeg').eval()
        perm = ub.load_encoder('small', device='eeg').eval()
        g = torch.Generator().manual_seed(SEED)
        with torch.no_grad():
            for p in perm.parameters():
                flat = p.data.view(-1)
                flat.copy_(flat[torch.randperm(flat.numel(), generator=g)])
        _ENC['ubm'], _ENC['perm'] = enc, perm
    return _ENC['proc'], _ENC['ubm'], _ENC['perm']


def finalize_raw(data, ch_names, sfreq):
    """data in volts (n_ch, n_times) -> Raw at 200 Hz with standard montage."""
    raw = mne.io.RawArray(np.asarray(data, dtype=np.float64), mne.create_info(list(ch_names), sfreq, 'eeg'))
    if sfreq != SFREQ:
        raw.resample(SFREQ, npad='auto')
    raw.set_montage('standard_1020', on_missing='ignore')
    return raw


def hand_features(x):
    """x: (n_win, n_ch, n_samp) model input at 200 Hz -> (n_win, n_ch*16)."""
    f, P = welch(x, fs=SFREQ, nperseg=400, axis=-1)
    feats = []
    tot = P[..., (f >= 0.5) & (f < 45)].sum(-1) + 1e-12
    bp = [P[..., (f >= lo) & (f < hi)].sum(-1) + 1e-12 for lo, hi in BANDS]
    feats += [np.log(b) for b in bp]
    feats += [b / tot for b in bp]
    cs = np.cumsum(P[..., (f >= 0.5) & (f < 45)], -1)
    fsel = f[(f >= 0.5) & (f < 45)]
    feats.append(fsel[np.argmax(cs >= 0.95 * cs[..., -1:], axis=-1)])  # SEF95
    d1 = np.diff(x, axis=-1); d2 = np.diff(d1, axis=-1)
    v0, v1, v2 = x.var(-1) + 1e-12, d1.var(-1) + 1e-12, d2.var(-1) + 1e-12
    mob = np.sqrt(v1 / v0); comp = np.sqrt(v2 / v1) / mob
    feats += [mob, comp, np.log(np.abs(d1).sum(-1) + 1e-12)]
    F = np.stack(feats, -1)  # (n_win, n_ch, 16)
    return F.reshape(len(x), -1).astype(np.float32)


def embed_raw(raw, starts, batch=64):
    """Run the UBM processor on raw once, then UBM/PERM/HAND on all windows."""
    proc, ubm, perm = get_models()
    out = {'ubm': [], 'perm': [], 'hand': []}
    starts = list(map(float, starts))
    for i in range(0, len(starts), 512):
        inp = proc(raw, starts=starts[i:i + 512], duration=WIN)
        x = inp['x']
        out['hand'].append(hand_features(x.numpy()))
        with torch.no_grad():
            for j in range(0, len(x), batch):
                kw = {k: v[j:j + batch] for k, v in inp.items()}
                out['ubm'].append(ubm(**kw).mean(1).numpy())
                out['perm'].append(perm(**kw).mean(1).numpy())
    return {k: np.concatenate(v).astype(np.float32) for k, v in out.items()}


def regress_out(data, regs):
    """OLS-remove regressors (n_reg, T) from data (n_ch, T); both already band-limited."""
    X = np.vstack([regs, np.ones(regs.shape[1])]).T
    beta, *_ = np.linalg.lstsq(X, data.T, rcond=None)
    return data - (X @ beta).T


def bandlimit(a, sf, lo=0.1, hi=75.0):
    return mne.filter.filter_data(np.asarray(a, dtype=np.float64), sf, lo, min(hi, sf / 2 - 1), verbose=False)


def win_starts(t0, t1, step=4.0):
    return np.arange(max(0.0, t0), t1 - WIN + 1e-9, step)
