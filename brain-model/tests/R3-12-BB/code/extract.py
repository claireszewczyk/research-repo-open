"""Window one QuakeFlow year file: P-5 s .. P+3 s, broadband HH velocity only.

Usage: python -I extract.py <year.h5> <net:NC|SC> <out.npz>
Keeps every HH trace (unit 1e-6m/s) with a P pick, >=5 s pre-P, >=3 s post-P,
epicentral distance <=150 km, Z snr >=2, all three components finite and non-zero.
Nothing after P+3 s is stored. Magnitude-type filtering happens in analysis.
Adapted from R3-12 code/extract.py (HH only, 3 components required).
"""
import os
import sys

import h5py
import numpy as np

PRE, POST = 500, 300


def main(path, net, out):
    f = h5py.File(path, "r")
    W, rows = [], []
    nev = 0
    for ek in f:
        ev = f[ek]
        ea = ev.attrs
        nev += 1
        for sk in ev:
            d = ev[sk]
            a = d.attrs
            inst = str(a.get("instrument", "")) or sk.rsplit(".", 1)[-1]
            if inst != "HH":
                continue
            if str(a.get("unit", "")) != "1e-6m/s":
                continue
            pt = [str(x) for x in np.atleast_1d(a.get("phase_type", []))]
            if "P" not in pt:
                continue
            pidx = int(np.atleast_1d(a["phase_index"])[pt.index("P")])
            if pidx - PRE < 0 or pidx + POST > d.shape[1]:
                continue
            dist = float(a["distance_km"])
            if not dist <= 150:
                continue
            snr = np.atleast_1d(a.get("snr", [np.nan])).astype(float)
            snr_z = float(snr[2]) if len(snr) == 3 else float(snr[-1])
            if not snr_z >= 2:
                continue
            x = d[:, pidx - PRE: pidx + POST].astype(np.float32)
            if x.shape[0] != 3 or not np.isfinite(x).all() or np.any(np.all(x == 0, axis=1)):
                continue
            W.append(x)
            rows.append((str(ea["event_id"]), str(ea["event_time"]), float(ea["magnitude"]),
                         str(ea["magnitude_type"]).strip(), float(ea["depth_km"]),
                         f'{a["network"]}.{a["station"]}', dist, snr_z, net))
    cols = ["event_id", "event_time", "mag", "mag_type", "depth_km", "station", "distance_km", "snr_z", "net"]
    meta = {c: np.array([r[i] for r in rows]) for i, c in enumerate(cols)}
    W = np.stack(W) if W else np.zeros((0, 3, PRE + POST), np.float32)
    tmp = out + ".tmp.npz"
    np.savez_compressed(tmp, W=W, **meta)
    os.replace(tmp, out)
    print(f"{path}: {len(W)} HH traces kept from {nev} events", flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:4])
