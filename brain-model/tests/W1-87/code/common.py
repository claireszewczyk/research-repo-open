"""Shared pieces for idea #87: harmonisation, windows, HAND features, UBM/PERM embedding.
Everything here is defined in docs/preregistration.md."""
import os, json, tempfile
import numpy as np
import mne

CHANNELS = "Fp1 Fp2 F3 F4 F7 F8 Fz C3 C4 T7 T8 P3 P4 P7 P8 Pz O1 O2".split()
RENAME = {"T3": "T7", "T4": "T8", "T5": "P7", "T6": "P8", "FZ": "Fz", "CZ": "Cz", "PZ": "Pz",
          "FP1": "Fp1", "FP2": "Fp2"}
SFREQ = 200.0
WIN = 8.0
MAXWIN = 30
CLAMP = 20.0
MINDUR = 40.0
BANDS = {"delta": (1, 4), "theta": (4, 8), "alpha": (8, 13), "beta": (13, 20), "high": (20, 30)}
HAND_NAMES = ["rel_delta", "rel_theta", "rel_alpha", "rel_beta", "rel_high", "slope",
              "alpha_peak", "hjorth_mob", "hjorth_comp", "line_length", "occ_rel_alpha",
              "theta_alpha", "delta_alpha", "spec_entropy", "occ_alpha_peak"]
ALPHA_COLS = [HAND_NAMES.index(c) for c in ("rel_alpha", "occ_rel_alpha", "alpha_peak")]


def harmonise(raw):
    """18 common channels, average reference, 0.5-30 Hz, 200 Hz."""
    raw = raw.copy()
    raw.rename_channels({c: RENAME.get(c, RENAME.get(c.upper(), c)) for c in raw.ch_names})
    missing = [c for c in CHANNELS if c not in raw.ch_names]
    if missing:
        raise ValueError(f"missing channels {missing}")
    raw.pick(CHANNELS)
    raw.set_channel_types({c: "eeg" for c in CHANNELS})
    raw.load_data()
    raw.set_montage("standard_1020", on_missing="ignore", verbose=False)
    raw.set_eeg_reference("average", projection=False, verbose=False)
    raw.filter(0.5, 30.0, verbose=False)
    if raw.info["sfreq"] != SFREQ:
        raw.resample(SFREQ, verbose=False)
    return raw


def bandstop_alpha(raw):
    r = raw.copy()
    r.filter(13.0, 7.0, verbose=False)  # l_freq > h_freq -> band-stop 7-13 Hz
    return r


def window_starts(t0, t1, win=WIN, maxwin=MAXWIN):
    n = int((t1 - t0) // win)
    if n <= 0:
        return []
    starts = t0 + np.arange(n) * win
    if n > maxwin:
        idx = np.round(np.linspace(0, n - 1, maxwin)).astype(int)
        starts = starts[idx]
    return [float(s) for s in starts]


def hand_features(x, sf=SFREQ):
    """x: (windows, channels, samples) in volts. Returns (windows, 15)."""
    from scipy.signal import welch
    f, p = welch(x, fs=sf, nperseg=int(2 * sf), axis=-1)  # (w, c, f)
    keep = (f >= 1) & (f <= 30)
    tot = p[..., keep].sum(-1)
    occ = [CHANNELS.index("O1"), CHANNELS.index("O2")]
    out = []
    rel = {}
    for b, (lo, hi) in BANDS.items():
        m = (f >= lo) & (f < hi)
        rel[b] = p[..., m].sum(-1) / tot  # (w, c)
    pm = p.mean(1)  # (w, f)
    m2 = (f >= 2) & (f <= 30)
    lf = np.log10(f[m2]); lp = np.log10(pm[:, m2] + 1e-30)
    slope = np.array([np.polyfit(lf, lp[i], 1)[0] for i in range(len(lp))])
    ma = (f >= 6) & (f <= 13)
    apeak = f[ma][np.argmax(pm[:, ma], 1)]
    occp = p[:, occ].mean(1)
    occ_apeak = f[ma][np.argmax(occp[:, ma], 1)]
    d1 = np.diff(x, axis=-1); d2 = np.diff(d1, axis=-1)
    v0 = x.var(-1); v1 = d1.var(-1); v2 = d2.var(-1)
    mob = np.sqrt(v1 / (v0 + 1e-30)); comp = np.sqrt(v2 / (v1 + 1e-30)) / (mob + 1e-30)
    ll = np.abs(d1).mean(-1) / (x.std(-1) + 1e-30)
    pn = p[..., keep] / tot[..., None]
    sent = -(pn * np.log(pn + 1e-30)).sum(-1) / np.log(keep.sum())
    lr = lambda a: np.log10(a.mean(1) + 1e-12)
    feats = np.column_stack([
        lr(rel["delta"]), lr(rel["theta"]), lr(rel["alpha"]), lr(rel["beta"]), lr(rel["high"]),
        slope, apeak, mob.mean(1), comp.mean(1), ll.mean(1),
        np.log10(rel["alpha"][:, occ].mean(1) + 1e-12),
        np.log10(rel["theta"].mean(1) / rel["alpha"].mean(1)),
        np.log10(rel["delta"].mean(1) / rel["alpha"].mean(1)),
        sent.mean(1), occ_apeak])
    return feats.astype(np.float32)


_ENC = {}


def get_encoders(perm_seed=0):
    import torch, universal_brain as ub
    torch.set_num_threads(int(os.environ.get("UBM_THREADS", "4")))
    if not _ENC:
        _ENC["proc"] = ub.load_processor("small", device="eeg")
        _ENC["ubm"] = ub.load_encoder("small", device="eeg", progress=False)
        perm = ub.load_encoder("small", device="eeg", progress=False)
        g = torch.Generator().manual_seed(perm_seed)
        with torch.no_grad():
            for _, prm in perm.named_parameters():
                flat = prm.data.view(-1)
                prm.data.copy_(flat[torch.randperm(flat.numel(), generator=g)].view_as(prm))
        _ENC["perm"] = perm
    return _ENC


def embed(raw, starts):
    """Returns dict with ubm (w,384), perm (w,384), clampfrac (w,), and harmonised window data."""
    import torch
    E = get_encoders()
    dur = raw.times[-1]
    if dur < MINDUR:  # D3: UBM's 0.1 Hz FIR needs ~33 s; reflect-pad, windows stay inside the real data
        pad = (MINDUR - dur) / 2 + 1.0
        npad = int(pad * raw.info["sfreq"])
        d = raw.get_data()
        d = np.concatenate([d[:, npad:0:-1], d, d[:, -2:-npad - 2:-1]], axis=1)
        raw = mne.io.RawArray(d, raw.info, verbose=False)
        starts = [s + npad / raw.info["sfreq"] for s in starts]
    inp = E["proc"](raw, starts=starts, duration=WIN)
    clampfrac = (inp["x"].abs() >= CLAMP - 1e-3).float().mean((1, 2)).numpy()
    res = {"clampfrac": clampfrac}
    with torch.no_grad():
        for k in ("ubm", "perm"):
            out = E[k](**inp)
            res[k] = out.float().mean(1).numpy().astype(np.float32)
    return res


def cut_windows(raw, starts):
    sf = raw.info["sfreq"]
    d = raw.get_data()
    n = int(WIN * sf)
    return np.stack([d[:, int(round(s * sf)): int(round(s * sf)) + n] for s in starts])


def save_atomic(path, **arrays):
    d = os.path.dirname(path)
    os.makedirs(d, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=d, suffix=".npz")
    os.close(fd)
    np.savez(tmp, **arrays)
    os.replace(tmp, path)


def write_json_atomic(path, obj):
    d = os.path.dirname(path)
    os.makedirs(d, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=d, suffix=".json")
    with os.fdopen(fd, "w") as fh:
        json.dump(obj, fh, indent=2, default=float)
    os.replace(tmp, path)
