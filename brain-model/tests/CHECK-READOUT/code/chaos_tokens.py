"""Chaos (W2 70): tokens for real ds003029 windows and synthetic orig/IAAFT windows.
usage: chaos_tokens.py ENC   (ENC in small, small_perm0, base, base_perm0)"""
import sys, os, glob, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ubmtok
W = "DATA_DIR/data/work"; OUT = "DATA_DIR/data/check/chaos"; os.makedirs(OUT, exist_ok=True)
T7 = np.array([-0.08416110277175903, -0.016018718481063843, -0.009345999918878078], np.float32)
enc = sys.argv[1]; size = enc.split("_")[0]; perm = int(enc.split("perm")[1]) if "perm" in enc else None
meta = f"{OUT}/real_meta.npz"
files = sorted(glob.glob(f"{W}/ds003029/sub-*.npz"))
parts = [p for p in (np.load(f) for f in files) if len(p["y"])]
x = np.concatenate([p["x"] for p in parts])
if not os.path.exists(meta):
    m = {k: np.concatenate([p[k] for p in parts]) for k in ["y", "kind", "run", "start", "ch", "win"]}
    m["patient"] = np.concatenate([np.repeat(str(p["patient"]), len(p["y"])) for p in parts])
    m["centre"] = np.concatenate([np.repeat(str(p["centre"]), len(p["y"])) for p in parts])
    ubmtok.atomic_savez(meta, **m)
print("real", x.shape, flush=True)
if not os.path.exists(f"{OUT}/real_hand.npy"):
    sys.path.insert(0, "DATA_DIR/w2/code"); import lib
    h = np.concatenate([lib.hand_features(x[i:i + 4000]) for i in range(0, len(x), 4000)])
    np.save(f"{OUT}/real_hand.tmp.npy", h); os.replace(f"{OUT}/real_hand.tmp.npy", f"{OUT}/real_hand.npy")
if len(sys.argv) > 2 and sys.argv[2] == "realonly":
    ubmtok.tokens_to_memmap(x[:, None, :], np.broadcast_to(T7, (len(x), 1, 3)), f"{OUT}/real_{enc}.npy", size, perm, batch=256); sys.exit(0)
pos = np.broadcast_to(T7, (len(x), 1, 3))
ubmtok.tokens_to_memmap(x[:, None, :], pos, f"{OUT}/real_{enc}.npy", size, perm, batch=256)
S = np.load(f"{W}/synth.npz")
for v in ["orig", "iaaft"]:
    xs = S[v]; ubmtok.tokens_to_memmap(xs[:, None, :], np.broadcast_to(T7, (len(xs), 1, 3)), f"{OUT}/synth_{v}_{enc}.npy", size, perm, batch=256)
if not os.path.exists(f"{OUT}/synth_meta.npz"):
    ubmtok.atomic_savez(f"{OUT}/synth_meta.npz", **{k: S[k] for k in ["sig", "level", "seed", "win"]})
print("done", enc, flush=True)
