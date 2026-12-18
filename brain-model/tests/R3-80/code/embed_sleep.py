"""Embed BOAS PSG windows: per person, <=120 random 2-s windows per human stage (seed 0)."""
import sys, json, numpy as np
sys.path.insert(0, "DATA_DIR/r380/code")
import ubm, features as F
src, out = sys.argv[1], sys.argv[2]
d = np.load(src); x = d["x"]; on = d["epoch_onset"]; st = d["stage_hum"]
dur = x.shape[1] / 500
rng = np.random.default_rng(0)
starts, labels = [], []
for s in [0, 1, 2, 3, 4]:
    cand = [o + 2 * k for o, ss in zip(on, st) if ss == s for k in range(15) if o + 2 * k + 2 <= dur - 1]
    if len(cand) > 120: cand = list(rng.choice(cand, 120, replace=False))
    starts += cand; labels += [s] * len(cand)
starts = np.array(starts); labels = np.array(labels)
w = F.prep(F.cut(x, starts)); ok = F.ptp_ok(w)
starts, labels, w = starts[ok], labels[ok], w[ok]
inp = ubm.inputs(x, starts)
emb = ubm.embed(inp)
np.savez(out, starts=starts, labels=labels, UBM=emb["UBM"], PERM=emb["PERM"], HAND=F.hand(w),
         n_dropped_ptp=int((~ok).sum()))
print(out, len(starts), np.bincount(labels, minlength=5), int((~ok).sum()))
