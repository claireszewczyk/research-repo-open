"""Window one QuakeFlow year file: P-5 s .. P+3 s, velocity channels only.

Usage: python -I extract.py <year.h5> <net:NC|SC> <out.npz>
Keeps every trace with a P pick, >=5 s pre-P, >=3 s post-P, distance <=150 km,
Z snr >=2, velocity instrument (HH/BH/EH/EL), unit 1e-6m/s. Missing components = NaN.
Magnitude-type filtering and caps are applied later (build_dataset in analysis).
Nothing after P+3 s is stored.
"""
import sys
import h5py
import numpy as np

PRE, POST = 500, 300
VEL = {"HH", "BH", "EH", "EL"}


def main(path, net, out):
    f = h5py.File(path, "r")
    W, rows = [], []
    for ek in f:
        ev = f[ek]
        ea = ev.attrs
        for sk in ev:
            d = ev[sk]
            a = d.attrs
            inst = str(a.get("instrument", ""))
            if inst not in VEL or str(a.get("unit", "")) != "1e-6m/s":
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
            comp = str(a.get("component", "ENZ"))
            snr = np.atleast_1d(a.get("snr", [np.nan])).astype(float)
            if "Z" not in comp:
                continue
            # rows are always E, N, Z (missing components zero-filled); snr is ENZ-ordered
            snr_z = float(snr[2]) if len(snr) == 3 else float(snr[-1])
            if not snr_z >= 2:
                continue
            x = d[:, pidx - PRE: pidx + POST].astype(np.float64)
            w = np.full((3, PRE + POST), np.nan, np.float32)
            for ci, cname in enumerate("ENZ"):
                if cname in comp:
                    w[ci] = x[ci]
            z = w[2]
            if not np.all(np.isfinite(z)) or np.all(z == 0):
                continue
            for ci in range(3):
                if np.isfinite(w[ci]).all() and np.all(w[ci] == 0):
                    w[ci] = np.nan
            ncomp = int(sum(np.isfinite(w[ci]).all() for ci in range(3)))
            W.append(w)
            rows.append((str(ea["event_id"]), str(ea["event_time"]), float(ea["magnitude"]),
                         str(ea["magnitude_type"]).strip(), float(ea["depth_km"]),
                         float(ea["latitude"]), float(ea["longitude"]),
                         f'{a["network"]}.{a["station"]}', inst, dist, snr_z, ncomp, net))
    cols = ["event_id", "event_time", "mag", "mag_type", "depth_km", "ev_lat", "ev_lon",
            "station", "instrument", "distance_km", "snr_z", "ncomp", "net"]
    meta = {c: np.array([r[i] for r in rows]) for i, c in enumerate(cols)}
    W = np.stack(W) if W else np.zeros((0, 3, PRE + POST), np.float32)
    tmp = out + ".tmp.npz"
    np.savez_compressed(tmp, W=W, **meta)
    import os
    os.replace(tmp, out)
    print(f"{path}: {len(W)} traces kept from {len(f)} events", flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:4])
