"""W6 heard-speech segment matching: shared helpers.
UBM encoder/PERM code follows W4 common.py (PERM seed 7, every parameter tensor permuted).
"""
import copy, os, json, logging, warnings
import numpy as np
from scipy import signal
warnings.filterwarnings("ignore")
logging.getLogger("neuralset").setLevel(logging.ERROR)
os.environ.setdefault("LOGURU_LEVEL", "ERROR")

ROOT = "DATA_DIR/w6"
CACHE = f"{ROOT}/cache"
FS = 200.0          # UBM input rate
WIN = 8.0           # UBM window (16 tokens of 0.5 s per channel)
TOK = 0.5
FEAT_FS = 10.0      # HAND / speech-feature frame rate
SEG = 3.0           # segment length (s)
LAGSPAN = 0.5       # brain window = [t, t + SEG + LAGSPAN]
PERM_SEED = 7


def atomic_savez(path, **kw):
    tmp = path + ".tmp.npz"; np.savez(tmp, **kw); os.replace(tmp, path)


def atomic_json(path, obj):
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
        with torch.no_grad():
            for p in e.parameters():
                flat = p.data.view(-1); p.data.copy_(flat[torch.randperm(flat.numel(), generator=g)].view_as(p))
        _ENC[(size, perm)] = e.eval()
    return _ENC[(size, perm)]


def ubm_inputs(raw, starts):
    """Official processor on ONE whole recording (robust scaling over that recording, label-free)."""
    out = processor()(raw, starts=[float(s) for s in starts], duration=WIN)
    return out["x"].numpy().astype(np.float32), out["channel_positions"][0].numpy().astype(np.float32)


def ubm_time_tokens(x, pos, size, perm=None, batch=8):
    """x (N,C,1600) -> per-time tokens averaged over channels: (N*16, D) float32 (0.5-s steps, tiled)."""
    import torch
    enc = encoder(size, perm); N, C = x.shape[:2]; out = []
    with torch.no_grad():
        for i in range(0, N, batch):
            xb = torch.as_tensor(x[i:i + batch])
            pb = torch.as_tensor(np.broadcast_to(pos, (len(xb),) + pos.shape).copy())
            t = enc(x=xb, channel_positions=pb).float()        # (n, C*P, D) channel-major
            n, T, D = t.shape; P = T // C
            out.append(t.reshape(n, C, P, D).mean(1).reshape(n * P, D).numpy())
    return np.concatenate(out)


# ---------------- HAND (classic backward-model features) ----------------
def hand_series(eeg, fs):
    """eeg (C,T) volts or uV at fs -> dict of (T10, C) series at 10 Hz:
    'lf': 1-8 Hz band-limited signal; 'env': 8-30 Hz Hilbert envelope (log)."""
    b, a = signal.butter(3, [1.0, 8.0], btype="band", fs=fs)
    lf = signal.filtfilt(b, a, eeg, axis=-1)
    b, a = signal.butter(3, [8.0, 30.0], btype="band", fs=fs)
    env = np.abs(signal.hilbert(signal.filtfilt(b, a, eeg, axis=-1), axis=-1))
    b, a = signal.butter(3, 4.0, btype="low", fs=fs)
    env = signal.filtfilt(b, a, env, axis=-1)
    q = int(round(fs / FEAT_FS))
    lf = signal.resample_poly(lf, 1, q, axis=-1).T
    env = np.log(signal.resample_poly(env, 1, q, axis=-1).T.clip(1e-12))
    return {"lf": lf.astype(np.float32), "env": env.astype(np.float32)}


def zscore_rec(a):
    """Label-free per-recording z-score over ALL frames of that recording (column-wise)."""
    return ((a - a.mean(0)) / (a.std(0) + 1e-8)).astype(np.float32)


# ---------------- speech features ----------------
def mel_frames(wav, sr):
    """40-band log-mel at 10 Hz (25 ms Hann win at 100 Hz, then averaged to 10 Hz) + envelope + onset."""
    import torch, torchaudio
    w = torch.as_tensor(wav, dtype=torch.float32)[None]
    if sr != 16000:
        w = torchaudio.functional.resample(w, sr, 16000); sr = 16000
    m = torchaudio.transforms.MelSpectrogram(sr, n_fft=400, hop_length=160, n_mels=40)(w)[0]  # (40, T100)
    lm = torch.log(m + 1e-6).numpy().T                                                        # (T100, 40)
    T = lm.shape[0] // 10
    lm10 = lm[:T * 10].reshape(T, 10, 40).mean(1)
    env = np.log(m.sum(0).numpy() + 1e-6)[:T * 10].reshape(T, 10).mean(1)
    onset = np.r_[0, np.clip(np.diff(env), 0, None)]
    return lm10.astype(np.float32), np.stack([env, onset], 1).astype(np.float32)


_W2V = {}
def w2v_frames(wav, sr, layer=8, chunk_s=20.0):
    """wav2vec2-base (facebook/wav2vec2-base, Apache-2.0) layer-8 hidden states, 50 Hz -> 10 Hz mean."""
    import torch, torchaudio
    from transformers import Wav2Vec2Model
    if "m" not in _W2V:
        _W2V["m"] = Wav2Vec2Model.from_pretrained("facebook/wav2vec2-base").eval()
    model = _W2V["m"]
    w = torch.as_tensor(wav, dtype=torch.float32)
    if sr != 16000:
        w = torchaudio.functional.resample(w[None], sr, 16000)[0]
    w = (w - w.mean()) / (w.std() + 1e-8)
    n = int(chunk_s * 16000); ctx = 16000  # 1 s context on each side
    outs = []
    with torch.no_grad():
        for s in range(0, len(w), n):
            a, b = max(0, s - ctx), min(len(w), s + n + ctx)
            h = model(w[a:b][None], output_hidden_states=True).hidden_states[layer][0].numpy()  # 50 Hz
            i0 = int(round((s - a) / 320)); i1 = i0 + int(round((min(len(w), s + n) - s) / 320))
            outs.append(h[i0:i1])
    h = np.concatenate(outs)
    T = h.shape[0] // 5
    return h[:T * 5].reshape(T, 5, -1).mean(1).astype(np.float32)


# ---------------- segments / retrieval ----------------
def seg_brain(series, t0s, fs=FEAT_FS, span=SEG + LAGSPAN):
    """series (T,F) at fs; returns (n, round(span*fs)*F) flattened windows starting at t0s."""
    L = int(round(span * fs)); idx = (np.asarray(t0s) * fs).round().astype(int)
    return np.stack([series[i:i + L].reshape(-1) for i in idx])


def seg_tokens(tok, t0s, span=SEG + LAGSPAN):
    """tok (Ntok,D) at 2 Hz -> per-time (n, 7*D) and mean (n, D)."""
    L = int(round(span / TOK)); idx = (np.asarray(t0s) / TOK).round().astype(int)
    w = np.stack([tok[i:i + L] for i in idx])
    return w.reshape(len(w), -1), w.mean(1)


def seg_speech(feat, t0s, fs=FEAT_FS, nb=6):
    """feat (T,F) at 10 Hz -> (n, nb*F): segment [t, t+3] averaged in nb bins of 0.5 s."""
    L = int(round(SEG * fs)); idx = (np.asarray(t0s) * fs).round().astype(int)
    w = np.stack([feat[i:i + L] for i in idx])
    return w.reshape(len(w), nb, L // nb, -1).mean(2).reshape(len(w), -1)


def topk_acc(P, Y, n_cand=50, k=10, reps=1, seed=0):
    """P predicted (n,d), Y true (n,d) for n test segments. For each i, the true Y[i] is ranked by
    cosine against n_cand-1 random other Y[j] (j != i). Returns mean top-k accuracy."""
    rng = np.random.default_rng(seed)
    Pn = P / (np.linalg.norm(P, axis=1, keepdims=True) + 1e-9)
    Yn = Y / (np.linalg.norm(Y, axis=1, keepdims=True) + 1e-9)
    S = Pn @ Yn.T; n = len(S)
    if n_cand >= n:  # full pool
        return float(((S > np.diag(S)[:, None]).sum(1) < k).mean())
    hits = []
    for _ in range(reps):
        for i in range(n):
            others = rng.choice(np.delete(np.arange(n), i), n_cand - 1, replace=False)
            hits.append((S[i, others] > S[i, i]).sum() < k)
    return float(np.mean(hits))
