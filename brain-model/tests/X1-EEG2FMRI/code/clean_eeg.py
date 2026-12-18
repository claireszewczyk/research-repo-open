"""MR-gradient (AAS on volume triggers) + ballistocardiogram (AAS on ECG R-peaks) correction
for the raw Penn State (ds003768) BrainVision EEG. Standard Allen et al. 1998/2000 approach.
Returns a 200-Hz mne Raw of EEG channels, cropped to the scanned period, plus R-peak times."""
import numpy as np, mne, scipy.signal as ss

def aas_gradient(data, onsets, L, k=21):
    """data (ch, n) float; onsets: volume onset samples (sync on, fixed TR); L samples per volume."""
    n_on = len(onsets)
    ep = np.stack([data[:, o:o + L] for o in onsets], 1)  # ch, vol, L
    out = data.copy()
    cs = np.cumsum(np.concatenate([np.zeros_like(ep[:, :1]), ep], 1), 1)
    h = k // 2
    for v in range(n_on):
        a, b = max(0, v - h), min(n_on, v + h + 1)
        if b - a < k:  # edges: shift the window
            a, b = (0, min(n_on, k)) if a == 0 else (max(0, n_on - k), n_on)
        tmpl = (cs[:, b] - cs[:, a]) / (b - a)
        out[:, onsets[v]:onsets[v] + L] -= tmpl
    return out

def spectral_hr(ecg, sf):
    b, a = ss.butter(3, [1 / (sf / 2), 40 / (sf / 2)], "band")
    e = ss.filtfilt(b, a, ecg)
    f, P = ss.welch(e, sf, nperseg=int(10 * sf))
    m = (f > 0.67) & (f < 2.0)
    return 60 * f[m][np.argmax(P[m])]

def rpeaks(ecg, sf, hr0):
    b, a = ss.butter(3, [5 / (sf / 2), 30 / (sf / 2)], "band")
    x = ss.filtfilt(b, a, ecg)
    if np.percentile(x, 99.5) < -np.percentile(x, 0.5):
        x = -x
    rr0 = 60.0 / hr0
    pk, pr = ss.find_peaks(x, distance=int(0.6 * rr0 * sf), prominence=0)
    if len(pk) < 10: return pk
    thr = 0.4 * np.median(np.sort(pr["prominences"])[-max(10, len(pk) // 2):])
    return pk[pr["prominences"] >= thr]

def plausible(pk, sf, n, hr0):
    if len(pk) < 10: return False
    hr = 60.0 / (np.median(np.diff(pk)) / sf)
    expected = n / sf * hr0 / 60
    return 40 <= hr <= 120 and abs(hr - hr0) / hr0 < 0.15 and 0.8 * expected <= len(pk) <= 1.2 * expected

def aas_bcg(data, pk, sf, k=21):
    rr = np.median(np.diff(pk))
    pre, post = int(0.25 * rr), int(0.75 * rr)
    good = [p for p in pk if p - pre >= 0 and p + post <= data.shape[1]]
    ep = np.stack([data[:, p - pre:p + post] for p in good], 1)
    out = data.copy(); n = len(good); h = k // 2
    for i, p in enumerate(good):
        a, b = max(0, i - h), min(n, i + h + 1)
        idx = [j for j in range(a, b) if j != i] or [i]
        out[:, p - pre:p + post] -= ep[:, idx].mean(1)
    return out

def clean_run(vhdr, tr=2.1):
    raw = mne.io.read_raw_brainvision(vhdr, preload=True, verbose=False)
    sf = raw.info["sfreq"]
    ev, ids = mne.events_from_annotations(raw, verbose=False)
    code = [v for k, v in ids.items() if "R128" in k]
    onsets = ev[ev[:, 2] == code[0], 0] if code else np.array([], int)
    L = int(round(tr * sf))
    d = np.diff(onsets)
    keep = onsets[np.r_[True, d >= L - 2]]  # drop duplicates
    onsets = keep[keep + L <= raw.n_times]
    data = raw.get_data() * 1e6  # µV
    data = data - data[:, onsets[0]:onsets[-1] + L].mean(1, keepdims=True)
    data = aas_gradient(data, onsets, L)
    seg = slice(onsets[0], onsets[-1] + L)
    data = data[:, seg]
    names = raw.ch_names
    info = mne.create_info(names, sf, ["ecg" if n == "ECG" else "eog" if n == "EOG" else "eeg" for n in names])
    r = mne.io.RawArray(data * 1e-6, info, verbose=False)
    r.filter(None, 70.0, verbose=False, n_jobs=1)
    r.resample(200, npad="auto", verbose=False)
    ecg = r.get_data(picks="ecg")[0] * 1e6
    hr0 = spectral_hr(ecg, 200.0)
    ev, _, _ = mne.preprocessing.find_ecg_events(r, ch_name="ECG", verbose=False)
    pk = ev[:, 0] - r.first_samp
    method = "mne"
    if not plausible(pk, 200.0, r.n_times, hr0):
        pk, method = rpeaks(ecg, 200.0, hr0), "own"
    if not plausible(pk, 200.0, r.n_times, hr0):
        raise ValueError(f"R-peak detection failed (spectral HR {hr0:.0f}, {len(pk)} peaks)")
    eeg_idx = mne.pick_types(r.info, eeg=True, eog=True)
    x = r.get_data() * 1e6
    x[eeg_idx] = aas_bcg(x[eeg_idx], pk, 200.0)
    pre_rms = r.get_data(picks='eeg').std(1) * 1e6
    r._data[:] = x * 1e-6
    r.info['description'] = f'bcg_rms_pre={pre_rms.mean():.2f};rpeak={method};hr0={hr0:.0f}'
    n_vol = len(onsets)
    return r, pk / 200.0, n_vol, onsets
