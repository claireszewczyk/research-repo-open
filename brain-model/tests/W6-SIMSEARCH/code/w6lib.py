"""w6lib: shared machinery for W6 label-free similarity search.

Reused (copied, definitions unchanged) from earlier project code:
  * HMC / ds007181 loaders, sleep HAND features (EEG part), 30-s epoching: W3/W5 w3lib.py
  * general HAND (per-channel spectral/Hjorth + coherence): W4 label-efficiency lib.py (from CHECK home-turf)
  * PERM recipe: every parameter tensor's entries permuted, torch generator seed 7 (round 1)
New here: AMP twin, window builders for ds004148 / ds004362, embedding with token-mean and
per-channel pooling, retrieval metrics (other-subject kNN, macro P@k, macro mAP, CSLS, hubness).
"""
import copy, glob, logging, os, warnings
import numpy as np
from scipy import signal, stats

warnings.filterwarnings("ignore")
logging.getLogger("neuralset").setLevel(logging.ERROR)
os.environ.setdefault("LOGURU_LEVEL", "ERROR")

DATA = "DATA_DIR/data"
WORK = f"{DATA}/work_w6"
PERM_SEED = 7
os.makedirs(WORK, exist_ok=True)

SLEEP_EEG = ["F4", "C3", "C4", "O2"]
TEN20 = ["Fp1", "Fp2", "F7", "F3", "Fz", "F4", "F8", "T7", "C3", "Cz", "C4", "T8",
         "P7", "P3", "Pz", "P4", "P8", "O1", "O2"]
MI_CH = ["FC5", "FC3", "FC1", "FCz", "FC2", "FC4", "FC6", "C5", "C3", "C1", "Cz", "C2", "C4", "C6",
         "CP5", "CP3", "CP1", "CPz", "CP2", "CP4", "CP6"]


def atomic_savez(path, **kw):
    tmp = path + ".tmp.npz"
    np.savez(tmp, **kw)
    os.replace(tmp, path)


def resample_to(x, fs, target):
    if abs(fs - target) < 1e-6:
        return x
    from fractions import Fraction
    fr = Fraction(target / fs).limit_denominator(1000)
    return signal.resample_poly(x, fr.numerator, fr.denominator, axis=-1)


def bandpass(x, fs, lo, hi, order=4):
    sos = signal.butter(order, [lo, hi], btype="band", fs=fs, output="sos")
    return signal.sosfiltfilt(sos, x, axis=-1)


# ============================ sleep loaders (w3lib) ============================
HMC_MAP = {"W": 0, "N1": 1, "N2": 2, "N3": 3, "R": 4}
ZAN_MAP = {"W": 0, "N1": 1, "N2": 2, "N3": 3, "N4": 3, "REM": 4, "R": 4}


def load_hmc(unit, shard_path):
    """-> eeg (4,T) V at 256 Hz, onsets (s), stages 0-4 (-1 unscored/short)."""
    import pyarrow.parquet as pq
    t = pq.read_table(shard_path, filters=[("recording", "=", unit)]).to_pandas().sort_values("epoch")
    ch = list(t.channels.iloc[0]); idx = {c: i for i, c in enumerate(ch)}
    lo, hi = np.array(t.dig_min.iloc[0], float)[:, None], np.array(t.dig_max.iloc[0], float)[:, None]
    pl, ph = np.array(t.phys_min.iloc[0], float)[:, None], np.array(t.phys_max.iloc[0], float)[:, None]
    units = list(t.units.iloc[0])
    sig = np.concatenate([np.stack([np.asarray(r, np.float64) for r in s]) for s in t.signal.values], axis=1)
    uv = (sig - lo) * (ph - pl) / (hi - lo) + pl
    scale = np.array([1e-6 if str(u).lower() in ("uv", "µv") else (1e-3 if str(u).lower() == "mv" else 1.0)
                      for u in units])[:, None]
    v = uv * scale
    eeg = np.stack([v[idx[f"EEG {n}"]] for n in ("F4-M1", "C3-M2", "C4-M1", "O2-M1")])
    onsets = t.onset_s.values.astype(float)
    st = np.array([HMC_MAP.get(s, -1) if isinstance(s, str) else -1 for s in t.stage.values])
    st[t.n_samples.values < 7680] = -1
    return eeg, 256.0, onsets, st


def load_zan(unit, path_dir):
    import mne, pandas as pd
    f = glob.glob(f"{path_dir}/{unit}/eeg/*acq-PSG_eeg.edf")[0]
    ev = pd.read_csv(f.replace("_eeg.edf", "_events.tsv"), sep="\t")
    raw = mne.io.read_raw_edf(f, preload=False, verbose=False)
    low = {c.lower().replace(" ", ""): c for c in raw.ch_names}
    names = [low[n.lower()] for n in ["F4-M1", "C3-M2", "C4-M1", "O2-M1"]]
    raw.pick(names).load_data(verbose=False)
    fs0 = raw.info["sfreq"]
    d = resample_to(raw.get_data(), fs0, 256.0)
    st = np.array([ZAN_MAP.get(str(s).strip(), -1) for s in ev.stage.values])
    return d, 256.0, ev.onset.values.astype(float), st


# ============================ UBM ============================
_PROC, _ENC = {}, {}


def processor(size):
    if size not in _PROC:
        import universal_brain as ub
        _PROC[size] = ub.load_processor(size, device="eeg")
    return _PROC[size]


def encoder(size, perm=False):
    import torch, universal_brain as ub
    torch.set_num_threads(int(os.environ.get("NTHREADS", "4")))
    if (size, False) not in _ENC:
        _ENC[(size, False)] = ub.load_encoder(size, device="eeg", progress=False).eval()
    if perm and (size, True) not in _ENC:
        e = copy.deepcopy(_ENC[(size, False)]); g = torch.Generator().manual_seed(PERM_SEED)
        with torch.no_grad():
            for p in e.parameters():
                flat = p.data.view(-1); p.data.copy_(flat[torch.randperm(flat.numel(), generator=g)].view_as(p))
        _ENC[(size, True)] = e.eval()
    return _ENC[(size, perm)]


def make_raw(x, fs, ch):
    import mne
    raw = mne.io.RawArray(np.asarray(x, np.float64), mne.create_info(list(ch), fs, "eeg"), verbose=False)
    raw.set_montage("standard_1005", verbose=False)
    return raw


def ubm_inputs(raw, starts, size, duration=8.0):
    """Whole recording -> processor (resample 200 Hz, notch, 0.1 Hz HP, robust scaling over the recording)."""
    out = processor(size)(raw, starts=[float(s) for s in starts], duration=duration)
    return out["x"].numpy().astype(np.float32), out["channel_positions"][0].numpy().astype(np.float32)


def embed(x, pos, size, perm=False, batch=32):
    """x (N,C,T) -> token mean (N,D) and per-channel token means (N,C*D). Tokens channel-major (C x 16)."""
    import torch
    enc = encoder(size, perm)
    tm, pc = [], []
    C = x.shape[1]
    with torch.no_grad():
        for i in range(0, len(x), batch):
            xb = torch.tensor(np.asarray(x[i:i + batch], np.float32))
            pb = torch.tensor(np.broadcast_to(pos, (len(xb),) + pos.shape).copy())
            y = enc(x=xb, channel_positions=pb).float()
            tm.append(y.mean(1).numpy())
            pc.append(y.reshape(len(xb), C, -1, y.shape[-1]).mean(2).reshape(len(xb), -1).numpy())
    return np.concatenate(tm), np.concatenate(pc)


# ============================ HAND: sleep (w3lib, EEG-only part) ============================
SBANDS = {"so": (0.5, 1.0), "delta": (1.0, 4.0), "theta": (4.0, 8.0), "alpha": (8.0, 12.0),
          "sigma": (12.0, 16.0), "beta": (16.0, 30.0)}
HFS = 100.0


def _epochs(x, fs, onsets, dur=30.0):
    n = int(round(dur * fs)); T = x.shape[-1]
    idx = [int(round(o * fs)) for o in onsets]
    out = np.zeros(x.shape[:-1] + (len(idx), n)); ok = np.zeros(len(idx), bool)
    for k, i in enumerate(idx):
        if i >= 0 and i + n <= T:
            out[..., k, :] = x[..., i:i + n]; ok[k] = True
    return np.moveaxis(out, -2, 0), ok


def spindle_counts(xe, thr, fs=HFS):
    w = int(0.3 * fs)
    env = np.sqrt(signal.convolve(xe ** 2, np.ones((1, w)) / w, mode="same"))
    above = env > thr; cnt = np.zeros(len(xe))
    for i in range(len(xe)):
        d = np.diff(np.concatenate([[0], above[i].astype(int), [0]]))
        s, e = np.where(d == 1)[0], np.where(d == -1)[0]
        L = (e - s) / fs; cnt[i] = ((L >= 0.5) & (L <= 2.0)).sum()
    return cnt


def slow_waves(xe, fs=HFS):
    cnt, amp = np.zeros(len(xe)), np.zeros(len(xe))
    for i, x in enumerate(xe):
        zc = np.where(np.diff(np.sign(x)) != 0)[0]; p2ps = []
        for a, b, c in zip(zc[:-2], zc[1:-1], zc[2:]):
            seg = x[a:b + 1]
            if seg.mean() < 0 and 0.3 <= (b - a) / fs <= 1.5:
                neg = seg.min(); pos = x[b:c + 1].max()
                if neg < -40 and pos - neg > 75:
                    p2ps.append(pos - neg)
        cnt[i] = len(p2ps); amp[i] = np.mean(p2ps) if p2ps else 0.0
    return cnt, amp


def spectral_block(xe, fs=HFS):
    f, p = signal.welch(xe, fs=fs, nperseg=int(4 * fs), axis=-1)
    df = f[1] - f[0]; tm = (f >= 0.5) & (f <= 30)
    tot = p[:, tm].sum(-1) * df + 1e-12
    out, bp = {}, {}
    for b, (lo, hi) in SBANDS.items():
        m = (f >= lo) & (f < hi)
        bp[b] = p[:, m].sum(-1) * df + 1e-12
        out[f"logpow_{b}"] = np.log(bp[b]); out[f"rel_{b}"] = np.log(bp[b] / tot)
    out["logpow_total"] = np.log(tot)
    out["r_delta_theta"] = np.log(bp["delta"] / bp["theta"])
    out["r_theta_alpha"] = np.log(bp["theta"] / bp["alpha"])
    out["r_delta_sigma"] = np.log(bp["delta"] / bp["sigma"])
    out["r_slow_fast"] = np.log((bp["delta"] + bp["theta"]) / (bp["alpha"] + bp["beta"]))
    out["r_alpha_theta_sigma"] = np.log(bp["alpha"] / (bp["theta"] + bp["sigma"]))
    pn = p[:, tm] / (p[:, tm].sum(-1, keepdims=True) + 1e-20); cum = np.cumsum(pn, -1); ft = f[tm]
    for q in (50, 90, 95):
        out[f"sef{q}"] = ft[np.minimum((cum < q / 100).sum(-1), len(ft) - 1)]
    out["spec_ent"] = -(pn * np.log(pn + 1e-20)).sum(-1) / np.log(pn.shape[-1])
    return out


def hjorth(xe):
    d1, d2 = np.diff(xe, axis=-1), np.diff(xe, n=2, axis=-1)
    v0, v1, v2 = xe.var(-1) + 1e-12, d1.var(-1) + 1e-12, d2.var(-1) + 1e-12
    mob = np.sqrt(v1 / v0)
    return {"hj_act": np.log(v0), "hj_mob": mob, "hj_comp": np.sqrt(v2 / v1) / mob,
            "log_linelen": np.log(np.abs(d1).mean(-1) + 1e-12), "skew": stats.skew(xe, axis=-1),
            "kurt": stats.kurtosis(xe, axis=-1)}


def hand_sleep(eeg_v, fs, onsets):
    """w3lib expert sleep HAND, EEG channels only (no EOG/EMG, so HAND sees the same input as UBM).
    0.3-35 Hz, 100 Hz, uV; spindle threshold = 2.5 x whole-night median sigma RMS (label-free)."""
    eeg = bandpass(eeg_v * 1e6, fs, 0.3, 35.0)
    eeg = resample_to(eeg, fs, HFS)
    E, ok = _epochs(eeg, HFS, onsets)
    sig_all = bandpass(eeg, HFS, 11.0, 16.0); swa_all = bandpass(eeg, HFS, 0.3, 2.0, order=2)
    S_sig, _ = _epochs(sig_all, HFS, onsets); S_swa, _ = _epochs(swa_all, HFS, onsets)
    feats, names = [], []
    w = int(0.3 * HFS)
    for c, ch in enumerate(SLEEP_EEG):
        xe = E[:, c]
        blk = spectral_block(xe); blk.update(hjorth(xe))
        env_all = np.sqrt(signal.convolve(sig_all[c] ** 2, np.ones(w) / w, mode="same"))
        blk["spindle_n"] = spindle_counts(S_sig[:, c], 2.5 * np.median(env_all))
        blk["sw_n"], blk["sw_p2p"] = slow_waves(S_swa[:, c])
        for k, v in blk.items():
            feats.append(v); names.append(f"{ch}_{k}")
    return np.nan_to_num(np.stack(feats, 1)).astype(np.float32), names, ok


# ============================ HAND: general (W4 / CHECK home-turf) ============================
FS = 200.0
HOMOLOGOUS = [("F3", "F4"), ("C3", "C4"), ("P3", "P4"), ("O1", "O2"), ("F7", "F8"), ("T7", "T8"),
              ("P7", "P8"), ("FC3", "FC4"), ("CP3", "CP4")]
BANDS = {"delta": (1, 4), "theta": (4, 8), "alpha": (8, 13), "sigma": (11, 16), "beta": (13, 30), "gamma": (30, 45)}
COH_BANDS = ["delta", "theta", "alpha", "beta", "gamma"]


def hand_signal(raw):
    r = raw.copy().load_data()
    r.filter(0.5, None, verbose=False)
    if r.info["sfreq"] > 125:
        r.notch_filter([50.0, 60.0], verbose=False)
    r.resample(FS, verbose=False)
    return r.get_data() * 1e6


def cut(sig, starts, duration, fs=FS):
    n = int(round(duration * fs)); idx = [int(round(s * fs)) for s in starts]
    return np.stack([sig[:, i:i + n] for i in idx])


def per_channel(x):
    x = np.asarray(x, np.float64); N, C, T = x.shape
    nper = min(int(2 * FS), T)
    f, p = signal.welch(x, fs=FS, nperseg=nper, axis=-1); df = f[1] - f[0]
    tot_m = (f >= 1) & (f <= 45); tot = p[..., tot_m].sum(-1) * df + 1e-20
    feats = []
    for lo, hi in BANDS.values():
        m = (f >= lo) & (f < hi); feats.append(np.log(p[..., m].sum(-1) * df + 1e-20))
    for lo, hi in BANDS.values():
        m = (f >= lo) & (f < hi); feats.append(np.log(p[..., m].sum(-1) * df / tot + 1e-12))
    m = (f >= 2) & (f <= 40)
    lf, lp = np.log10(f[m]), np.log10(p[..., m] + 1e-20)
    A = np.vstack([lf, np.ones_like(lf)]).T
    coef = np.linalg.lstsq(A, lp.reshape(-1, m.sum()).T, rcond=None)[0]
    feats += [coef[0].reshape(N, C), coef[1].reshape(N, C)]
    d1, d2 = np.diff(x, axis=-1), np.diff(x, n=2, axis=-1)
    v0, v1, v2 = x.var(-1) + 1e-20, d1.var(-1) + 1e-20, d2.var(-1) + 1e-20
    mob = np.sqrt(v1 / v0)
    feats += [np.log(v0), mob, np.sqrt(v2 / v1) / mob, np.log(np.abs(d1).mean(-1) + 1e-12)]
    pn = p[..., tot_m] / (p[..., tot_m].sum(-1, keepdims=True) + 1e-20)
    feats.append(-(pn * np.log(pn + 1e-20)).sum(-1) / np.log(pn.shape[-1]))
    fsel = f[tot_m]; cum = np.cumsum(pn, -1)
    feats.append(fsel[np.minimum((cum < 0.9).sum(-1), len(fsel) - 1)])
    am = (f >= 7) & (f <= 14)
    feats.append((p[..., am] * f[am]).sum(-1) / (p[..., am].sum(-1) + 1e-20))
    feats += [stats.skew(x, axis=-1), stats.kurtosis(x, axis=-1)]
    return np.nan_to_num(np.stack(feats, -1)).astype(np.float32)


def _csd_all(x, nper):
    step = nper // 2; win = signal.get_window("hann", nper)
    N, C, T = x.shape; acc, n = None, 0
    for s0 in range(0, T - nper + 1, step):
        s = signal.detrend(x[..., s0:s0 + nper], axis=-1) * win
        F = np.fft.rfft(s, axis=-1)
        cs = np.einsum("nif,njf->nijf", F, np.conj(F))
        acc = cs if acc is None else acc + cs; n += 1
    return np.fft.rfftfreq(nper, 1 / FS), acc / max(n, 1)


def coherence(x, ch_names):
    x = np.asarray(x, np.float64); N, C, T = x.shape
    nper = max(min(int(2 * FS), T // 2 if T >= 2 * FS else T), int(FS // 2))
    f, S = _csd_all(x, nper)
    idx = {c: i for i, c in enumerate(ch_names)}; iu = np.triu_indices(C, 1)
    out = []
    for b in COH_BANDS:
        lo, hi = BANDS[b]; m = (f >= lo) & (f < hi)
        Sb = S[..., m].mean(-1)
        P = np.real(np.einsum("nii->ni", Sb))
        coh = np.abs(Sb) ** 2 / (P[:, :, None] * P[:, None, :] + 1e-30)
        out.append(coh[:, iu[0], iu[1]].mean(-1))
        for a, c in HOMOLOGOUS:
            if a in idx and c in idx:
                out.append(coh[:, idx[a], idx[c]])
    return np.stack(out, -1).astype(np.float32)


def hand_general(x, ch_names):
    pc = per_channel(x)
    return np.concatenate([pc.reshape(len(x), -1), coherence(x, ch_names)], 1)


# ============================ AMP twin (boring: overall amplitude + line noise) ============================
def amp_twin(x_uv, fs):
    """x_uv (N,C,T) high-passed (>=0.5 Hz) signal in uV BEFORE any notch. Per channel: log RMS,
    log line-noise power (49-51 + 59-61 Hz) relative to 1-45 Hz power (0 if fs too low)."""
    x = np.asarray(x_uv, np.float64)
    rms = np.log(np.sqrt((x ** 2).mean(-1)) + 1e-6)
    if fs > 125:
        f, p = signal.welch(x, fs=fs, nperseg=min(int(2 * fs), x.shape[-1]), axis=-1)
        line = p[..., ((f >= 49) & (f <= 51)) | ((f >= 59) & (f <= 61))].sum(-1)
        base = p[..., (f >= 1) & (f <= 45)].sum(-1) + 1e-20
        ln = np.log(line / base + 1e-12)
    else:
        ln = np.zeros_like(rms)
    return np.concatenate([rms, ln], 1).astype(np.float32)


# ============================ retrieval ============================
def unit_z(X, units):
    """z-score every feature within each unit (recording / subject-session), using ALL its windows, no labels."""
    Z = np.empty_like(X, dtype=np.float64)
    for u in np.unique(units):
        m = units == u
        mu = X[m].mean(0); sd = X[m].std(0) + 1e-6
        Z[m] = (X[m] - mu) / sd
    return Z


def global_std(X):
    X = np.asarray(X, np.float64)
    return (X - X.mean(0)) / (X.std(0) + 1e-8)


def pca_whiten(X, k=32):
    X = np.asarray(X, np.float64); X = X - X.mean(0)
    U, S, Vt = np.linalg.svd(X, full_matrices=False)
    k = min(k, len(S))
    return (X @ Vt[:k].T) / (S[:k] / np.sqrt(len(X) - 1) + 1e-8)


def l2n(X):
    return X / (np.linalg.norm(X, axis=1, keepdims=True) + 1e-12)


def knn_other_subject(X, subj, kmax=20, csls_k=0, block=2048):
    """Cosine kNN; candidates from other subjects only. Returns (N,kmax) neighbour indices.
    csls_k>0: CSLS rescoring 2cos(q,x) - r(x), r(x) = mean cos of x to its csls_k nearest other-subject items."""
    Xn = l2n(np.asarray(X, np.float32)); N = len(Xn)
    subj = np.asarray(subj)
    r = None
    if csls_k:
        r = np.zeros(N, np.float32)
        for i in range(0, N, block):
            S = Xn[i:i + block] @ Xn.T
            S[subj[i:i + block, None] == subj[None, :]] = -np.inf
            r[i:i + block] = np.sort(S, 1)[:, -csls_k:].mean(1)
    out = np.zeros((N, kmax), np.int64)
    for i in range(0, N, block):
        S = Xn[i:i + block] @ Xn.T
        if r is not None:
            S = 2 * S - r[None, :]
        S[subj[i:i + block, None] == subj[None, :]] = -np.inf
        part = np.argpartition(-S, kmax, axis=1)[:, :kmax]
        o = np.take_along_axis(S, part, 1).argsort(1)[:, ::-1]
        out[i:i + block] = np.take_along_axis(part, o, 1)
    return out


def ranks_ap(X, y, subj, block=1024):
    """Per-query average precision over the full other-subject ranking (relevance = same label)."""
    Xn = l2n(np.asarray(X, np.float32)); N = len(Xn); y = np.asarray(y); subj = np.asarray(subj)
    ap = np.zeros(N)
    for i in range(0, N, block):
        S = Xn[i:i + block] @ Xn.T
        S[subj[i:i + block, None] == subj[None, :]] = -np.inf
        order = np.argsort(-S, 1)
        for j in range(len(S)):
            q = i + j
            o = order[j]; o = o[subj[o] != subj[q]]
            rel = (y[o] == y[q]).astype(np.float64)
            if rel.sum() == 0:
                ap[q] = 0; continue
            cs = np.cumsum(rel)
            ap[q] = (cs[rel > 0] / (np.nonzero(rel)[0] + 1)).mean()
    return ap


def per_query_prec(nb, y, k):
    return (y[nb[:, :k]] == y[:, None]).mean(1)


def macro(v, y, classes=None):
    classes = np.unique(y) if classes is None else classes
    return float(np.mean([v[y == c].mean() for c in classes]))


def macro_by_subject_boot(v, y, subj, n_boot=2000, seed=0):
    """Bootstrap over query subjects: returns array of macro means."""
    rng = np.random.default_rng(seed); us = np.unique(subj)
    idx_by = {u: np.nonzero(subj == u)[0] for u in us}
    classes = np.unique(y); out = np.zeros(n_boot)
    for b in range(n_boot):
        pick = np.concatenate([idx_by[u] for u in rng.choice(us, len(us))])
        yy, vv = y[pick], v[pick]
        out[b] = np.mean([vv[yy == c].mean() for c in classes if (yy == c).any()])
    return out


def hubness_skew(nb, k=5):
    occ = np.bincount(nb[:, :k].ravel(), minlength=len(nb))
    return float(stats.skew(occ))
