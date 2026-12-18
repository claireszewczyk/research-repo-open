"""Shared machinery for W6 seen-image matching (THINGS-EEG ds003825). See docs/preregistration.md."""
import copy, csv, os, re, warnings, logging
import numpy as np

warnings.filterwarnings("ignore")
DATA = os.environ.get("THINGS_DATA", "DATA_DIR/data/things")
CACHE = os.environ.get("THINGS_CACHE", f"{DATA}/cache")

# 32 non-frontal channels used for the PRIMARY comparison (UBM and HAND alike). Cz is the reference (flat) and is excluded.
REGIONS = {
    "central": ["C3", "C4", "C1", "C2", "CPz", "CP1", "CP2"],
    "lateral": ["T7", "T8", "TP7", "TP8", "CP3", "CP4", "CP5", "CP6"],
    "parietal": ["Pz", "P1", "P2", "P3", "P4", "P5", "P6", "P7", "P8"],
    "occipital": ["POz", "PO3", "PO4", "PO7", "PO8", "O1", "O2", "Oz"],
}
CH32 = [c for r in REGIONS.values() for c in r]
EOG_PROXY = ["Fp1", "Fp2", "AF7", "AF8", "F7", "F8"]  # used only for the EOG-regression kill test

HALF_A = ["02", "04", "07", "09", "11", "13", "15", "17", "20", "22"]
HALF_B = ["03", "05", "08", "10", "12", "14", "16", "19", "21", "24"]
PERM_SEED = 7


def concept_from_stim(stim):
    # 'stimuli\\thermostat\\thermostat_16s.jpg' -> 'thermostat'
    return re.split(r"[\\/]", stim)[1]


def concept_text(c):
    """THINGS unique id -> plain words ('bracelet1' -> 'bracelet', 'cigarette_holder' -> 'cigarette holder')."""
    return re.sub(r"\d+$", "", c).replace("_", " ").strip()


def read_events(sub):
    rows = list(csv.DictReader(open(f"{DATA}/ev/sub-{sub}_task-rsvp_events.tsv"), delimiter="\t"))
    ev = dict(
        onset=np.array([int(r["onset"]) for r in rows]) / 1000.0,  # seconds (raw 1000 Hz clock == derivative clock, checked)
        concept=np.array([concept_from_stim(r["stim"]) for r in rows]),
        image=np.array([r["stimname"] for r in rows]),
        is_test=np.array([r["isteststim"] == "1" for r in rows]),
        seq=np.array([int(r["sequencenumber"]) for r in rows]),
        istarget=np.array([r["istarget"] == "1" for r in rows]),
    )
    # position within sequence (stream order)
    pos = np.zeros(len(rows), int)
    for s in np.unique(ev["seq"]):
        idx = np.where(ev["seq"] == s)[0]
        idx = idx[np.argsort(ev["onset"][idx])]
        pos[idx] = np.arange(len(idx))
    ev["pos"] = pos
    return ev


def load_raw(sub, picks=None):
    import mne
    mne.set_log_level("ERROR")
    raw = mne.io.read_raw_eeglab(f"{DATA}/raw/sub-{sub}_task-rsvp_continuous.set", preload=True)
    if picks is not None:
        raw.pick(picks)
    raw.set_montage("standard_1020", on_missing="ignore")
    return raw


def eog_regress(raw_all, targets):
    """Regress EOG proxies (vEOG=(Fp1+Fp2)/2, hEOG=F7-F8, AF7-AF8) out of target channels, whole recording, least squares.
    Returns a new Raw with only the target channels."""
    r = raw_all.copy().filter(0.1, None, verbose=False)
    d = r.get_data()
    ix = {c: i for i, c in enumerate(r.ch_names)}
    E = np.stack([(d[ix["Fp1"]] + d[ix["Fp2"]]) / 2, d[ix["F7"]] - d[ix["F8"]], d[ix["AF7"]] - d[ix["AF8"]]])
    E = E - E.mean(1, keepdims=True)
    T = np.stack([d[ix[c]] for c in targets])
    T = T - T.mean(1, keepdims=True)
    B = np.linalg.lstsq(E.T, T.T, rcond=None)[0]
    out = r.copy().pick(targets)
    out._data[:] = (T.T - E.T @ B).T
    return out


def hand_features(raw, onsets, sfreq=200.0):
    """HAND: channel x time mean amplitudes in 16 x 50-ms bins (0-800 ms) after 0.1-40 Hz band-pass,
    plus log band power (theta, alpha, beta, low-gamma) per channel over 0-1 s (0.1-100 Hz data).
    Returns (n_stim, C*16 + C*4)."""
    from scipy import signal
    r1 = raw.copy().filter(0.1, 40.0, verbose=False).resample(sfreq, verbose=False)
    r2 = raw.copy().filter(0.1, 100.0, verbose=False).resample(sfreq, verbose=False)
    d1, d2 = r1.get_data().astype(np.float32), r2.get_data().astype(np.float32)
    del r1, r2
    s = np.round(onsets * sfreq).astype(int)
    T = int(sfreq)  # 1 s
    nb = int(0.05 * sfreq)
    bands = [(4, 8), (8, 13), (13, 30), (30, 45)]
    erps, bps = [], []
    for c0 in range(0, len(s), 2000):  # chunked to bound memory (implementation only; same features)
        ss = s[c0:c0 + 2000]
        ep1 = np.stack([d1[:, i:i + T] for i in ss])  # (n, C, 200)
        ep2 = np.stack([d2[:, i:i + T] for i in ss])
        erps.append(ep1[:, :, :16 * nb].reshape(len(ss), ep1.shape[1], 16, nb).mean(-1).reshape(len(ss), -1))
        f, p = signal.welch(ep2, fs=sfreq, nperseg=T, axis=-1)
        bps.append(np.stack([np.log(p[..., (f >= lo) & (f < hi)].mean(-1) + 1e-30) for lo, hi in bands], -1).reshape(len(ss), -1))
    erp, bp = np.concatenate(erps), np.concatenate(bps)
    return np.concatenate([erp, bp], 1).astype(np.float32)


def window_plan(ev, rec_end=None):
    """Phase-aligned continuous-stream plan. For each RSVP sequence and phase p in 0..4, 8-s windows start at
    o_0 + 0.1p - 1.0 + 6k. Stimulus j (j = p + 5m) then begins exactly on a 0.5-s patch boundary, at patch
    q = 2 + m - 12k with k = m // 12 (so q in 2..13 and patches q, q+1 cover 0-1 s after onset).
    Returns starts (W,) and per-stimulus (window index, patch index)."""
    starts, win, patch = [], np.full(len(ev["onset"]), -1), np.full(len(ev["onset"]), -1)
    for s in np.unique(ev["seq"]):
        idx = np.where(ev["seq"] == s)[0]
        idx = idx[np.argsort(ev["pos"][idx])]
        o0 = ev["onset"][idx[0]]
        n = len(idx)
        for p in range(5):
            js = np.arange(p, n, 5)
            if len(js) == 0:
                continue
            m = (js - p) // 5
            k = m // 12
            base = len(starts)
            for kk in range(k.max() + 1):
                starts.append(o0 + 0.1 * p - 1.0 + 6.0 * kk)
            win[idx[js]] = base + k
            patch[idx[js]] = 2 + m - 12 * k
    starts = np.array(starts)
    if rec_end is not None:
        # D4: a window that would run past the recording end is pulled back by a whole number of 0.5-s patches,
        # which keeps every stimulus exactly on a patch boundary (its patch index grows by the same amount).
        for w in np.where(starts + 8.0 > rec_end)[0]:
            sh = np.ceil((starts[w] + 8.0 - rec_end) / 0.5 - 1e-9) * 0.5
            starts[w] -= sh
            patch[win == w] += int(round(sh / 0.5))
        assert patch.max() <= 14, "stimulus too close to recording end"
    return starts, win, patch


def permuted(enc, seed=PERM_SEED):
    import torch
    e = copy.deepcopy(enc)
    g = torch.Generator().manual_seed(seed)
    with torch.no_grad():
        for p in e.parameters():
            flat = p.data.view(-1)
            p.data.copy_(flat[torch.randperm(flat.numel(), generator=g)].view_as(p))
    return e.eval()


def ubm_stim_features(enc, inputs, win, patch, n_ch, batch=16, bf16=True):
    """Run encoder on all windows; for every stimulus return regional channel-means of tokens at patches q and q+1:
    array (N_stim, 4 regions, 2 patches, D) float16. Tokens are channel-major (c*16 + t)."""
    import torch
    reg_idx = []
    i0 = 0
    for r in REGIONS.values():
        reg_idx.append(list(range(i0, i0 + len(r)))); i0 += len(r)
    assert i0 == n_ch
    W = inputs["x"].shape[0]
    out = None
    order = np.argsort(win)
    with torch.no_grad(), torch.autocast("cpu", dtype=torch.bfloat16, enabled=bf16):
        for b0 in range(0, W, batch):
            tok = enc(x=inputs["x"][b0:b0 + batch], channel_positions=inputs["channel_positions"][b0:b0 + batch]).float()
            B, L, D = tok.shape
            tok = tok.view(B, n_ch, L // n_ch, D)
            reg = torch.stack([tok[:, ix].mean(1) for ix in reg_idx], 1).numpy()  # (B, 4, 16, D)
            if out is None:
                out = np.zeros((len(win), 4, 2, D), np.float16)
            sel = np.where((win >= b0) & (win < b0 + B))[0]
            for i in sel:
                out[i] = reg[win[i] - b0, :, patch[i]:patch[i] + 2]
    return out
