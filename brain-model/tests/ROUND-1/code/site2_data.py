"""Second-site data (addendum Part 2): Vitis vinifera vineyard (Zenodo 16270285) and Phyclops conifer (Zenodo 10557078).

Same mapping as ivy: 1 plant sample = 1 'EEG' sample declared at 200 Hz, a pair of channels at C3/C4,
1,600-sample windows tiling each segment, official processor, segments split at gaps > 60 s.
"""
import glob
import os

import numpy as np
import pandas as pd

import common as C

VIT = "DATA_DIR/data/vitis"
PHY = "DATA_DIR/data/phyclops/phyclops_datasample"
PAIRS = [(0, 1), (2, 3), (4, 5), (6, 7)]


def vitis_weather():
    w = pd.read_excel(f"{VIT}/Export_Hourly_Adorno_-_Cascina_01_01_2023_18_12_2023.xls", engine="xlrd")
    w.columns = ["date", "time", "temp", "rh", "wind_kmh", "lw_est", "lw", "wetbulb", "rain"]
    t = pd.to_datetime(w["date"].astype(str) + " " + w["time"].astype(str), format="%d/%m/%Y %H:%M:%S")
    w = w.set_index(t).drop(columns=["date", "time"])
    return w.apply(pd.to_numeric, errors="coerce").sort_index()


def _segments(f):
    d = pd.read_csv(f, skiprows=2, header=None)
    t = pd.to_datetime(d[9].str.strip() + " " + d[10].str.strip(), format="%m-%d-%y %H:%M:%S")
    v = d.iloc[:, 1:9].astype(float)
    v.index = t
    v = v[~v.index.duplicated()].sort_index().resample("1s").mean().interpolate(limit=60)
    seg_id = v[0 + 1].isna().cumsum()
    ok = v[1].notna()
    for _, seg in v[ok].groupby(seg_id[ok]):
        if len(seg) >= 8000:
            yield seg


def vitis_windows():
    cache = f"{C.CACHE}/vitis.npz"
    if os.path.exists(cache):
        z = np.load(cache, allow_pickle=True)
        return {k: z[k] for k in z.files}
    W = vitis_weather()
    xs, ps, meta = [], [], []
    for f in sorted(glob.glob(f"{VIT}/D24F*.csv")):
        for seg in _segments(f):
            n_win = len(seg) // 1600
            starts = [k * 8.0 for k in range(n_win)]
            for u, (a, b) in enumerate(PAIRS):
                v = seg.iloc[:, [a, b]].values.T
                v = v - v.mean(1, keepdims=True)
                inp = C.preprocess(C.make_raw(v * 1e-6, 200.0, ["C3", "C4"]), starts)
                xs.append(inp["x"].numpy())
                ps.append(inp["channel_positions"].numpy())
                for k in range(n_win):
                    t0, t1 = seg.index[k * 1600], seg.index[k * 1600 + 1599]
                    near = W.loc[t0.floor("h") - pd.Timedelta("1h"): t1.ceil("h") + pd.Timedelta("1h"), "rain"]
                    wide = W.loc[t0.floor("h") - pd.Timedelta("3h"): t1.ceil("h") + pd.Timedelta("3h")]
                    meta.append(dict(unit=u, fname=os.path.basename(f), t0=str(t0), day=str(t0.date()),
                                     rain_all_near=bool(len(near) and (near > 0).all()),
                                     dry_wide=bool(len(wide) and (wide["rain"] == 0).all()),
                                     lw=W.loc[t0.floor("h"): t1.floor("h"), "lw"].max()))
        print(f, len(meta), flush=True)
    m = pd.DataFrame(meta)
    out = dict(x=np.concatenate(xs), pos=np.concatenate(ps), **{c: m[c].values for c in m.columns})
    np.savez(cache, **out)
    return out


def phyclops_windows():
    cache = f"{C.CACHE}/phyclops.npz"
    if os.path.exists(cache):
        z = np.load(cache, allow_pickle=True)
        return {k: z[k] for k in z.files}
    a = np.fromfile(f"{PHY}/xaa.bin", dtype="<u2").astype(np.float64).reshape(-1, 2).T
    n = a.shape[1] // 400
    v = a[:, :n * 400].reshape(2, n, 400).mean(-1)  # 400 Hz -> 1 Hz
    v = v - v.mean(1, keepdims=True)
    n_win = n // 1600
    inp = C.preprocess(C.make_raw(v * 1e-6, 200.0, ["C3", "C4"]), [k * 8.0 for k in range(n_win)])
    start = pd.Timestamp("2023-08-02 10:06")
    t0 = [str(start + pd.Timedelta(seconds=k * 1600)) for k in range(n_win)]
    out = dict(x=inp["x"].numpy(), pos=inp["channel_positions"].numpy(), t0=np.array(t0))
    np.savez(cache, **out)
    return out
