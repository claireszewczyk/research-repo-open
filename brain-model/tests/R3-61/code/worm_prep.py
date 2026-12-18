"""Extract per-worm traces (montage neurons, RIS, ALA) onto a uniform native grid. No outcome computed."""
import numpy as np, pandas as pd, json, os
P = "DATA_DIR/data/worm/worm_data_short.parquet"
OUT = "DATA_DIR/feat/worm/prep"
MONT = ["AVAL", "AVAR", "AIBL", "AIBR", "VB2", "RMED"]  # results/montage.csv
MAP = {"AVAL": "C3", "AVAR": "C4", "AIBL": "F3", "AIBR": "F4", "VB2": "O1", "RMED": "O2"}
KEEP = MONT + ["RIS", "ALA"]
GROUPS = {"n2_let": ("Nichols2017", "N2", 1), "n2_prelet": ("Nichols2017", "N2", 0),
          "npr1_let": ("Nichols2017", "npr1", 1), "npr1_prelet": ("Nichols2017", "npr1", 0),
          "WT_starved": ("Skora2018", "WT", 1), "WT_fasted": ("Skora2018", "WT", 0)}
df = pd.read_parquet(P, filters=[("source_dataset", "in", ["Nichols2017", "Skora2018"])])
df["file"] = df.raw_data_file.str.split("/").str[-1].str.replace(".mat", "", regex=False)
df = df[df.file.isin(GROUPS) & df.is_labeled_neuron.astype(bool) & df.neuron.isin(KEEP)]
rows, stats = [], []
for (f, w), g in df.groupby(["file", "worm"], sort=True):
    src, geno, lab = GROUPS[f]
    g = g.drop_duplicates("neuron", keep="first")
    tr = {}
    for _, r in g.iterrows():
        t = np.asarray(r.original_time_in_seconds, float); x = np.asarray(r.original_calcium_data, float)
        ok = np.isfinite(t)
        t, x = t[ok], x[ok]
        tr[r.neuron] = (t, x)
        stats.append(dict(file=f, worm=w, neuron=r.neuron, n=len(x), frac_nan=float(np.mean(~np.isfinite(x))),
                          mean=float(np.nanmean(x)), sd=float(np.nanstd(x))))
    t0 = max(v[0][0] for v in tr.values()); t1 = min(v[0][-1] for v in tr.values())
    dt = float(np.median(np.concatenate([np.diff(v[0]) for v in tr.values()])))
    grid = np.arange(t0, t1 + 1e-9, dt)
    arr, names = [], []
    for n in KEEP:
        if n not in tr: continue
        t, x = tr[n]
        if np.mean(~np.isfinite(x)) > 0.2: continue
        fin = np.isfinite(x)
        arr.append(np.interp(grid, t[fin], x[fin])); names.append(n)
    wid = f"{src}__{f}__{w}"
    np.savez(f"{OUT}/{wid}.npz", data=np.array(arr), names=np.array(names), dt=dt)
    nm = sum(n in names for n in MONT)
    rows.append(dict(wid=wid, source=src, file=f, genotype=geno, label=lab, dt=dt, n_samples=len(grid),
                     duration_s=len(grid) * dt, n_montage=nm, has_RIS="RIS" in names,
                     included=nm >= 5))
meta = pd.DataFrame(rows); meta.to_csv("DATA_DIR/r3-61/results/worm_inventory.csv", index=False)
pd.DataFrame(stats).to_csv("DATA_DIR/r3-61/results/worm_trace_stats.csv", index=False)
print(meta.groupby(["file"]).agg(n=("wid", "size"), incl=("included", "sum"), ris=("has_RIS", "sum"),
      dur=("duration_s", "median"), dt=("dt", "median")))
s = pd.DataFrame(stats); print(s[["frac_nan", "mean", "sd"]].describe())
