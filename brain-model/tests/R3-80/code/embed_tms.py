"""Embed one person's TMS runs + rest run.
Usage: embed_tms.py <dataset> <sub> <out.npz>
Per pulse: pre (-2.03), post (+0.03), post300 (+0.30) windows; time-course windows
(-2.03 + 0.25k, k=0..16) for a random 150 pulses per person (seed 4, ds002094 only).
Rest: non-overlapping 2-s windows from 2 s to end-2 s.
"""
import sys, glob, json, numpy as np
sys.path.insert(0, "DATA_DIR/r380/code")
import ubm, features as F

ds, sub, out = sys.argv[1:4]
R = "DATA_DIR/r380/data/npz/" + ds
TC = -2.03 + 0.25 * np.arange(17)
res = {}
rows = []  # per pulse meta
tms_runs = sorted(glob.glob(f"{R}/{sub}_task-tmseeg*.npz"))
rng = np.random.default_rng(4)


def do_windows(x, starts, key_prefix):
    w = F.prep(F.cut(x, starts))
    emb = ubm.embed(ubm.inputs(x, starts))
    return dict(UBM=emb["UBM"], PERM=emb["PERM"], HAND=F.hand(w), delta=F.delta_power(w), ok=F.ptp_ok(w))


allp = []
for ri, f in enumerate(tms_runs):
    d = np.load(f); x = d["x"]; p = d["pulses"]; mus = d["muscle"]; dur = x.shape[1] / 500
    cond = f.split("task-")[1].replace(".npz", "").replace("tmseeg_acq-", "")
    ipi = np.diff(p)
    prev = np.r_[p[0] if len(p) else np.inf, ipi]  # first pulse: distance from start
    nxt = np.r_[ipi, dur - p[-1] if len(p) else np.inf]
    inb = (p - 4.1 - 1 >= 0) & (p + 4.1 + 1 <= dur) if ds == "ds002094" else (p - 2.03 - 1 >= 0) & (p + 2.3 + 1 <= dur)
    for k in np.where(inb)[0]:
        allp.append((ri, cond, p[k], prev[k], nxt[k], mus[k]))
meta = np.array([(a[0], a[2], a[3], a[4], a[5]) for a in allp], dtype=float)
conds = np.array([a[1] for a in allp])
tc_sel = np.zeros(len(allp), bool)
if ds == "ds002094":
    valid = (meta[:, 2] >= 4.1) & (meta[:, 3] >= 4.1)
    idx = np.where(valid)[0]
    tc_sel[rng.choice(idx, min(150, len(idx)), replace=False)] = True

store = {k: [] for k in ["pre", "post", "post300"]}
tcstore = []
for ri, f in enumerate(tms_runs):
    d = np.load(f); x = d["x"]
    m = meta[:, 0] == ri
    t = meta[m, 1]
    for name, off in [("pre", -2.03), ("post", 0.03), ("post300", 0.30)]:
        store[name].append(do_windows(x, t + off, name))
    if tc_sel[m].any():
        tt = t[tc_sel[m]]
        starts = (tt[:, None] + TC[None, :]).ravel()
        r = do_windows(x, starts, "tc")
        tcstore.append({k: v.reshape(len(tt), 17, *v.shape[1:]) for k, v in r.items()})

save = dict(meta=meta, conds=conds, tc_sel=tc_sel, tc_offsets=TC)
for name, lst in store.items():
    for k in ["UBM", "PERM", "HAND", "delta", "ok"]:
        save[f"{name}_{k}"] = np.concatenate([l[k] for l in lst]) if lst else np.zeros(0)
if tcstore:
    for k in ["UBM", "PERM", "HAND", "delta", "ok"]:
        save[f"tc_{k}"] = np.concatenate([l[k] for l in tcstore])
rest = glob.glob(f"{R}/{sub}_task-rest.npz")
if rest:
    x = np.load(rest[0])["x"]; dur = x.shape[1] / 500
    starts = np.arange(2.0, dur - 4.0, 2.0)
    r = do_windows(x, starts, "rest")
    for k, v in r.items():
        save[f"rest_{k}"] = v
np.savez(out, **save)
print(out, len(meta), int(tc_sel.sum()), len(save.get("rest_ok", [])))
