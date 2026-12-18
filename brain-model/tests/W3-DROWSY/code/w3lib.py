"""W3 drowsy driving: shared paths, file reading, channel mapping, HAND features, UBM helpers.

Reuses round-1 common.py / CHECK ubmtok.py conventions: PERM = every parameter tensor's
entries permuted with torch.Generator seed 7; token-mean readout; one process per recording.
"""
import copy, csv, json, os, logging, warnings
import numpy as np
from scipy import signal

warnings.filterwarnings("ignore")
logging.getLogger("neuralset").setLevel(logging.ERROR)
os.environ.setdefault("LOGURU_LEVEL", "ERROR")

ROOT = "DATA_DIR/w3drowsy"
DATA = "DATA_DIR/data"
RAW = f"{DATA}/raw"          # transient .set downloads (deleted after build)
REC = f"{DATA}/w3rec"        # compact per-recording npz (EEG19 + EOG + vehicle at 200 Hz)
WIN = os.environ.get("W3_WIN", f"{DATA}/w3win")  # per-recording processor windows + HAND
EMB = f"{DATA}/w3emb"        # per-recording embeddings per encoder
S3 = "https://s3.amazonaws.com/openneuro.org"
FS = 200.0
PERM_SEED = 7
for d in (RAW, REC, WIN, EMB):
    os.makedirs(d, exist_ok=True)

TEN20 = ["Fp1", "Fp2", "F7", "F3", "Fz", "F4", "F8", "T7", "C3", "Cz", "C4", "T8",
         "P7", "P3", "Pz", "P4", "P8", "O1", "O2"]
SLEEP_CH = ["F3", "F4", "C3", "C4", "O1", "O2"]
POST = ["O1", "O2", "Pz", "P3", "P4"]
FRONTC = ["Fz", "Cz", "F3", "F4", "C3", "C4"]
EOG = ["LHEOG", "RHEOG", "UVEOG", "LVEOG"]
VEH = ["LN", "ANG", "SP"]


def atomic_savez(path, **kw):
    tmp = path + ".tmp.npz"
    np.savez(tmp, **kw)
    os.replace(tmp, path)


def atomic_json(path, obj):
    tmp = path + ".tmp"
    json.dump(obj, open(tmp, "w"), indent=1, default=float)
    os.replace(tmp, path)


# ---------------- channel mapping ----------------
def map_256_to_1020():
    """Nearest biosemi256 electrode (by direction on the head sphere) for each 10-20 target."""
    import mne
    b = mne.channels.make_standard_montage("biosemi256").get_positions()["ch_pos"]
    s = mne.channels.make_standard_montage("standard_1020").get_positions()["ch_pos"]
    bn = list(b); B = np.array([b[k] for k in bn]); B = B / np.linalg.norm(B, axis=1, keepdims=True)
    out = {}
    for t in TEN20:
        v = s[t] / np.linalg.norm(s[t])
        order = np.argsort(-B @ v)
        out[t] = [bn[i] for i in order[:4]]  # nearest first, then fall-backs if flat
    return out


def h5_names(f):
    lab = f["chanlocs"]["labels"]
    return ["".join(chr(c) for c in f[lab[i, 0]][()].flatten()) for i in range(lab.shape[0])]


# ---------------- HAND ----------------
def bandpow(x, lo, hi, fs=FS):
    f, p = signal.welch(x, fs=fs, nperseg=int(2 * fs), axis=-1)
    m = (f >= lo) & (f < hi)
    return p[..., m].sum(-1) * (f[1] - f[0]) + 1e-20


def blinks(veog, thr, fs=FS):
    """Blink peaks in VEOG (positive-going after sign alignment) above a per-recording threshold.
    Returns (n, durations at half prominence in s)."""
    pk, pr = signal.find_peaks(veog, height=thr, distance=int(0.2 * fs), prominence=thr * 0.5)
    if len(pk) == 0:
        return 0, np.zeros(0)
    w = signal.peak_widths(veog, pk, rel_height=0.5)[0] / fs
    keep = w < 2.0
    return int(keep.sum()), w[keep]


HAND_NAMES = [
    # eyes (EOG)
    "blink_rate", "blink_dur_mean", "blink_long_frac", "perclos_proxy", "veog_slow_rel", "heog_slow_rel",
    # EEG spectra
    "alpha_post_log", "theta_fc_log", "theta_alpha_ratio", "alpha_rel", "theta_rel", "delta_log", "beta_log",
    "eeg_level_log", "eeg_linelen_log",
    # vehicle
    "lane_sd", "steer_sd", "steer_vel_sd", "lane_abs_mean", "speed_mean", "speed_sd",
    # context
    "time_on_task", "n_perturb", "since_perturb",
]
EYE = HAND_NAMES[:6]; EEGF = HAND_NAMES[6:15]; VEHF = HAND_NAMES[15:21]; CTX = HAND_NAMES[21:]


def hand_segment(seg, names, veog_thr, tot_min, n_pert, since_pert):
    """seg: dict of 200 Hz arrays for one 30-s segment: eeg (C,T) µV (HAND-filtered), veog, heog, LN, ANG, SP."""
    eeg = seg["eeg"]; idx = {c: i for i, c in enumerate(names)}
    T = eeg.shape[-1] / FS
    n, w = blinks(seg["veog"], veog_thr)
    out = [n / T * 60.0, w.mean() if len(w) else 0.0, (w > 0.3).mean() if len(w) else 0.0, w.sum() / T]
    for e in (seg["veog"], seg["heog"]):
        out.append(np.log(bandpow(e, 0.1, 0.6) / bandpow(e, 0.1, 10.0)))
    sel = lambda L: [idx[c] for c in L if c in idx]
    a_post = bandpow(eeg[sel(POST)], 8, 12).mean()
    th_fc = bandpow(eeg[sel(FRONTC)], 4, 7).mean()
    tot = bandpow(eeg, 1, 45).mean(); al = bandpow(eeg, 8, 12).mean(); th = bandpow(eeg, 4, 7).mean()
    out += [np.log(a_post), np.log(th_fc), np.log(th / al), al / tot, th / tot,
            np.log(bandpow(eeg, 1, 4).mean()), np.log(bandpow(eeg, 13, 30).mean()),
            np.log(tot), np.log(np.abs(np.diff(eeg, axis=-1)).mean() + 1e-12)]
    ln, ang, sp = seg["LN"], seg["ANG"], seg["SP"]
    out += [ln.std(), ang.std(), np.diff(ang).std() * FS, np.abs(ln).mean(), sp.mean(), sp.std()]
    out += [tot_min, n_pert, since_pert]
    return np.nan_to_num(np.array(out, np.float64))


# ---------------- UBM ----------------
_PROC, _ENC = {}, {}


def processor(size="small"):
    if size not in _PROC:
        import universal_brain as ub
        _PROC[size] = ub.load_processor(size, device="eeg")
    return _PROC[size]


def permuted(enc, seed=PERM_SEED):
    """PERM control (round 1 / CHECK): every parameter tensor's entries randomly permuted."""
    import torch
    e = copy.deepcopy(enc)
    g = torch.Generator().manual_seed(seed)
    with torch.no_grad():
        for p in e.parameters():
            flat = p.data.view(-1)
            p.data.copy_(flat[torch.randperm(flat.numel(), generator=g)].view_as(p))
    return e


def encoder(size="small", perm=False):
    import torch
    torch.set_num_threads(int(os.environ.get("UBM_THREADS", "4")))
    key = (size, perm)
    if key not in _ENC:
        if (size, False) not in _ENC:
            import universal_brain as ub
            _ENC[(size, False)] = ub.load_encoder(size, device="eeg", progress=False).eval()
        if perm:
            _ENC[key] = permuted(_ENC[(size, False)]).eval()
    return _ENC[key]


def embed(x, pos, size="small", perm=False, batch=32):
    """x (N, C, T) processor windows, pos (C, 3) -> mean (N, D) and std (N, D) over all tokens."""
    import torch
    enc = encoder(size, perm)
    mu, sd = [], []
    with torch.no_grad():
        for i in range(0, len(x), batch):
            xb = torch.tensor(np.asarray(x[i:i + batch], np.float32))
            pb = torch.tensor(np.broadcast_to(pos, (len(xb),) + pos.shape).copy())
            t = enc(x=xb, channel_positions=pb).float()
            mu.append(t.mean(1).numpy()); sd.append(t.std(1).numpy())
    return np.concatenate(mu), np.concatenate(sd)
