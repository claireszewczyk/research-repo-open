"""Shared machinery for W4 label efficiency. HAND / loaders copied from CHECK home-turf lib.py (unchanged
feature definitions); encoders small+base and PERM (seed 7, round-1 recipe) from CHECK readout ubmtok.py."""
import copy, logging, os, warnings
import numpy as np
from scipy import signal, stats
warnings.filterwarnings("ignore")
logging.getLogger("neuralset").setLevel(logging.ERROR)
os.environ.setdefault("LOGURU_LEVEL", "ERROR")

DATA = "DATA_DIR/data"
WORK = os.environ.get("W4_WORK", f"{DATA}/work_w4")
FS = 200.0
PERM_SEED = 7
os.makedirs(WORK, exist_ok=True)

TEN20 = ["Fp1", "Fp2", "F7", "F3", "Fz", "F4", "F8", "T7", "C3", "Cz", "C4", "T8",
         "P7", "P3", "Pz", "P4", "P8", "O1", "O2"]
MI_CH = ["FC5", "FC3", "FC1", "FCz", "FC2", "FC4", "FC6", "C5", "C3", "C1", "Cz", "C2", "C4", "C6",
         "CP5", "CP3", "CP1", "CPz", "CP2", "CP4", "CP6"]
SLEEP_CH = ["F3", "F4", "C3", "C4", "O1", "O2"]
HOMOLOGOUS = [("F3", "F4"), ("C3", "C4"), ("P3", "P4"), ("O1", "O2"), ("F7", "F8"), ("T7", "T8"),
              ("P7", "P8"), ("FC3", "FC4"), ("CP3", "CP4")]
BANDS = {"delta": (1, 4), "theta": (4, 8), "alpha": (8, 13), "sigma": (11, 16), "beta": (13, 30), "gamma": (30, 45)}
COH_BANDS = ["delta", "theta", "alpha", "beta", "gamma"]

_PROC, _ENC = {}, {}


# ---------------- UBM ----------------
def processor(size="small"):
    if size not in _PROC:
        import universal_brain as ub
        _PROC[size] = ub.load_processor(size, device="eeg")
    return _PROC[size]


def encoder(size="small", perm=None):
    import torch, universal_brain as ub
    torch.set_num_threads(int(os.environ.get("NTHREADS", "4")))
    if (size, None) not in _ENC:
        _ENC[(size, None)] = ub.load_encoder(size, device="eeg", progress=False).eval()
    if (size, perm) not in _ENC:
        e = copy.deepcopy(_ENC[(size, None)]); g = torch.Generator().manual_seed(perm)
        with torch.no_grad():  # PERM: every parameter tensor's entries randomly permuted (round 1 recipe)
            for p in e.parameters():
                flat = p.data.view(-1); p.data.copy_(flat[torch.randperm(flat.numel(), generator=g)].view_as(p))
        _ENC[(size, perm)] = e.eval()
    return _ENC[(size, perm)]


def ubm_inputs(raw, starts, duration, size="small"):
    out = processor(size)(raw, starts=[float(s) for s in starts], duration=duration)
    return out["x"].numpy().astype(np.float32), out["channel_positions"][0].numpy().astype(np.float32)


def embed(x, pos, size="small", perm=None, batch=32):
    """x (N, C, T) processor windows, pos (C, 3) -> (N, D) mean over all tokens."""
    import torch
    enc = encoder(size, perm)
    out = []
    with torch.no_grad():
        for i in range(0, len(x), batch):
            xb = torch.tensor(np.asarray(x[i:i + batch], np.float32))
            pb = torch.tensor(np.broadcast_to(pos, (len(xb),) + pos.shape).copy())
            out.append(enc(x=xb, channel_positions=pb).mean(1).float().numpy())
    return np.concatenate(out)


# ---------------- HAND (unchanged from CHECK home-turf) ----------------
def hand_signal(raw):
    r = raw.copy().load_data()
    r.filter(0.5, None, verbose=False)
    r.notch_filter([50.0, 60.0], verbose=False) if r.info["sfreq"] > 125 else None
    r.resample(FS, verbose=False)
    return r.get_data() * 1e6


def cut(sig, starts, duration):
    n = int(round(duration * FS))
    idx = [int(round(s * FS)) for s in starts]
    return np.stack([sig[:, i:i + n] for i in idx])


PER_CH = ([f"logpow_{b}" for b in BANDS] + [f"rel_{b}" for b in BANDS]
          + ["slope", "offset", "hj_act", "hj_mob", "hj_comp", "log_linelen", "spec_ent", "sef90", "paf",
             "skew", "kurt"])


def per_channel(x):
    x = np.asarray(x, np.float64)
    N, C, T = x.shape
    nper = min(int(2 * FS), T)
    f, p = signal.welch(x, fs=FS, nperseg=nper, axis=-1)
    df = f[1] - f[0]
    tot_m = (f >= 1) & (f <= 45)
    tot = p[..., tot_m].sum(-1) * df + 1e-20
    feats = []
    for lo, hi in BANDS.values():
        m = (f >= lo) & (f < hi)
        feats.append(np.log(p[..., m].sum(-1) * df + 1e-20))
    for lo, hi in BANDS.values():
        m = (f >= lo) & (f < hi)
        feats.append(np.log(p[..., m].sum(-1) * df / tot + 1e-12))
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
    fsel = f[tot_m]
    cum = np.cumsum(pn, -1)
    feats.append(fsel[np.minimum((cum < 0.9).sum(-1), len(fsel) - 1)])
    am = (f >= 7) & (f <= 14)
    feats.append((p[..., am] * f[am]).sum(-1) / (p[..., am].sum(-1) + 1e-20))
    feats += [stats.skew(x, axis=-1), stats.kurtosis(x, axis=-1)]
    return np.nan_to_num(np.stack(feats, -1)).astype(np.float32)


def _csd_all(x, nper):
    step = nper // 2
    win = signal.get_window("hann", nper)
    N, C, T = x.shape
    acc, n = None, 0
    for s0 in range(0, T - nper + 1, step):
        s = signal.detrend(x[..., s0:s0 + nper], axis=-1) * win
        F = np.fft.rfft(s, axis=-1)
        cs = np.einsum("nif,njf->nijf", F, np.conj(F))
        acc = cs if acc is None else acc + cs; n += 1
    return np.fft.rfftfreq(nper, 1 / FS), acc / max(n, 1)


def coherence(x, ch_names):
    x = np.asarray(x, np.float64)
    N, C, T = x.shape
    nper = min(int(2 * FS), T // 2 if T >= 2 * FS else T)
    nper = max(nper, int(FS // 2))
    f, S = _csd_all(x, nper)
    idx = {c: i for i, c in enumerate(ch_names)}
    out, names = [], []
    iu = np.triu_indices(C, 1)
    for b in COH_BANDS:
        lo, hi = BANDS[b]
        m = (f >= lo) & (f < hi)
        Sb = S[..., m].mean(-1)
        P = np.real(np.einsum("nii->ni", Sb))
        coh = np.abs(Sb) ** 2 / (P[:, :, None] * P[:, None, :] + 1e-30)
        out.append(coh[:, iu[0], iu[1]].mean(-1)); names.append(f"coh_all_{b}")
        for a, c in HOMOLOGOUS:
            if a in idx and c in idx:
                out.append(coh[:, idx[a], idx[c]]); names.append(f"coh_{a}{c}_{b}")
    return np.stack(out, -1).astype(np.float32), names


def hand_general(x, ch_names):
    pc = per_channel(x)
    coh, cn = coherence(x, ch_names)
    names = [f"{c}_{n}" for c in ch_names for n in PER_CH] + cn
    return np.concatenate([pc.reshape(len(x), -1), coh], 1), names


def atomic_savez(path, **kw):
    tmp = path + ".tmp.npz"
    np.savez(tmp, **kw)
    os.replace(tmp, path)
