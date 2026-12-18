"""Embed everything once (UBM, PERM0-2) and compute HAND. Cached per (set, encoder).
usage: embed.py real <ds>     -> work/<ds>_feats.npz  (orig windows + IAAFT/FT of every seizure window)
       embed.py synth [dry]   -> work/synth_feats.npz"""
import glob
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib  # noqa: E402

ENCS = [None, 0, 1, 2]
ENAME = {None: "ubm", 0: "perm0", 1: "perm1", 2: "perm2"}


def emb_all(x, tag, pos=lib.T7_POS):
    out = {}
    for e in ENCS:
        path = f"{lib.WORK}/emb_{tag}_{ENAME[e]}.npy"
        if os.path.exists(path):
            out[ENAME[e]] = np.load(path)
            continue
        t = time.time()
        z = lib.embed_single(x, e, pos)
        np.save(path + ".tmp.npy", z)
        os.replace(path + ".tmp.npy", path)
        out[ENAME[e]] = z
        print(f"  {tag} {ENAME[e]} {x.shape} {time.time() - t:.0f}s", flush=True)
    path = f"{lib.WORK}/hand_{tag}.npy"
    if os.path.exists(path):
        out["hand"] = np.load(path)
    else:
        h = np.concatenate([lib.hand_features(x[i:i + 4000]) for i in range(0, len(x), 4000)])
        np.save(path + ".tmp.npy", h)
        os.replace(path + ".tmp.npy", path)
        out["hand"] = h
    return out


def real(ds):
    files = sorted(glob.glob(f"{lib.WORK}/{ds}/sub-*.npz"))
    parts = [np.load(f) for f in files]
    parts = [p for p in parts if len(p["y"])]
    meta = {k: np.concatenate([p[k] for p in parts]) for k in ["y", "kind", "run", "start", "ch", "win"]}
    meta["patient"] = np.concatenate([np.repeat(str(p["patient"]), len(p["y"])) for p in parts])
    meta["centre"] = np.concatenate([np.repeat(str(p["centre"]), len(p["y"])) for p in parts])
    x = np.concatenate([p["x"] for p in parts])
    print(ds, "windows", x.shape, "seizure", int(meta["y"].sum()), "patients", len(set(meta["patient"])), flush=True)
    feats = {f"orig_{k}": v for k, v in emb_all(x, f"{ds}_orig").items()}
    sz = np.where(meta["y"] == 1)[0]
    rng = np.random.default_rng(2029)
    xs = lib.iaaft(x[sz], rng)
    feats.update({f"iaaft_{k}": v for k, v in emb_all(xs, f"{ds}_iaaft").items()})
    xf = lib.ft_surrogate(x[sz], rng)
    feats.update({f"ft_{k}": v for k, v in emb_all(xf, f"{ds}_ft").items()})
    lib.atomic_savez(f"{lib.WORK}/{ds}_feats.npz", sz_idx=sz, **meta, **feats)
    print("saved", ds, flush=True)


def synth(dry=False):
    d = np.load(f"{lib.WORK}/synth{'_dry' if dry else ''}.npz")
    tag = "synthdry" if dry else "synth"
    feats = {}
    for v in ["orig", "iaaft", "ft", "shuf", "slopenoise", "rev"]:
        feats.update({f"{v}_{k}": z for k, z in emb_all(d[v], f"{tag}_{v}").items()})
    # Cz position check (UBM only)
    cz = lib.processor()(lib.make_raw(np.random.default_rng(0).standard_normal((1, 200 * 60)), ["Cz"]), starts=[0.0], duration=8.0)["channel_positions"][0, 0].numpy()
    for v in ["orig", "iaaft"]:
        path = f"{lib.WORK}/emb_{tag}_{v}_cz_ubm.npy"
        if not os.path.exists(path):
            np.save(path, lib.embed_single(d[v], None, cz))
        feats[f"{v}cz_ubm"] = np.load(path)
    meta = {k: d[k] for k in ["sig", "level", "seed", "win", "slope"]}
    lib.atomic_savez(f"{lib.WORK}/{tag}_feats.npz", **meta, **feats)
    print("saved", tag, flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "real":
        real(sys.argv[2])
    else:
        synth(len(sys.argv) > 2)
