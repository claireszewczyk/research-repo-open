"""R3-46 shared core: 6-channel preprocessing, UBM / PERM / HAND features, gating metrics."""
import numpy as np, mne, torch, scipy.signal as ss
import universal_brain

CH = ["F3", "F4", "C3", "C4", "O1", "O2"]
WIN = 8.0
_E = {}


def encoder(kind="ubm"):
    if kind not in _E:
        enc = universal_brain.load_encoder("small", device="eeg", progress=False)
        enc.eval()
        if kind == "perm":
            g = torch.Generator().manual_seed(7)
            with torch.no_grad():
                for _, prm in enc.named_parameters():
                    flat = prm.data.view(-1)
                    flat.copy_(flat[torch.randperm(flat.numel(), generator=g)])
        _E[kind] = enc
    return _E[kind]


_P = None


def processor():
    global _P
    if _P is None:
        _P = universal_brain.load_processor("small", device="eeg")
    return _P


def prep_raw(raw):
    """raw: MNE Raw with exactly CH (volts). Average-reference, 0.5 Hz high-pass (deviation A1)."""
    raw = raw.copy().pick(CH)
    raw.set_eeg_reference("average", verbose=False)
    raw.filter(0.5, None, verbose=False)
    raw.set_montage("standard_1020", on_missing="ignore", verbose=False)
    return raw


def raw_metrics(raw, starts):
    """Per window, on the (referenced, high-passed) raw signal at native rate:
    log mean 30-45 Hz power, log 59-61 Hz power, O1/O2 alpha-peak ratio."""
    sf = raw.info["sfreq"]
    X = raw.get_data()
    n = int(WIN * sf)
    out = []
    for s in starts:
        i = int(round(s * sf))
        seg = X[:, i:i + n]
        f, P = ss.welch(seg, fs=sf, nperseg=int(2 * sf), axis=-1)
        band = lambda lo, hi: P[:, (f >= lo) & (f <= hi)].mean(-1)
        gam = np.log(band(30, 45).mean() + 1e-30)
        line = np.log(band(59, 61).mean() + 1e-30)
        occ = [CH.index("O1"), CH.index("O2")]
        a = P[occ][:, (f >= 8) & (f <= 12)].mean()
        fl = np.concatenate([P[occ][:, (f >= 4) & (f <= 7)], P[occ][:, (f >= 13) & (f <= 20)]], 1).mean()
        out.append((gam, line, a / (fl + 1e-30)))
    return np.array(out)


def hand_features(x, sf=200.0):
    """x: (w, ch, samples) processed windows -> (w, ch*11)."""
    x = np.asarray(x, dtype=np.float64)
    f, P = ss.welch(x, fs=sf, nperseg=int(2 * sf), axis=-1)
    feats = []
    for lo, hi in [(1, 4), (4, 8), (8, 12), (12, 16), (16, 30), (30, 45)]:
        feats.append(np.log(P[..., (f >= lo) & (f < hi)].mean(-1) + 1e-30))
    m = (f >= 2) & (f <= 40)
    lf = np.log10(f[m]); lp = np.log10(P[..., m] + 1e-30)
    lfc = lf - lf.mean()
    feats.append(((lp - lp.mean(-1, keepdims=True)) * lfc).sum(-1) / (lfc ** 2).sum())
    d1 = np.diff(x, axis=-1); d2 = np.diff(d1, axis=-1)
    v0, v1, v2 = x.var(-1) + 1e-30, d1.var(-1) + 1e-30, d2.var(-1) + 1e-30
    mob = np.sqrt(v1 / v0)
    feats += [np.log(v0), mob, np.sqrt(v2 / v1) / mob, np.log(np.abs(d1).sum(-1) + 1e-30)]
    F = np.stack(feats, -1)  # (w, ch, 11)
    return F.reshape(len(x), -1)


def embed(raw, starts, kinds=("ubm", "perm"), batch=64):
    """Returns dict kind -> (w, 6*384) plus 'hand' -> (w, 66)."""
    proc = processor()
    res = {k: [] for k in kinds}; res["hand"] = []
    starts = list(starts)
    full = proc(raw, starts=starts, duration=WIN)  # one call: the processor filters the whole recording per call
    for b in range(0, len(starts), batch):
        inp = {k: v[b:b + batch] for k, v in full.items()}
        res["hand"].append(hand_features(inp["x"].numpy()))
        for k in kinds:
            with torch.no_grad():
                tok = encoder(k)(**inp).float()
            w = tok.shape[0]
            res[k].append(tok.reshape(w, len(CH), -1, tok.shape[-1]).mean(2).reshape(w, -1).numpy())
    return {k: np.concatenate(v).astype(np.float32) for k, v in res.items()}
