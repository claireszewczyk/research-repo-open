"""Per-recording feature extraction used by all three builders (one fresh process per subject)."""
import numpy as np, lib
from scipy import signal

def blink_counts(fp_minus_occ_uV, sfreq, starts, win=lib.WIN, thr=75.0):
    """Blink proxy: peaks > thr uV in 0.5-8 Hz band of mean(Fp1,Fp2)-mean(O1,O2). Count per window."""
    if fp_minus_occ_uV is None:
        return np.full(len(starts), np.nan, np.float32)
    b, a = signal.butter(2, [0.5, 8], btype="band", fs=sfreq)
    v = signal.filtfilt(b, a, fp_minus_occ_uV)
    pk, _ = signal.find_peaks(v, height=thr, distance=int(0.3 * sfreq), prominence=thr * 0.8)
    pk_t = pk / sfreq
    return np.array([((pk_t >= s) & (pk_t < s + win)).sum() for s in starts], np.float32)

def features(data_uV, sfreq, starts, do_perm=True, do_four=True):
    """data_uV: (6, T) in lib.CH order, already CAR'd. Returns dict of per-window arrays."""
    out = {}
    raw = lib.make_raw(data_uV, sfreq, lib.CH)
    inp = lib.preprocess(raw, starts)
    x = np.asarray(inp["x"])
    out["hand"] = lib.hand_features(x)
    out["ta"] = lib.theta_alpha(x).astype(np.float32)
    out["emb_ubm"] = lib.embed(inp)
    if do_perm:
        for s in (0, 1, 2):
            out[f"emb_perm{s}"] = lib.embed(inp, perm=s)
    del inp, x, raw
    if do_four:   # C/O-only (no frontal channels): kill test for frontal slow-eye-movement leakage
        idx = [2, 3, 4, 5]
        d4 = data_uV[idx] - data_uV[idx].mean(0, keepdims=True)
        raw4 = lib.make_raw(d4, sfreq, [lib.CH[i] for i in idx])
        inp4 = lib.preprocess(raw4, starts)
        out["emb_ubm4"] = lib.embed(inp4)
        out["hand4"] = lib.hand_features(np.asarray(inp4["x"]))
    return out
