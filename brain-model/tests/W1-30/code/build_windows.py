"""Build fixed-band V(q) curves + labels for one HUST cell or for all Aalborg cells.

Usage:
  build_windows.py hust <cell_id> <zip> <outdir>
  build_windows.py aalborg <rpt_dir> <outdir>
  build_windows.py synth <outdir>            (dry run: fake cells, same format)

Output: one npz per cell with, for each variant, curves (N, G) in volts and a validity mask,
plus soh, cycle index, DUR (s, raw "file length" of the whole charge), Q0.
Variants (pre-registered): main=[0.10,0.60]x64, k2=[0.05,0.45]x64, k5=[0.10,0.60]x32.
"""
import io, json, os, sys, zipfile
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
VARIANTS = {"main": (0.10, 0.60, 64), "k2": (0.05, 0.45, 64), "k5": (0.10, 0.60, 32)}


def curve_on_grid(q, v, lo, hi, n):
    q = np.asarray(q, float); v = np.asarray(v, float)
    order = np.argsort(q, kind="stable"); q, v = q[order], v[order]
    q, idx = np.unique(q, return_index=True); v = v[idx]
    if len(q) < 5 or q[0] > lo or q[-1] < hi:
        return None
    return np.interp(np.linspace(lo, hi, n), q, v)


def save_atomic(path, **arrays):
    tmp = path + ".tmp.npz"
    np.savez_compressed(tmp, **arrays)
    os.replace(tmp, path)


def pack(cell, lab, segs, soh, cyc, dur, q0, out, extra_meta=None):
    """segs: list of (q, v) per window."""
    arrays = dict(soh=np.array(soh, float), cycle=np.array(cyc, float), dur=np.array(dur, float),
                  q0=np.array(q0, float), cell=np.array(cell), lab=np.array(lab))
    for name, (lo, hi, n) in VARIANTS.items():
        C = np.full((len(segs), n), np.nan); ok = np.zeros(len(segs), bool)
        for i, (q, v) in enumerate(segs):
            c = curve_on_grid(q, v, lo, hi, n)
            if c is not None:
                C[i] = c; ok[i] = True
        arrays[f"curve_{name}"] = C; arrays[f"ok_{name}"] = ok
    if extra_meta:
        arrays["meta"] = np.array(json.dumps(extra_meta))
    save_atomic(os.path.join(out, f"{lab}_{cell}.npz"), **arrays)
    return {k: int(arrays[f"ok_{k}"].sum()) for k in VARIANTS} | {"n": len(segs)}


# ---------------------------------------------------------------- HUST
def build_hust(cell, zpath, out):
    import safepkl
    with zipfile.ZipFile(zpath) as z:
        raw = z.read(f"our_data/{cell}.pkl")
    tmp = os.path.join(out, f".{cell}.pkl")
    open(tmp, "wb").write(raw); del raw
    d = safepkl.load(tmp)[cell]; os.remove(tmp)
    dq = {int(k): float(v) for k, v in d["dq"].items()}
    first = sorted(dq)[:10]
    q0 = float(np.median([dq[k] for k in first]))
    segs, soh, cyc, dur, dropped = [], [], [], [], {"soh_range": 0, "no_cc": 0}
    for c in sorted(d["data"]):
        if int(c) % 10 != 0:
            continue
        df = d["data"][c]
        s = dq.get(int(c), np.nan) / q0
        if not (0.5 <= s <= 1.05):
            dropped["soh_range"] += 1; continue
        st = df["Status"].astype(str)
        cc = df[st == "Constant current charge"]
        ch = df[st.str.contains("charge") & ~st.str.contains("discharge")]
        if len(cc) < 5:
            dropped["no_cc"] += 1; continue
        qmah = cc["Capacity (mAh)"].to_numpy(float)
        segs.append(((qmah - qmah[0]) / q0, cc["Voltage (V)"].to_numpy(float)))
        t = ch["Time (s)"].to_numpy(float)
        dur.append(t.max() - t.min()); soh.append(s); cyc.append(int(c))
    return pack(cell, "hust", segs, soh, cyc, dur, [q0] * len(soh), out, dropped)


# ---------------------------------------------------------------- Aalborg
def runs(I, t, lo, hi, min_dur):
    """Contiguous runs with lo <= I <= hi lasting > min_dur s -> list of (i0, i1) inclusive."""
    m = (I >= lo) & (I <= hi)
    out = []; i = 0; n = len(I)
    while i < n:
        if m[i]:
            j = i
            while j + 1 < n and m[j + 1]:
                j += 1
            if t[j] - t[i] > min_dur:
                out.append((i, j))
            i = j + 1
        else:
            i += 1
    return out


def charge_end(I, i1):
    """End of the whole charge (CC + following CV): first sample after i1 with |I| < 0.5 A or I < 0."""
    k = i1
    while k + 1 < len(I) and I[k + 1] > 0.5:
        k += 1
    return k


def parse_rpt(path):
    import pandas as pd
    df = pd.read_csv(path)
    t = df["Time"].to_numpy(float); I = df["Current"].to_numpy(float); V = df["Voltage"].to_numpy(float)
    res = {}
    # Deviation D2: capacity = the C/4 discharge that follows the first full C/4 charge
    # (the first C/4 discharge starts from whatever SOC the cell arrived at, so it is not a capacity).
    dis = runs(I, t, -46, -44, 5000)
    chg4 = runs(I, t, 44, 46, 5000)
    if dis and chg4:
        after = [r for r in dis if r[0] > chg4[0][1]]
        if after:
            i0, i1 = after[0]
            res["cap_ah"] = float(-np.trapezoid(I[i0:i1 + 1], t[i0:i1 + 1]) / 3600)
    for name, lo, hi, md in (("c2", 88, 92, 1000), ("c4", 44, 46, 5000)):
        r = runs(I, t, lo, hi, md)
        if r:
            i0, i1 = r[0]
            ah = np.concatenate([[0], np.cumsum(np.diff(t[i0:i1 + 1]) * (I[i0:i1] + I[i0 + 1:i1 + 1]) / 2)]) / 3600
            k = charge_end(I, i1)
            res[name] = (ah, V[i0:i1 + 1], float(t[k] - t[i0]))
    return res


def build_aalborg(rdir, out):
    files = sorted(f for f in os.listdir(rdir) if f.endswith("_RPT.csv"))
    cells = sorted({f.split("_")[0] for f in files})
    summary = {}
    for cell in cells:
        rows = []
        for f in sorted(x for x in files if x.startswith(cell + "_")):
            rnd = int(f.split("_")[1].replace("Round", ""))
            rows.append((rnd, parse_rpt(os.path.join(rdir, f))))
        rows.sort()
        r0 = [r for r in rows if r[0] == 0 and "cap_ah" in r[1]]
        q0 = r0[0][1]["cap_ah"]
        for seg in ("c2", "c4"):
            segs, soh, cyc, dur, drop = [], [], [], [], {"no_label": 0, "no_seg": 0, "soh_range": 0}
            for rnd, r in rows:
                if "cap_ah" not in r:
                    drop["no_label"] += 1; continue
                if seg not in r:
                    drop["no_seg"] += 1; continue
                s = r["cap_ah"] / q0
                if not (0.5 <= s <= 1.05):
                    drop["soh_range"] += 1; continue
                ah, v, du = r[seg]
                segs.append((ah / q0, v)); soh.append(s); cyc.append(rnd); dur.append(du)
            summary[f"{cell}_{seg}"] = pack(cell, f"aalborg{seg}", segs, soh, cyc, dur, [q0] * len(soh), out,
                                            drop | {"q0_ah": q0})
    return summary


# ---------------------------------------------------------------- synthetic dry run
def build_synth(out, n_cells=12, seed=0):
    rng = np.random.default_rng(seed)
    summ = {}
    for lab, nc, rate in (("hust", n_cells, 5.0), ("aalborgc2", 3, 0.5), ("aalborgc4", 3, 0.25)):
        for ci in range(nc):
            n = 60 if lab == "hust" else 50
            soh = np.linspace(1.0, rng.uniform(0.75, 0.9), n) + rng.normal(0, 0.003, n)
            segs, dur = [], []
            for s in soh:
                q = np.linspace(0, 0.75, 120 if lab == "hust" else 2000)
                v = 3.3 + 0.02 * rate + 0.05 * q + 0.03 * np.tanh((q - 0.5 * s) * 20) + 0.2 * np.exp((q - 0.95 * s) * 25)
                v += rng.normal(0, 0.0005, len(q))
                segs.append((q, v)); dur.append(3600 * s / rate)
            summ[f"{lab}{ci}"] = pack(f"s{ci}", lab, segs, soh, np.arange(n) * 10, dur, [1.0] * n, out)
    return summ


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "hust":
        print(json.dumps({sys.argv[2]: build_hust(sys.argv[2], sys.argv[3], sys.argv[4])}))
    elif mode == "aalborg":
        print(json.dumps(build_aalborg(sys.argv[2], sys.argv[3])))
    elif mode == "synth":
        print(json.dumps(build_synth(sys.argv[2])))
