"""Embed one recording's windows with one encoder arm. One fresh process per (recording, arm).
arms: small, base, small_perm, base_perm, small_reg (EOG-regressed windows), small_sleep6 (6 sleep channels)
usage: embed_rec.py <rec_id> <arm>
"""
import os, sys, time, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from w3lib import *  # noqa

rid, arm = sys.argv[1], sys.argv[2]
out = f"{EMB}/{rid}__{arm}.npz"
if os.path.exists(out):
    sys.exit(0)
z = np.load(f"{WIN}/{rid}.npz")
size = "base" if arm.startswith("base") else "small"
perm = arm.endswith("_perm")
X, pos = z["X"], z["pos"]
if arm == "small_reg":
    X = z["Xreg"]
if arm == "small_sleep6":
    nm = list(z["names"]); keep = [nm.index(c) for c in SLEEP_CH if c in nm]
    X, pos = X[:, keep], pos[keep]
t = time.time()
mu, sd = embed(X, pos, size, perm)
atomic_savez(out, mu=mu.astype(np.float32), sd=sd.astype(np.float32))
print(json.dumps(dict(rid=rid, arm=arm, n=len(X), sec=round(time.time() - t, 1), wps=round(len(X) / (time.time() - t), 1))))
