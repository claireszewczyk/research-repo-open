"""Shuffled-label null for the primary (H1), one shard. Labels swapped at random within each
departure/control pair (per-rep seed 2026+rep), both models (UBMz-small+HANDz, HANDz) refitted LODO.
usage: null_shard.py <shard> <n_shards> <reps_per_shard>"""
import os, sys, json
import numpy as np
k, n, reps = map(int, sys.argv[1:4]); sys.argv = [sys.argv[0]]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analysis as A
out = f"{A.ROOT}/results/null_shard{k}.npy"
D = A.load_group("primary")
done = list(np.load(out)) if os.path.exists(out) else []
for i in range(len(done), reps):
    rep = k + n * i; r = np.random.default_rng(2026 + rep); ylab = {}
    for d in D:
        flip = r.random(int(d["pair"].max()) + 1) < 0.5
        ylab[d["rid"]] = np.where(flip[d["pair"]], 1 - d["y"], d["y"])
    a, _ = A.lodo(D, A.SPEC["small+HANDz"], ylab=ylab); b, _ = A.lodo(D, A.SPEC["HANDz"], ylab=ylab)
    ids = list(a); done.append((rep, float(np.mean([a[i] for i in ids])), float(np.mean([a[i] - b[i] for i in ids]))))
    tmp = out + ".tmp.npy"; np.save(tmp, np.array(done)); os.replace(tmp, out)
    print(k, i, done[-1], flush=True)
