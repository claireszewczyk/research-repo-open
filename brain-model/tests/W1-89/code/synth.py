"""Synthetic caches with the exact real file layout, for the dry run (no real data)."""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import lib
C = sys.argv[1]; os.makedirs(C, exist_ok=True); rng = np.random.default_rng(0)
mu = rng.standard_normal((5, 384))
def feats(st, extra_n1=None):
    extra_n1 = np.zeros(len(st)) if extra_n1 is None else extra_n1
    n = len(st); f = {}
    for k in ["emb_ubm", "emb_perm0", "emb_perm1", "emb_perm2", "emb_ubm4", "emb_ubm_perfile"]:
        f[k] = (mu[st] * (0.3 if "perm" in k else 0.6) + rng.standard_normal((n, 384)) + extra_n1[:, None] * mu[1] * 0.3).astype(np.float32)
    f["hand"] = (rng.standard_normal((n, 13)) + st[:, None] * 0.2).astype(np.float32); f["hand4"] = f["hand"][:, :13].copy()
    f["ta"] = rng.standard_normal(n).astype(np.float32); return f
for i in range(1, 13):
    st = rng.integers(0, 5, 300)
    lib.atomic_save(f"{C}/boas_sub-{i}.npz", stage=st.astype(np.int8), t=np.arange(300, dtype=np.float32), pid=np.array(i), **feats(st))
order = ["baseline1"] + [f"{p}{i}" for i in range(1, 5) for p in ("induction", "experience")] + ["baseline2"]
import pandas as pd
cond = pd.read_csv("DATA_DIR/work/results/ds004572_conditions.csv").set_index("bids_id")
for s in range(1, 15):
    seg = np.repeat(order, 20); pos = np.array([0 if x == "baseline1" else 5 if x == "baseline2" else int(x[-1]) for x in seg])
    tru = np.array([0.0 if p in (0, 5) else float(str(cond.loc[s, f'trial_type_{p}']).upper() == 'TRUE') for p in pos])
    f = feats(np.zeros(len(seg), int), extra_n1=1.5 * tru)   # planted: true hypnosis looks more N1-like
    f["blinks"] = rng.poisson(0.3, len(seg)).astype(np.float32)
    lib.atomic_save(f"{C}/h4572_sub-{s:02d}.npz", seg=seg, pos=pos.astype(np.int8), t_in_seg=np.tile(np.arange(20) * 8.0, 10).astype(np.float32),
                    t_session=np.arange(len(seg)) * 8.0, missing=np.array([]), alpha_seg_names=np.array(order),
                    alpha_seg_vals=rng.random(10), **f)
for s in range(1, 4):
    n = 200; ses = np.repeat([1, 4], 100); kind = np.tile(["baseline"] * 20 + ["hyp"] * 80, 2)
    phase = np.tile(["base"] * 20 + ["I"] * 30 + ["D"] * 30 + ["C"] * 20, 2); f = feats(np.zeros(n, int))
    f["blinks"] = rng.poisson(0.3, n).astype(np.float32)
    lib.atomic_save(f"{C}/h6437_sub-{s:03d}.npz", ses=ses.astype(np.int8), kind=kind, phase=phase, t_in_seg=np.zeros(n, np.float32),
                    t_since_phase=np.tile(np.r_[np.zeros(20), np.arange(30) * 8, np.arange(30) * 8, np.arange(20) * 8], 2).astype(np.float32),
                    t_session=np.zeros(n, np.float32), **f)
print("synthetic written", C)
