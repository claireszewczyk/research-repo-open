"""Deception Island VSR databases -> 8-s windows centred on labelled segments (Exp 2 and Exp 3)."""
import os
import re

import numpy as np

import common as C

ROOT = "DATA_DIR/data/volcano_vsr/VSR_DBs_@cortes-GRL.18"
DBS = {"1995": "dec.95M.16c", "2009": "dec.09U.4c"}
CLASSES = ["LP", "VT", "NTR"]
SF = 50.0
MIN_LEN = 40.0  # s, so the 33-s highpass FIR fits (Deviation 1: mirror padding)


def read_mlf(db):
    labs, cur = {}, None
    for line in open(f"{ROOT}/{db}.mlf"):
        m = re.match(r'"\*/(.+)\.lab"', line.strip())
        if m:
            cur = m.group(1)
            labs[cur] = []
        elif len(line.split()) == 4:
            s, e, c, _ = line.split()
            labs[cur].append((int(s) / 1e4, int(e) / 1e4, c))  # HTK units of 100 us -> s
    return labs


def mirror_pad(x, min_len):
    n = int(min_len * SF)
    if len(x) >= n:
        return x, 0
    pre = (n - len(x)) // 2
    return np.pad(x, (pre, n - len(x) - pre), mode="symmetric"), pre


def windows(campaign, time_scale=1.0):
    """Returns dict(x, channel_positions) and meta arrays (label, file, campaign, raw_trace)."""
    cache = f"{C.CACHE}/volcano_{campaign}_ts{time_scale}.npz"
    if os.path.exists(cache):
        d = np.load(cache, allow_pickle=True)
        return {k: d[k] for k in d.files}
    db = DBS[campaign]
    xs, ps, ys, fs = [], [], [], []
    for key, segs in read_mlf(db).items():
        path = f"{ROOT}/{db}/raw/{key}.raw"
        if not os.path.exists(path):
            continue
        tr = np.frombuffer(open(path, "rb").read(), dtype="<i2").astype(float)
        tr = tr - tr.mean()
        padded, off = mirror_pad(tr, MIN_LEN * time_scale)
        sf = SF * time_scale
        dur = len(padded) / sf
        raw = C.make_raw(padded[None] * 1e-6, sf, ["Cz"])
        starts = []
        for s, e, c in segs:
            mid = (off / SF + (s + e) / 2) / time_scale
            starts.append(float(np.clip(mid - 4.0, 0, dur - 8.0)))
            ys.append(CLASSES.index(c))
            fs.append(key)
        inp = C.preprocess(raw, starts)
        xs.append(inp["x"].numpy())
        ps.append(inp["channel_positions"].numpy())
    out = dict(x=np.concatenate(xs), pos=np.concatenate(ps), y=np.array(ys), fid=np.array(fs),
               campaign=np.array([campaign] * len(ys)))
    np.savez(cache, **out)
    return out
