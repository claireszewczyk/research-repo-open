"""Shared pipeline for W2 #48 (heartbeat-locked UBM embeddings vs meditation depth).

Reuses round 1's common.py machinery (permuted() PERM control, processor/encoder loading)
copied in code/common.py. See docs/preregistration.md for every choice made here.
"""
import hashlib
import os
import warnings

import numpy as np
import torch
from scipy import signal

warnings.filterwarnings("ignore")
import mne  # noqa: E402

mne.set_log_level("ERROR")
import logging  # noqa: E402

logging.getLogger("neuralset").setLevel(logging.ERROR)
torch.set_num_threads(int(os.environ.get("NTHREADS", "2")))

UBM_CH = ["F3", "Fz", "F4", "C3", "Cz", "C4", "Pz", "Oz"]
WIN = 2.0          # seconds
PRE = 0.5          # window starts 0.5 s before the R-peak
MAXW = 20          # windows per segment and kind
PAD = 20.0         # filter context on each side of a segment (deviation D1)

_ENC = {}


def encoders():
    if not _ENC:
        import common  # round 1 machinery
        _ENC["proc"] = common.processor("small")
        _ENC["ubm"] = common.encoder("small", None)
        _ENC["perm"] = common.encoder("small", 0)
    return _ENC


def seed_of(*parts):
    return int(hashlib.sha256("|".join(map(str, parts)).encode()).hexdigest()[:8], 16)


# ---------------------------------------------------------------- cardiac
def r_peaks(ecg, sf):
    import neurokit2 as nk
    clean = nk.ecg_clean(ecg, sampling_rate=sf)
    _, info = nk.ecg_peaks(clean, sampling_rate=sf)
    return np.asarray(info["ECG_R_Peaks"], int)


def hrv(rpk_s):
    """rpk_s: R-peak times (s) inside a segment -> dict of HR/HRV."""
    rr = np.diff(rpk_s)
    out = dict(hr=np.nan, sdnn=np.nan, rmssd=np.nan, lfhf=np.nan, rr_bad=1.0)
    if len(rr) < 5:
        return out
    bad = ((rr < 0.33) | (rr > 1.8)).mean()
    out["rr_bad"] = bad
    g = rr[(rr >= 0.33) & (rr <= 1.8)]
    if len(g) < 5:
        return out
    out["hr"] = 60 / g.mean()
    out["sdnn"] = g.std() * 1000
    out["rmssd"] = np.sqrt(np.mean(np.diff(g) ** 2)) * 1000
    try:
        t = rpk_s[1:][(rr >= 0.33) & (rr <= 1.8)]
        f = np.linspace(0.04, 0.4, 73)
        p = signal.lombscargle(t, g - g.mean(), 2 * np.pi * f, normalize=False)
        lf, hf = p[f < 0.15].sum(), p[f >= 0.15].sum()
        out["lfhf"] = np.log((lf + 1e-12) / (hf + 1e-12))
    except Exception:
        pass
    return out


def ecg_regress(eeg, ecg, sf):
    """Least-squares removal of ECG, +-20 ms lags (4 ms steps) and its derivative from each row."""
    lag_step = max(1, int(round(0.004 * sf)))
    maxlag = int(round(0.020 * sf))
    e = (ecg - ecg.mean()) / (ecg.std() + 1e-12)
    cols = [np.roll(e, k) for k in range(-maxlag, maxlag + 1, lag_step)]
    cols.append(np.gradient(e))
    cols.append(np.ones_like(e))
    X = np.stack(cols, 1)
    beta, *_ = np.linalg.lstsq(X, eeg.T, rcond=None)
    return eeg - (X @ beta).T


# ---------------------------------------------------------------- HAND
BANDS = dict(delta=(1, 4), theta=(4, 8), alpha=(8, 13), beta=(13, 30), lgam=(30, 45))


def _bp(x, sf, lo, hi, order=3):
    b, a = signal.butter(order, [lo, min(hi, sf / 2 - 1)], btype="band", fs=sf)
    return signal.filtfilt(b, a, x, axis=-1)


def _logpow(f, p, lo, hi):
    m = (f >= lo) & (f < hi)
    return np.log(p[..., m].mean(-1) + 1e-30)


def segment_hand(seg, sf, idx, emg, resp, gsr, rpk_s, t_in_block):
    """seg: dict name->1D avg-referenced EEG over the segment only. Returns dict of segment features."""
    out = {}
    grp = dict(front=["F3", "Fz", "F4"], cent=["C3", "Cz", "C4"], post=["Pz", "Oz"])
    nper = int(4 * sf)
    for g, chs in grp.items():
        x = np.stack([seg[c] for c in chs])
        f, p = signal.welch(x, fs=sf, nperseg=min(nper, x.shape[1]))
        p = p.mean(0)
        tot = p[(f >= 1) & (f < 45)].sum()
        for b, (lo, hi) in BANDS.items():
            out[f"seg_{g}_{b}"] = _logpow(f, p, lo, hi)
        out[f"seg_{g}_reltheta"] = p[(f >= 4) & (f < 8)].sum() / tot
        out[f"seg_{g}_relalpha"] = p[(f >= 8) & (f < 13)].sum() / tot
        out[f"seg_{g}_theta_alpha"] = out[f"seg_{g}_theta"] - out[f"seg_{g}_alpha"]
        if g == "post":
            m = (f >= 7) & (f <= 14)
            out["seg_iapf"] = f[m][np.argmax(p[m])]
    for nm, chs, lo, hi in [("seg_temp_hf", ["T7", "T8"], 30, 45), ("seg_fp_slow", ["Fp1", "Fp2"], 0.5, 2)]:
        x = np.stack([seg[c] for c in chs])
        f, p = signal.welch(x, fs=sf, nperseg=min(nper, x.shape[1]))
        out[nm] = _logpow(f, p.mean(0), lo, hi)
    if emg is not None:
        out["seg_emg"] = np.log(np.sqrt((emg ** 2).mean()) + 1e-12)  # emg is pre-filtered 20-200 Hz, pooled
    else:
        out["seg_emg"] = np.nan
    if resp is not None and np.std(resp) > 0:
        r = signal.detrend(resp)
        f, p = signal.welch(r, fs=sf, nperseg=min(int(30 * sf), len(r)))
        m = (f >= 0.1) & (f <= 0.7)
        out["resp_rate"] = f[m][np.argmax(p[m])] * 60
        out["resp_amp"] = np.log(np.std(_bp(r, sf, 0.1, 0.7, 2)) + 1e-12)
    else:
        out["resp_rate"] = out["resp_amp"] = np.nan
    if gsr is not None and np.std(gsr) > 0:
        out["gsr_mean"] = float(np.mean(gsr))
        out["gsr_slope"] = float(np.polyfit(np.arange(len(gsr)) / sf, gsr, 1)[0])
    else:
        out["gsr_mean"] = out["gsr_slope"] = np.nan
    h = hrv(rpk_s)
    out.update({k: h[k] for k in ("hr", "sdnn", "rmssd", "lfhf")})
    out["t_in_block"] = t_in_block
    return out


def window_hand(seg8, segfull, sf, starts_s, rpk_s, emg):
    """Per-window features. seg8: (8, n) EEG over the segment (UBM channels, 0.5-30 Hz for HEP);
    starts_s: window starts relative to segment start."""
    n = len(starts_s)
    L = int(WIN * sf)
    filt = _bp(seg8, sf, 0.5, 30)
    feats = []
    for t0 in starts_s:
        a = int(round(t0 * sf))
        w = seg8[:, a:a + L]
        wf = filt[:, a:a + L]
        hep = wf[:, int(0.7 * sf):int(1.1 * sf)].mean(1)  # 200-600 ms after the anchor at 0.5 s
        f, p = signal.welch(w, fs=sf, nperseg=min(L, int(sf)))
        pw = [_logpow(f, p, *BANDS[b]).mean() for b in ("theta", "alpha", "beta", "lgam")]
        tw = np.stack([segfull["T7"][a:a + L], segfull["T8"][a:a + L]])
        f2, p2 = signal.welch(tw, fs=sf, nperseg=min(L, int(sf)))
        fp = np.stack([segfull["Fp1"][a:a + L], segfull["Fp2"][a:a + L]])
        f3, p3 = signal.welch(fp, fs=sf, nperseg=L)
        anchor = t0 + PRE
        prev = rpk_s[rpk_s <= anchor + 1e-6]
        nxt = rpk_s[rpk_s > anchor + 1e-6]
        rr_prev = prev[-1] - prev[-2] if len(prev) >= 2 else np.nan
        rr_next = (nxt[0] - prev[-1]) if (len(nxt) and len(prev)) else np.nan
        e = np.nan
        if emg is not None:
            y = emg[a:a + L]
            e = np.log(np.sqrt((y ** 2).mean()) + 1e-12)
        feats.append(np.concatenate([hep, pw, [_logpow(f2, p2.mean(0), 30, 45), _logpow(f3, p3.mean(0), 0.5, 2),
                                               rr_prev, rr_next, e]]))
    names = [f"win_hep_{c}" for c in UBM_CH] + ["win_theta", "win_alpha", "win_beta", "win_lgam",
                                                "win_temp_hf", "win_fp_slow", "win_rr_prev", "win_rr_next", "win_emg"]
    return np.array(feats).reshape(n, -1), names


# ---------------------------------------------------------------- embedding
@torch.no_grad()
def embed_span(span8, sf, starts_abs, which):
    """span8: (8, n) volts, UBM channels; starts_abs: window starts (s) relative to span start.
    Returns (W, 4*384) time-resolved embedding: tokens channel-major (ch*4+t), mean over channels."""
    E = encoders()
    raw = mne.io.RawArray(span8.astype(np.float64), mne.create_info(UBM_CH, sf, "eeg"))
    raw.set_montage("standard_1020")
    inp = E["proc"](raw, starts=list(map(float, starts_abs)), duration=WIN)
    enc = E[which]
    out = []
    for i in range(0, len(inp["x"]), 64):
        tok = enc(x=inp["x"][i:i + 64], channel_positions=inp["channel_positions"][i:i + 64])
        W = tok.shape[0]
        tok = tok.reshape(W, 8, -1, tok.shape[-1]).mean(1)  # (W, 4, 384)
        out.append(tok.reshape(W, -1).float().numpy())
    return np.concatenate(out)


def process_segment(span, sf, names, seg_a, seg_b, ecg, emg, resp, gsr, t_in_block, rng, do_embed=True):
    """span: (nch, n) avg-referenced EEG (names) for [seg_a-PAD, seg_b+PAD]; seg_a/seg_b: sample idx of segment
    inside span. Returns dict or None (with reason)."""
    seg_len = (seg_b - seg_a) / sf
    rp = r_peaks(ecg, sf)
    rp_s = rp / sf
    in_seg = rp_s[(rp_s >= seg_a / sf) & (rp_s <= seg_b / sf)]
    h = hrv(in_seg)
    if h["rr_bad"] > 0.10 or np.isnan(h["hr"]):
        return dict(skip="bad_rr")
    seg_t0 = seg_a / sf
    cand = in_seg[(in_seg - PRE >= seg_t0) & (in_seg - PRE + WIN <= seg_b / sf)]
    if len(cand) < 5:
        return dict(skip="few_beats")
    sel = cand[np.unique(np.linspace(0, len(cand) - 1, min(MAXW, len(cand))).round().astype(int))]
    r_starts = sel - PRE  # relative to span start
    rnd_starts = np.sort(rng.uniform(seg_t0, seg_b / sf - WIN, len(sel)))
    ix = {n: i for i, n in enumerate(names)}
    seg = {n: span[ix[n], seg_a:seg_b] for n in names}
    seg8 = np.stack([seg[c] for c in UBM_CH])
    emg_s = emg[seg_a:seg_b] if emg is not None else None
    rp_rel = in_seg - seg_t0
    sh = segment_hand(seg, sf, ix, emg_s, resp[seg_a:seg_b] if resp is not None else None,
                      gsr[seg_a:seg_b] if gsr is not None else None, rp_rel, t_in_block)
    # segment-average HEP over all beats in the segment
    filt = _bp(seg8, sf, 0.5, 30)
    eps = [filt[:, int((r + 0.2) * sf):int((r + 0.6) * sf)].mean(1) for r in rp_rel
           if r + 0.6 < seg_len and r - 0.0 > 0]
    seghep = np.mean(eps, 0) if eps else np.full(8, np.nan)
    for c, v in zip(UBM_CH, seghep):
        sh[f"seg_hep_{c}"] = v
    wR, wnames = window_hand(seg8, seg, sf, r_starts - seg_t0, rp_rel, emg_s)
    wX, _ = window_hand(seg8, seg, sf, rnd_starts - seg_t0, rp_rel, emg_s)
    out = dict(seg=sh, wnames=wnames, hand_R=wR, hand_rand=wX, r_starts=r_starts, rnd_starts=rnd_starts,
               nbeats=len(in_seg), seg_len=seg_len)
    if do_embed:
        span8 = np.stack([span[ix[c]] for c in UBM_CH])
        out["ubm_R"] = embed_span(span8, sf, r_starts, "ubm")
        out["ubm_rand"] = embed_span(span8, sf, rnd_starts, "ubm")
        out["perm_R"] = embed_span(span8, sf, r_starts, "perm")
        eeg_idx = [ix[c] for c in UBM_CH]
        span8r = ecg_regress(span[eeg_idx], ecg, sf)
        out["ubm_Recg"] = embed_span(span8r, sf, r_starts, "ubm")
    return out


def pack_session(results, meta_rows, path):
    """results: list of process_segment outputs (non-skipped); meta_rows: list of dicts (segment metadata)."""
    if not results:
        np.savez(path + ".tmp.npz", empty=True)
        os.replace(path + ".tmp.npz", path)
        return
    segkeys = sorted(results[0]["seg"].keys())
    D = {}
    nR = [len(r["r_starts"]) for r in results]
    D["seg_feats"] = np.array([[r["seg"][k] for k in segkeys] for r in results], float)
    D["seg_names"] = np.array(segkeys)
    D["win_names"] = np.array(results[0]["wnames"])
    for k in ("hand_R", "hand_rand", "ubm_R", "ubm_rand", "perm_R", "ubm_Recg"):
        if k in results[0]:
            D[k] = np.concatenate([r[k] for r in results]).astype(np.float32)
    D["win_seg"] = np.repeat(np.arange(len(results)), nR)
    for k in meta_rows[0]:
        D["seg_" + k] = np.array([m[k] for m in meta_rows])
    D["nbeats"] = np.array([r["nbeats"] for r in results])
    np.savez(path + ".tmp.npz", **D)
    os.replace(path + ".tmp.npz", path)
