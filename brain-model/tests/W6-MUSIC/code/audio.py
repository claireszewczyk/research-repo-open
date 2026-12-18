"""Audio features for the 12 MUSIN-G songs (no brain data). Writes cache/audio.npz.
AST = MIT/ast-finetuned-audioset-10-10-0.4593 (BSD-3-Clause), encoder hidden states only, CPU."""
import sys, os, numpy as np, librosa, torch
from scipy import signal
sys.path.insert(0, os.path.dirname(__file__))
from w6lib import CACHE, DATA, WIN, HOP, bp, atomic_savez
from transformers import ASTFeatureExtractor, ASTModel
torch.set_num_threads(int(os.environ.get("NTH", "2")))
MODE = sys.argv[1] if len(sys.argv) > 1 else "fast"  # fast: no AST; ast: AST only
SR = 16000
if MODE == "ast":
    fe = ASTFeatureExtractor.from_pretrained("MIT/ast-finetuned-audioset-10-10-0.4593")
    ast = ASTModel.from_pretrained("MIT/ast-finetuned-audioset-10-10-0.4593").eval()
out = {}
for k in range(1, 13):
    pk = f"{CACHE}/audio_{MODE}_song{k}.npz"; NAMES = ("env", "mel", "ons", "loud") if MODE == "fast" else ("ast",)
    if os.path.exists(pk):
        z = np.load(pk); out.update({f"{n}_{k}": z[n] for n in NAMES}); continue
    y, _ = librosa.load(f"{DATA}/audio/{k}.wav", sr=SR, mono=True)
    dur = len(y) / SR; nwin = int((dur - WIN) // HOP) + 1
    # envelope target for the backward (TRF) decoder: |hilbert|^0.6, 1-8 Hz, 50 Hz
    e = np.abs(signal.hilbert(y)) ** 0.6
    e = signal.resample_poly(e, 1, 320)  # 50 Hz
    out[f"env_{k}"] = bp(e, 1, 8, 50.0, order=2).astype(np.float32)
    mel = librosa.power_to_db(librosa.feature.melspectrogram(y=y, sr=SR, n_fft=1024, hop_length=160, n_mels=32))  # 100 Hz
    ons = librosa.onset.onset_strength(y=y, sr=SR, hop_length=1600)  # 10 Hz
    rms = librosa.feature.rms(y=y, frame_length=1600, hop_length=1600)[0]  # 10 Hz
    M, O, A, L = [], [], [], []
    for i in range(nwin):
        t0 = i * HOP
        m = mel[:, int(t0 * 100): int((t0 + 4) * 100)]; M.append(np.concatenate([m.mean(1), m.std(1)]))
        o = ons[int(t0 * 10): int(t0 * 10) + 40]; O.append(np.pad(o, (0, 40 - len(o))))
        seg = y[int(t0 * SR): int((t0 + 4) * SR)]
        if MODE == "ast":
            with torch.no_grad():
                hs = ast(**fe(seg, sampling_rate=SR, return_tensors="pt")).last_hidden_state[0]
            A.append(hs[2:].mean(0).numpy())  # mean over patch tokens (skip CLS/distill)
            continue
        w = y[int(t0 * SR): int((t0 + WIN) * SR)]
        lr = np.log(rms[int(t0 * 10): int(t0 * 10) + 80].reshape(8, 10).mean(1) + 1e-6)
        tempo = float(np.atleast_1d(librosa.feature.tempo(y=w, sr=SR))[0])
        L.append(np.concatenate([lr, [ons[int(t0 * 10): int(t0 * 10) + 80].mean(), tempo]]))
    out[f"mel_{k}"], out[f"ons_{k}"] = np.array(M, np.float32), np.array(O, np.float32)
    out[f"ast_{k}"], out[f"loud_{k}"] = np.array(A, np.float32), np.array(L, np.float32)
    atomic_savez(pk, **{n: out[f"{n}_{k}"] for n in NAMES})
    print(k, dur, nwin, flush=True)
atomic_savez(f"{CACHE}/audio_{MODE}.npz", **{k: v for k, v in out.items() if k.split("_")[0] in NAMES})
import glob
if all(os.path.exists(f"{CACHE}/audio_{m}.npz") for m in ("fast", "ast")):
    merged = {**dict(np.load(f"{CACHE}/audio_fast.npz")), **dict(np.load(f"{CACHE}/audio_ast.npz"))}
    atomic_savez(f"{CACHE}/audio.npz", **merged)
