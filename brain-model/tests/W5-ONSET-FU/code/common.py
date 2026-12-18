"""W4 sleep onset base: shared helpers (HAND sleep features, UBM tokens, PERM, IO).
HAND per-channel block and coherence are copied from CHECK home-turf scorecard lib.py;
encoder/PERM/token code follows CHECK readout ubmtok.py (PERM seed 7 as round 1)."""
import copy, os, logging, warnings
import numpy as np
from scipy import signal, stats
warnings.filterwarnings("ignore")
logging.getLogger("neuralset").setLevel(logging.ERROR)
os.environ.setdefault("LOGURU_LEVEL", "ERROR")

ROOT = "DATA_DIR/w5f"
CACHE = f"{ROOT}/cache"
FS = 200.0
EPOCH = 30.0
BANDS = {"delta": (1, 4), "theta": (4, 8), "alpha": (8, 13), "sigma": (11, 16), "beta": (13, 30), "gamma": (30, 45)}
COH_BANDS = ["delta", "theta", "alpha", "beta", "gamma"]
HOMOLOGOUS = [("F3", "F4"), ("C3", "C4"), ("O1", "O2"), ("Fp1", "Fp2")]
STAGES = ["W", "N1", "N2", "N3", "R"]
PERM_SEED = 7

# ---------------- IO ----------------
def atomic_savez(path, **kw):
    tmp = path + ".tmp.npz"; np.savez(tmp, **kw); os.replace(tmp, path)

def atomic_json(path, obj):
    import json
    tmp = path + ".tmp"; json.dump(obj, open(tmp, "w"), indent=1, default=float); os.replace(tmp, path)

# ---------------- UBM ----------------
_ENC, _PROC = {}, {}
def processor():
    if "p" not in _PROC:
        import universal_brain as ub
        _PROC["p"] = ub.load_processor("small", device="eeg")
    return _PROC["p"]

def encoder(size="base", perm=None):
    import torch, universal_brain as ub
    torch.set_num_threads(int(os.environ.get("UBM_THREADS", "4")))
    if (size, None) not in _ENC:
        _ENC[(size, None)] = ub.load_encoder(size, device="eeg", progress=False).eval()
    if (size, perm) not in _ENC:
        e = copy.deepcopy(_ENC[(size, None)]); g = torch.Generator().manual_seed(perm)
        with torch.no_grad():  # PERM: every parameter tensor's entries permuted (round 1 control)
            for p in e.parameters():
                flat = p.data.view(-1); p.data.copy_(flat[torch.randperm(flat.numel(), generator=g)].view_as(p))
        _ENC[(size, perm)] = e.eval()
    return _ENC[(size, perm)]

def ubm_inputs(raw, starts):
    """Official processor on one whole recording (scaling over the whole night, label-free)."""
    out = processor()(raw, starts=[float(s) for s in starts], duration=EPOCH)
    return out["x"].numpy().astype(np.float32), out["channel_positions"][0].numpy().astype(np.float32)

def ubm_tokens(x, pos, size, perm=None, batch=16, nseg=6):
    """x (N,C,T) -> mean over all tokens (N,D) and compact tokens (N, C*nseg, D) fp16
    (each channel's 60 half-second tokens averaged in nseg 5-s groups; used by attention pooling)."""
    import torch
    enc = encoder(size, perm); N, C = x.shape[:2]
    means, comp = [], []
    with torch.no_grad():
        for i in range(0, N, batch):
            xb = torch.as_tensor(x[i:i + batch]); pb = torch.as_tensor(np.broadcast_to(pos, (len(xb),) + pos.shape).copy())
            t = enc(x=xb, channel_positions=pb).float()  # (n, C*P, D), channel-major
            means.append(t.mean(1).numpy())
            n, T, D = t.shape; P = T // C
            comp.append(t.reshape(n, C, nseg, P // nseg, D).mean(3).reshape(n, C * nseg, D).numpy().astype(np.float16))
    return np.concatenate(means), np.concatenate(comp)

# ---------------- HAND ----------------
PER_CH = ([f"logpow_{b}" for b in BANDS] + [f"rel_{b}" for b in BANDS]
          + ["slope", "offset", "hj_act", "hj_mob", "hj_comp", "log_linelen", "spec_ent", "sef90", "paf", "skew", "kurt"])

def per_channel(x):
    """(N,C,T) uV at 200 Hz -> (N,C,23). Same as home-turf lib.per_channel."""
    x = np.asarray(x, np.float64); N, C, T = x.shape
    f, p = signal.welch(x, fs=FS, nperseg=int(2 * FS), axis=-1); df = f[1] - f[0]
    tot_m = (f >= 1) & (f <= 45); tot = p[..., tot_m].sum(-1) * df + 1e-20
    feats = []
    for lo, hi in BANDS.values():
        m = (f >= lo) & (f < hi); feats.append(np.log(p[..., m].sum(-1) * df + 1e-20))
    for lo, hi in BANDS.values():
        m = (f >= lo) & (f < hi); feats.append(np.log(p[..., m].sum(-1) * df / tot + 1e-12))
    m = (f >= 2) & (f <= 40); lf, lp = np.log10(f[m]), np.log10(p[..., m] + 1e-20)
    A = np.vstack([lf, np.ones_like(lf)]).T
    coef = np.linalg.lstsq(A, lp.reshape(-1, m.sum()).T, rcond=None)[0]
    feats += [coef[0].reshape(N, C), coef[1].reshape(N, C)]
    d1, d2 = np.diff(x, axis=-1), np.diff(x, n=2, axis=-1)
    v0, v1, v2 = x.var(-1) + 1e-20, d1.var(-1) + 1e-20, d2.var(-1) + 1e-20; mob = np.sqrt(v1 / v0)
    feats += [np.log(v0), mob, np.sqrt(v2 / v1) / mob, np.log(np.abs(d1).mean(-1) + 1e-12)]
    pn = p[..., tot_m] / (p[..., tot_m].sum(-1, keepdims=True) + 1e-20)
    feats.append(-(pn * np.log(pn + 1e-20)).sum(-1) / np.log(pn.shape[-1]))
    fsel = f[tot_m]; cum = np.cumsum(pn, -1)
    feats.append(fsel[np.minimum((cum < 0.9).sum(-1), len(fsel) - 1)])
    am = (f >= 7) & (f <= 14)
    feats.append((p[..., am] * f[am]).sum(-1) / (p[..., am].sum(-1) + 1e-20))
    feats += [stats.skew(x, axis=-1), stats.kurtosis(x, axis=-1)]
    return np.nan_to_num(np.stack(feats, -1)).astype(np.float32)

def coherence(x, names):
    x = np.asarray(x, np.float64); N, C, T = x.shape; nper = int(2 * FS); step = nper // 2
    win = signal.get_window("hann", nper); acc = None; ns = 0
    for s in range(0, T - nper + 1, step):
        F = np.fft.rfft(signal.detrend(x[..., s:s + nper], axis=-1) * win, axis=-1)
        cs = np.einsum("nif,njf->nijf", F, np.conj(F)); acc = cs if acc is None else acc + cs; ns += 1
    S = acc / ns; f = np.fft.rfftfreq(nper, 1 / FS); idx = {c: i for i, c in enumerate(names)}
    iu = np.triu_indices(C, 1); out, on = [], []
    for b in COH_BANDS:
        lo, hi = BANDS[b]; m = (f >= lo) & (f < hi); Sb = S[..., m].mean(-1)
        P = np.real(np.einsum("nii->ni", Sb)); coh = np.abs(Sb) ** 2 / (P[:, :, None] * P[:, None, :] + 1e-30)
        out.append(coh[:, iu[0], iu[1]].mean(-1)); on.append(f"coh_all_{b}")
        for a, c in HOMOLOGOUS:
            if a in idx and c in idx:
                out.append(coh[:, idx[a], idx[c]]); on.append(f"coh_{a}{c}_{b}")
    return np.stack(out, -1).astype(np.float32), on

def _bp(x, lo, hi, fs=FS, order=4):
    b, a = signal.butter(order, [lo, hi], btype="band", fs=fs); return signal.filtfilt(b, a, x, axis=-1)

def _logbp(f, p, lo, hi):
    m = (f >= lo) & (f < hi); return np.log(p[..., m].sum(-1) * (f[1] - f[0]) + 1e-20)

def sleep_block(eeg, names, eog, emg, occ, cen):
    """Expert N1 features. eeg (N,C,T) 0.5 Hz HP uV; eog (N,2,T) 0.1 Hz HP uV; emg (N,T) 10 Hz HP uV.
    occ/cen: lists of occipital / central channel names."""
    N = len(eeg); F, nm = [], []
    idx = {c: i for i, c in enumerate(names)}
    f, p = signal.welch(eeg, fs=FS, nperseg=int(2 * FS), axis=-1)
    o = p[:, [idx[c] for c in occ]].mean(1); c_ = p[:, [idx[c] for c in cen]].mean(1)
    d, t, a, s, b = (_logbp(f, o, *BANDS[k]) for k in ("delta", "theta", "alpha", "sigma", "beta"))
    F += [a, a - t, a - np.logaddexp(d, t), a - _logbp(f, o, 1, 45)]; nm += ["occ_alpha", "occ_alpha_theta", "occ_alpha_slow", "occ_alpha_rel"]
    # alpha attenuation within the epoch: alpha in last vs first 10 s, and min over 5-s pieces
    xo = eeg[:, [idx[c] for c in occ]].mean(1); seg = xo.reshape(N, 6, -1)
    fs_, ps_ = signal.welch(seg, fs=FS, nperseg=int(FS * 2), axis=-1); asg = _logbp(fs_, ps_, 8, 13)
    F += [asg[:, 4:].mean(1) - asg[:, :2].mean(1), asg.min(1), asg.max(1) - asg.min(1)]; nm += ["alpha_trend", "alpha_min5s", "alpha_range5s"]
    ct, ca, cd = _logbp(f, c_, 4, 8), _logbp(f, c_, 8, 13), _logbp(f, c_, 1, 4)
    F += [ct, ct - ca, ct - _logbp(f, c_, 1, 45)]; nm += ["cen_theta", "cen_theta_alpha", "cen_theta_rel"]
    # vertex-wave proxies on central channels: 0.5-6 Hz sharp negative transients
    xc = _bp(eeg[:, [idx[c] for c in cen]].mean(1), 0.5, 6.0)
    pp1 = np.stack([xc[:, i:i + int(FS)].max(-1) - xc[:, i:i + int(FS)].min(-1) for i in range(0, xc.shape[1] - int(FS) + 1, int(FS // 2))], 1)
    sd = np.median(np.abs(xc), 1, keepdims=True) / 0.6745 + 1e-9
    F += [np.log(pp1.max(1) + 1e-6), np.log(np.percentile(pp1, 90, 1) + 1e-6), np.log(-xc.min(1) + 1e-6),
          (xc < -4 * sd).mean(1), stats.kurtosis(xc, axis=-1)]
    nm += ["vx_pp1s_max", "vx_pp1s_p90", "vx_negpeak", "vx_frac_neg4sd", "vx_kurt"]
    # spectral edge on central
    pn = c_[:, (f >= 1) & (f <= 45)]; pn = pn / pn.sum(1, keepdims=True); fsel = f[(f >= 1) & (f <= 45)]; cum = np.cumsum(pn, 1)
    for q in (0.5, 0.95):
        F.append(fsel[np.minimum((cum < q).sum(1), len(fsel) - 1)]); nm.append(f"cen_sef{int(q*100)}")
    # EOG: slow eye movements (0.1-0.6 Hz, out of phase between E1-M2 and E2-M2), rapid EMs, blinks
    fe, pe = signal.welch(eog, fs=FS, nperseg=int(FS * 10), axis=-1)
    for lo, hi, k in ((0.1, 0.6, "sem"), (0.6, 2, "lo"), (2, 5, "rem"), (5, 15, "hi")):
        v = _logbp(fe, pe, lo, hi); F += [v[:, 0], v[:, 1]]; nm += [f"eog1_{k}", f"eog2_{k}"]
    dif = eog[:, 0] - eog[:, 1]; fd, pd_ = signal.welch(dif, fs=FS, nperseg=int(FS * 10), axis=-1)
    F += [_logbp(fd, pd_, 0.1, 0.6), _logbp(fd, pd_, 0.6, 5)]; nm += ["eogdiff_sem", "eogdiff_fast"]
    for lo, hi, k in ((0.1, 0.6, "sem"), (1, 5, "fast")):
        e = _bp(eog, lo, hi, order=2); e = e - e.mean(-1, keepdims=True)
        F.append((e[:, 0] * e[:, 1]).sum(-1) / (np.sqrt((e[:, 0] ** 2).sum(-1) * (e[:, 1] ** 2).sum(-1)) + 1e-9)); nm.append(f"eog_corr_{k}")
    vel = np.abs(np.diff(_bp(dif, 0.3, 8, order=2), axis=-1)) * FS
    F += [np.log(vel.mean(-1) + 1e-6), (vel > 5 * np.median(vel, 1, keepdims=True)).mean(-1)]; nm += ["eog_vel", "eog_fastfrac"]
    # EMG: power, relaxation (low percentiles over 1-s pieces)
    pw = np.log((emg.reshape(N, 30, -1) ** 2).mean(-1) + 1e-6)
    F += [np.log((emg ** 2).mean(-1) + 1e-6), np.percentile(pw, 10, 1), np.median(pw, 1), pw.max(1) - np.median(pw, 1)]
    nm += ["emg_logpow", "emg_p10", "emg_med", "emg_burst"]
    return np.nan_to_num(np.stack(F, 1)).astype(np.float32), nm

def hand_all(eeg, names, eog, emg, occ, cen):
    pc = per_channel(eeg); coh, cn = coherence(eeg, names); sb, sn = sleep_block(eeg, names, eog, emg, occ, cen)
    X = np.concatenate([pc.reshape(len(eeg), -1), coh, sb], 1)
    return X, [f"{c}_{n}" for c in names for n in PER_CH] + cn + sn

def rich_blocks(eeg, names, eog, emg):
    """K3 peripheral block and K4 alpha block (prereg). Returns (periph, periph_names, alpha, alpha_names)."""
    N = len(eeg)
    fe, pe = signal.welch(eog, fs=FS, nperseg=int(FS * 10), axis=-1)  # 0.1 Hz resolution
    dif = eog[:, 0] - eog[:, 1]; fd, pdf = signal.welch(dif, fs=FS, nperseg=int(FS * 10), axis=-1)
    P, pn = [], []
    edges = np.arange(0.1, 15.01, 0.5)
    for lo, hi in zip(edges[:-1], edges[1:]):
        v = _logbp(fe, pe, lo, hi); P += [v[:, 0], v[:, 1], _logbp(fd, pdf, lo, hi)]; pn += [f"eog1_{lo:.1f}", f"eog2_{lo:.1f}", f"eogd_{lo:.1f}"]
    fm, pm = signal.welch(emg, fs=FS, nperseg=int(FS * 2), axis=-1)
    for lo in range(10, 100, 10):
        P.append(_logbp(fm, pm, lo, lo + 10)); pn.append(f"emg_{lo}")
    pw = np.log((emg.reshape(N, 30, -1) ** 2).mean(-1) + 1e-6)
    for q in (10, 25, 50, 75, 90):
        P.append(np.percentile(pw, q, 1)); pn.append(f"emg_p{q}")
    f, p = signal.welch(eeg, fs=FS, nperseg=int(FS * 4), axis=-1)  # 0.25 Hz resolution
    A, an = [], []
    for ci, c in enumerate(names):
        for lo in np.arange(7.0, 14.0, 0.5):
            A.append(_logbp(f, p[:, ci], lo, lo + 0.5)); an.append(f"{c}_a{lo:.1f}")
        al, th, de = _logbp(f, p[:, ci], 8, 13), _logbp(f, p[:, ci], 4, 8), _logbp(f, p[:, ci], 1, 4)
        A += [al - th, al - de]; an += [f"{c}_a_t", f"{c}_a_d"]
    occ = [i for i, c in enumerate(names) if c.startswith("O")]; fr = [i for i, c in enumerate(names) if c.startswith("F")]
    A.append(_logbp(f, p[:, occ].mean(1), 8, 13) - _logbp(f, p[:, fr].mean(1), 8, 13)); an.append("occ_minus_front_alpha")
    return (np.nan_to_num(np.stack(P, 1)).astype(np.float32), pn, np.nan_to_num(np.stack(A, 1)).astype(np.float32), an)
