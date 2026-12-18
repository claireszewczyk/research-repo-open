"""Plant datasets for Exp 1: PhytoNode ivy (1a) and the Madariaga 2024 response library (1b)."""
import glob
import os
import wave

import numpy as np
import pandas as pd

import common as C

IVY = os.environ.get("IVY", "DATA_DIR/data/plants_hedera")
MAD = "DATA_DIR/data/plants_madariaga/data/raw_plants"
WEATHER_COLS = ["wind", "wind_dir", "temp", "rh", "radiation", "precip", "dew", "evap"]


def weather():
    frames = []
    for f in sorted(glob.glob(f"{IVY}/weather/04_weather/*.csv")):
        w = pd.read_csv(f, skiprows=4, header=None, dtype=str)
        is24 = w[1].str.startswith("24:")
        t = pd.to_datetime(w[0] + " " + w[1].str.replace("^24:", "00:", regex=True), format="%d.%m.%Y %H:%M:%S")
        t = t + pd.to_timedelta(is24.astype(int), unit="D")
        vals = {n: pd.to_numeric(w[2 + 8 * k].str.replace(",", "."), errors="coerce") for k, n in enumerate(WEATHER_COLS)}
        frames.append(pd.DataFrame(vals).set_index(t))
    return pd.concat(frames).sort_index()


def ivy_windows():
    """1600-sample windows (1 plant sample = 1 'EEG' sample, declared 200 Hz) with weather summaries."""
    cache = f"{C.CACHE}/ivy.npz"
    if os.path.exists(cache):
        d = np.load(cache, allow_pickle=True)
        return {k: d[k] for k in d.files}
    W = weather()
    xs, ps, meta = [], [], []
    for plant in ["P1", "P2", "P3", "P5"]:
        for f in sorted(glob.glob(f"{IVY}/plant/{plant}/*.csv")):
            d = pd.read_csv(f, parse_dates=["datetime"]).dropna()
            if len(d) < 8000:
                continue
            d = d.set_index("datetime")[["CH1", "CH2"]]
            d = d[~d.index.duplicated()].resample("1s").mean()
            # split at gaps > 60 s; interpolate shorter gaps
            gap = d["CH1"].isna().astype(int).groupby(d["CH1"].notna().cumsum()).transform("sum")
            d = d.interpolate(limit=60)
            seg_id = d["CH1"].isna().cumsum()
            for _, seg in d[d["CH1"].notna()].groupby(seg_id[d["CH1"].notna()]):
                if len(seg) < 8000:  # 40 s declared, for the high-pass FIR
                    continue
                v = seg.values.T
                v = v - v.mean(1, keepdims=True)
                raw = C.make_raw(v * 1e-9, 200.0, ["C3", "C4"])
                n_win = len(seg) // 1600
                starts = [k * 8.0 for k in range(n_win)]
                inp = C.preprocess(raw, starts)
                xs.append(inp["x"].numpy())
                ps.append(inp["channel_positions"].numpy())
                for k in range(n_win):
                    t0, t1 = seg.index[k * 1600], seg.index[k * 1600 + 1599]
                    ww = W.loc[t0:t1]
                    wide = W.loc[t0 - pd.Timedelta("2h"): t1 + pd.Timedelta("2h")]
                    meta.append(dict(plant=plant, fname=os.path.basename(f), t0=str(t0),
                                     month=t0.month, hour=t0.hour + t0.minute / 60,
                                     radiation=ww["radiation"].mean(), precip=ww["precip"].sum(min_count=1),
                                     precip_wide=wide["precip"].sum(min_count=1),
                                     rh=ww["rh"].mean(), temp=ww["temp"].mean()))
    m = pd.DataFrame(meta)
    out = dict(x=np.concatenate(xs), pos=np.concatenate(ps),
               **{c: m[c].values for c in m.columns})
    np.savez(cache, **out)
    return out


def ivy_labels(d):
    """Pre-registered tasks T1-T4 -> dict task -> (mask, y)."""
    m = pd.DataFrame({k: d[k] for k in ["radiation", "precip", "precip_wide", "rh", "temp", "month"]})
    tasks = {}
    day, night = m.radiation > 50, m.radiation < 1
    tasks["T1_light"] = ((day | night).values, day.values.astype(int))
    rain, dry = m.precip > 0, (m.precip_wide == 0)
    tasks["T2_rain"] = ((rain | dry).values & m.precip.notna().values, rain.values.astype(int))
    for name, col in [("T3_humidity", "rh"), ("T4_temperature", "temp")]:
        q = m.groupby("month")[col].transform(lambda s: pd.qcut(s, 3, labels=False, duplicates="drop"))
        tasks[name] = ((q == 0) | (q == 2)).values, (q == 2).values.astype(int)
    return tasks


def read_markers(path):
    t = []
    for line in open(path, encoding="utf-8", errors="ignore"):
        if line.startswith("#") or "," not in line:
            continue
        try:
            t.append(float(line.split(",")[1]))
        except ValueError:
            pass
    return sorted(t)


def madariaga_windows():
    """T5: 8 s pre vs 8 s post each eligible stimulus marker. Real time, 10 kHz -> 200 Hz by the processor."""
    cache = f"{C.CACHE}/madariaga.npz"
    if os.path.exists(cache):
        d = np.load(cache, allow_pickle=True)
        return {k: d[k] for k in d.files}
    xs, ps, ys, groups, species, files = [], [], [], [], [], []
    for ev in sorted(glob.glob(f"{MAD}/**/*-events.txt", recursive=True)):
        wav = ev.replace("-events.txt", ".wav")
        if not os.path.exists(wav):
            continue
        marks = read_markers(ev)
        w = wave.open(wav)
        sf, n = w.getframerate(), w.getnframes()
        a = np.frombuffer(w.readframes(n), dtype="<i2").astype(float)
        if w.getnchannels() > 1:
            a = a.reshape(-1, w.getnchannels())[:, 0]
        dur = n / sf
        use, last = [], -1e9
        for t in marks:
            if t - last >= 16.0 and t >= 8.0 and t + 8.0 <= dur:
                use.append(t)
                last = t
            elif not use and t - last >= 16.0:
                last = t  # first marker not usable still counts as "previous"
        if not use:
            continue
        a = a - a.mean()
        need = int(40 * sf)
        pre_pad = max(0, (need - len(a)) // 2)
        if len(a) < need:
            a = np.pad(a, (pre_pad, need - len(a) - pre_pad), mode="symmetric")
        raw = C.make_raw(a[None] * 1e-6, float(sf), ["Cz"])
        off = pre_pad / sf
        starts = []
        for t in use:
            starts += [off + t - 8.0, off + t]
            ys += [0, 1]
        inp = C.preprocess(raw, starts)
        xs.append(inp["x"].numpy())
        ps.append(inp["channel_positions"].numpy())
        rel = os.path.relpath(os.path.dirname(wav), MAD)
        groups += [rel] * len(starts)
        species += [rel.split("/")[0]] * len(starts)
        files += [os.path.basename(wav)] * len(starts)
    out = dict(x=np.concatenate(xs), pos=np.concatenate(ps), y=np.array(ys), group=np.array(groups),
               species=np.array(species), fid=np.array(files))
    np.savez(cache, **out)
    return out
