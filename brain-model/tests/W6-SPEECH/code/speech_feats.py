"""Speech features once per audio file. A: 20 run wavs. B: 535 sentence wavs + silence vector."""
import sys, glob, os, numpy as np, soundfile as sf
sys.path.insert(0, os.path.dirname(__file__)); import lib

out = f"{lib.CACHE}/speech"; os.makedirs(out, exist_ok=True)
which = sys.argv[1]

def load(f):
    w, sr = sf.read(f, dtype="float32")
    if w.ndim == 2:
        c = np.corrcoef(w[:, 0], w[:, 1])[0, 1] if w[:, 1].std() > 0 else np.nan
        w = w.mean(1) if (np.isfinite(c) and c > 0.9) else w[:, 0]
    else:
        c = 1.0
    return w, sr, c

if which == "A":
    for f in sorted(glob.glob("DATA_DIR/w6/data/ds004408/stimuli/audio*.wav")):
        name = os.path.basename(f)[:-4]; p = f"{out}/A_{name}.npz"
        if os.path.exists(p): continue
        w, sr, c = load(f)
        mel, env = lib.mel_frames(w, sr); h = lib.w2v_frames(w, sr)
        T = min(len(mel), len(h))
        lib.atomic_savez(p, w2v=h[:T].astype(np.float16), mel=mel[:T], env=env[:T], dur=len(w) / sr, stereo_corr=c)
        print(name, T, f"stereo_corr={c:.3f}", flush=True)
else:
    files = sorted(glob.glob("DATA_DIR/w6/data/ds004718/stimuli/*/*.wav"))
    res = {}
    for f in files:
        w, sr, c = load(f)
        mel, env = lib.mel_frames(w, sr); h = lib.w2v_frames(w, sr, chunk_s=60.0)
        T = min(len(mel), len(h)); res[os.path.basename(f)] = (h[:T], mel[:T], env[:T], len(w) / sr)
    sil = np.zeros(16000 * 3, np.float32) + 1e-6 * np.random.default_rng(0).standard_normal(16000 * 3).astype(np.float32)
    ms, es = lib.mel_frames(sil, 16000); hs = lib.w2v_frames(sil, 16000)
    names = sorted(res)
    np.save(f"{out}/B_silence.npy", np.concatenate([hs.mean(0), ms.mean(0), es.mean(0)]).astype(np.float32))
    lib.atomic_savez(f"{out}/B_sentences.npz", names=np.array(names),
                     w2v=np.array([res[n][0].astype(np.float16) for n in names], dtype=object),
                     mel=np.array([res[n][1] for n in names], dtype=object),
                     env=np.array([res[n][2] for n in names], dtype=object),
                     dur=np.array([res[n][3] for n in names]))
    print("B sentences", len(names), "total s", sum(res[n][3] for n in names))
