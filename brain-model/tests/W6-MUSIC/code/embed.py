"""Embed cached processor windows with UBM (one participant per process).
Usage: embed.py sub-001 small|base none|7 [ft]   (ft = drop 14 fronto-temporal channels, K3b)"""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from w6lib import CACHE, NAMES32, FRONTO_TEMPORAL, ubm_embed, atomic_savez
sub, size, perm = sys.argv[1], sys.argv[2], (None if sys.argv[3] == "none" else int(sys.argv[3]))
ft = len(sys.argv) > 4 and sys.argv[4] == "ft"
out = f"{CACHE}/emb{'_ft' if ft else ''}_{sub}_{size}_{perm}.npz"
if os.path.exists(out): sys.exit(0)
f = np.load(f"{CACHE}/prep_{sub}.npz"); x, pos = f["x"], f["pos"]
if ft:
    keep = [i for i, c in enumerate(NAMES32) if c not in FRONTO_TEMPORAL]; x, pos = x[:, keep], pos[keep]
atomic_savez(out, **ubm_embed(x, pos, size, perm))
print(sub, size, perm, ft, "ok", flush=True)
