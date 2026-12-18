"""Addendum (docs/10_preregistration_addendum.md): per-window signal features for the cheap kills.

One pass over the ivy CSVs, reproducing ivy_windows() segmentation exactly, computing
  - label-blind pop / shift detector features per window (K4-K7)
  - label-blind possible-visit flags per plant-day (K8-K9)
  - preprocessed onset-aligned windows for the timing analysis (K1-K2)
"""
import glob
import json
import os

import numpy as np
import pandas as pd

import common as C
import plants_data as P

OUT = f"{C.CACHE}/kills"
os.makedirs(OUT, exist_ok=True)
TAUS = [-120, -90, -60, -40, -20, 0, 10, 20, 30, 40, 60]


def rain_onsets(W):
    r = W.precip > 0
    dry6 = W.precip.rolling(36).sum().shift(1) == 0
    return [t - pd.Timedelta("10min") for t in W.index[r & dry6]]


def pop_events(x, k):
    """x: 1-Hz channel. Returns list of (t, A, recovered) label-blind."""
    d = x[3:] - x[:-3]
    sig = 1.4826 * np.median(np.abs(d - np.median(d))) + 1e-12
    cand = np.where(np.abs(d) > k * sig)[0]
    ev = []
    i = 0
    while i < len(cand):
        j = i
        while j + 1 < len(cand) and cand[j + 1] - cand[j] <= 30:
            j += 1
        grp = cand[i:j + 1]
        t = grp[np.argmax(np.abs(d[grp]))]
        pre = np.median(x[max(0, t - 30):t]) if t > 0 else x[0]
        A = x[t + 3] - pre
        after = x[t + 4:t + 604]
        rec = bool(len(after) and np.any(np.abs(after - pre) <= 0.5 * abs(A)))
        ev.append((t, A / sig, rec))
        i = j + 1
    return ev


def segments():
    """Yield (plant, fname, seg_df) exactly as in plants_data.ivy_windows."""
    for plant in ["P1", "P2", "P3", "P5"]:
        for f in sorted(glob.glob(f"{P.IVY}/plant/{plant}/*.csv")):
            d = pd.read_csv(f, parse_dates=["datetime"]).dropna()
            if len(d) < 8000:
                continue
            d = d.set_index("datetime")[["CH1", "CH2"]]
            d = d[~d.index.duplicated()].resample("1s").mean()
            d = d.interpolate(limit=60)
            seg_id = d["CH1"].isna().cumsum()
            for _, seg in d[d["CH1"].notna()].groupby(seg_id[d["CH1"].notna()]):
                if len(seg) < 8000:
                    continue
                yield plant, os.path.basename(f), seg


def visit_flags():
    """Label-blind possible-visit flags per (plant, date). Uses raw timestamps and signal only."""
    flags = {}

    def add(plant, day, why):
        flags.setdefault((plant, str(day)), set()).add(why)

    for plant in ["P1", "P2", "P3", "P5"]:
        prev_end, prev_sd = None, None
        for f in sorted(glob.glob(f"{P.IVY}/plant/{plant}/*.csv")):
            d = pd.read_csv(f, parse_dates=["datetime"]).dropna()
            if not len(d):
                continue
            d = d.set_index("datetime")[["CH1", "CH2"]]
            d = d[~d.index.duplicated()].sort_index()
            ts = d.index.to_series()
            # (a) gaps >= 5 min inside the file and between files
            gaps = ts.diff()
            for t_end, g in gaps[gaps >= pd.Timedelta("5min")].items():
                add(plant, (t_end - g).date(), "gap")
                add(plant, t_end.date(), "gap")
            if prev_end is not None and d.index[0] - prev_end >= pd.Timedelta("5min"):
                add(plant, prev_end.date(), "gap")
                add(plant, d.index[0].date(), "gap")
            prev_end = d.index[-1]
            m1 = d.resample("1min").median().interpolate(limit=10)
            # (c2) per-channel robust SD jump between consecutive files
            sd = np.array([1.4826 * np.nanmedian(np.abs(np.diff(m1[c].values))) + 1e-12 for c in ["CH1", "CH2"]])
            if prev_sd is not None and np.any((sd / prev_sd > 5) | (sd / prev_sd < 0.2)):
                add(plant, d.index[0].date(), "scale")
            prev_sd = sd
            # (b) baseline shifts without recovery
            for c in ["CH1", "CH2"]:
                v = m1[c].values
                n = len(v)
                if n < 80:
                    continue
                before = pd.Series(v).rolling(10).median().values           # minutes t-9..t
                after = pd.Series(v[::-1]).rolling(10).median().values[::-1]  # minutes t..t+9
                sh = np.full(n, np.nan)
                sh[10:n - 10] = after[11:n - 9] - before[10:n - 10]
                rsd = 1.4826 * np.nanmedian(np.abs(sh - np.nanmedian(sh))) + 1e-12
                for t in np.where(np.abs(sh) > 10 * rsd)[0]:
                    if t + 60 >= n:
                        continue
                    late = np.nanmedian(v[t + 50:t + 60])
                    if abs(late - before[t]) > 0.5 * abs(sh[t]):
                        add(plant, m1.index[t].date(), "shift")
            # (c1) CH1-CH2 correlation sign flips in consecutive 2-h blocks
            blocks = [b for _, b in m1.groupby(m1.index.floor("2h")) if b.notna().all(axis=1).sum() >= 60]
            r = [np.corrcoef(b["CH1"].dropna(), b["CH2"].dropna())[0, 1] if b.dropna().shape[0] > 10 else np.nan for b in blocks]
            for i in range(1, len(r)):
                if abs(r[i]) > 0.5 and abs(r[i - 1]) > 0.5 and np.sign(r[i]) != np.sign(r[i - 1]):
                    add(plant, blocks[i].index[0].date(), "corrflip")
    return flags


def main():
    d = P.ivy_windows()
    W = P.weather()
    onsets = rain_onsets(W)
    print("onsets", len(onsets), flush=True)
    # ---- pass 1: pops per window at k = 8, plus timing windows
    rows, ev_cache = [], []
    tim_x, tim_p, tim_meta = [], [], []
    wi = 0
    for plant, fname, seg in segments():
        v = seg.values.T
        ev_cache.append((wi, len(seg), v.astype(np.float64).copy()))
        n_win = len(seg) // 1600
        for k in range(n_win):
            assert str(seg.index[k * 1600]) == str(d["t0"][wi + k]), (plant, fname, k)
        wi += n_win
        # timing windows inside this segment
        t_first, t_last = seg.index[0], seg.index[-1]
        starts, meta = [], []
        for T0 in onsets:
            if T0 - pd.Timedelta("3h") < t_first or T0 + pd.Timedelta("1h") > t_last:
                continue
            for tau in TAUS:
                t_end = T0 + pd.Timedelta(minutes=tau)
                i_end = int((t_end - t_first).total_seconds())
                starts.append((i_end - 1600) / 200.0)
                meta.append(dict(plant=plant, fname=fname, onset=str(T0), tau=tau, t0=str(t_first + pd.Timedelta(seconds=i_end - 1600))))
        if starts:
            raw = C.make_raw((v - v.mean(1, keepdims=True)) * 1e-9, 200.0, ["C3", "C4"])
            inp = C.preprocess(raw, starts)
            tim_x.append(inp["x"].numpy())
            tim_p.append(inp["channel_positions"].numpy())
            tim_meta += meta
    assert wi == len(d["t0"]), (wi, len(d["t0"]))

    def per_window(k):
        out = np.zeros((wi, 3))
        for w0, n, v in ev_cache:
            for c in range(2):
                for t, a, r in pop_events(v[c].astype(np.float64), k):
                    w = w0 + t // 1600
                    if t // 1600 >= n // 1600:
                        continue
                    if r:
                        out[w, 0] += 1
                        out[w, 1] += abs(a)
                    else:
                        out[w, 2] += 1
        return out

    k = 8.0
    feats = per_window(k)
    share = (feats[:, 0] > 0).mean()
    cal = {"k_initial": 8.0, "share_initial": float(share)}
    if share < 0.02 or share > 0.60:
        # label-blind recalibration: k so that 20 % of windows contain >= 1 pop
        # share falls as k rises; bisect for share = 0.20
        lo, hi = 0.5, 500.0
        for _ in range(25):
            mid = (lo + hi) / 2
            if (per_window(mid)[:, 0] > 0).mean() > 0.20:
                lo = mid
            else:
                hi = mid
        k = (lo + hi) / 2
        feats = per_window(k)
    cal.update(k_final=k, share_final=float((feats[:, 0] > 0).mean()))
    print("pop calibration", cal, flush=True)
    np.save(f"{OUT}/pop_feats.npy", feats)
    json.dump(cal, open(f"{OUT}/pop_calibration.json", "w"))
    np.savez(f"{OUT}/timing.npz", x=np.concatenate(tim_x), pos=np.concatenate(tim_p))
    pd.DataFrame(tim_meta).to_csv(f"{OUT}/timing_meta.csv", index=False)
    print("timing windows", len(tim_meta), flush=True)
    fl = visit_flags()
    pd.DataFrame([dict(plant=p, day=dd, why=",".join(sorted(w))) for (p, dd), w in fl.items()]).to_csv(f"{OUT}/visit_flags.csv", index=False)
    print("visit flags", len(fl), flush=True)


if __name__ == "__main__":
    main()
