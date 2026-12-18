"""Exploratory second dataset: ds002721 (Daly), 6 most-heard clips, T1 only.
  list                 write the list of (sub, run) files to fetch
  prep <sub> <run>     one run per process: windows, HAND pc8, UBM-base mean + PERM
  cls                  6-way classification, 5-fold GroupKFold, 100-rep null"""
import os, sys, glob, json, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from w6lib import per_channel, processor, ubm_embed, zscore_by, atomic_savez, atomic_json, FS
CLIPS = [303, 332, 340, 306, 355, 360]
EV = "DATA_DIR/w6data/ds002721_events"; RAW = "DATA_DIR/w6data/ds002721"; C2 = "DATA_DIR/w6data/cache/ds2"
RES = "DATA_DIR/ubm-research/w6_music/results"
os.makedirs(C2, exist_ok=True); os.makedirs(RAW, exist_ok=True)


def trials(f):
    e = pd.read_csv(f, sep="\t"); e = e[pd.to_numeric(e.trial_type, errors="coerce").notna()]
    t = e.trial_type.astype(int); return [(float(o), int(c)) for o, c in zip(e.onset[t.isin(CLIPS)], t[t.isin(CLIPS)])]


if sys.argv[1] == "list":
    for f in sorted(glob.glob(f"{EV}/*.tsv")):
        if trials(f): s, r = os.path.basename(f)[:-4].split("_"); print(s, r[3:])
elif sys.argv[1] == "prep":
    import mne; mne.set_log_level("ERROR")
    s, r = sys.argv[2], sys.argv[3]; out = f"{C2}/{s}_run{r}.npz"
    if os.path.exists(out): sys.exit(0)
    raw = mne.io.read_raw_edf(f"{RAW}/{s}_task-run{r}_eeg.edf", preload=True)
    eeg = [c for c in raw.ch_names if c.upper() in [x.upper() for x in "FP1 FP2 F7 F3 Fz F4 F8 T3 C3 Cz C4 T4 T5 P3 Pz P4 T6 O1 O2".split()]]
    raw.pick(eeg); raw.set_montage("standard_1020", match_case=False, on_missing="ignore")
    tr = trials(f"{EV}/{s}_run{r}.tsv"); starts, lab = [], []
    for o, c in tr:
        for d in (0, 4, 8, 12):
            if o + d + 8 <= raw.n_times / raw.info["sfreq"]: starts.append(o + d); lab.append(c)
    xo = processor()(raw, starts=starts, duration=8.0); x = xo["x"].numpy(); pos = xo["channel_positions"][0].numpy()
    h = raw.copy().filter(0.5, 95.0).notch_filter([50.0, 100.0]).resample(FS); H = h.get_data() * 1e6
    W = np.stack([H[:, int(t * FS): int(t * FS) + 1600] for t in starts])
    e1 = ubm_embed(x, pos, "base"); e2 = ubm_embed(x, pos, "base", 7)
    atomic_savez(out, y=np.array(lab), pc8=per_channel(W), ubm=e1["mean"], perm=e2["mean"])
    print(s, r, len(lab), flush=True)
elif sys.argv[1] == "cls":
    from sklearn.linear_model import LogisticRegression
    from sklearn.preprocessing import StandardScaler
    from sklearn.metrics import balanced_accuracy_score
    import lightgbm as lgb
    fs = sorted(glob.glob(f"{C2}/*.npz")); Z = [np.load(f) for f in fs]
    g = np.concatenate([[int(os.path.basename(f)[4:6])] * len(z["y"]) for f, z in zip(fs, Z)])
    y = np.concatenate([z["y"] for z in Z]); A = {k: np.concatenate([z[k].reshape(len(z["y"]), -1) for z in Z]) for k in ("pc8", "ubm", "perm")}
    arms = {"hand": A["pc8"], "handz": zscore_by(A["pc8"], g), "ubm_base_mean": A["ubm"], "ubmz_base_mean": zscore_by(A["ubm"], g), "perm_base_mean": A["perm"]}
    subs = sorted(set(g)); folds = [list(np.random.default_rng(1).permutation(subs)[i::5]) for i in range(5)]
    def cv(X, clf, yy):
        pred = np.zeros(len(yy), int)
        for f in folds:
            te = np.isin(g, f); sc = StandardScaler().fit(X[~te])
            m = (LogisticRegression(C=0.01, max_iter=500) if clf == "lr" else lgb.LGBMClassifier(n_estimators=200, num_leaves=15, learning_rate=0.05,
                 colsample_bytree=0.2, subsample=0.8, subsample_freq=1, min_child_samples=10, max_bin=63, n_jobs=1, verbose=-1))
            pred[te] = m.fit(sc.transform(X[~te]), yy[~te]).predict(sc.transform(X[te]))
        return balanced_accuracy_score(y, pred)  # pooled over participants (most have 1-3 clips)
    out = {"n_windows": int(len(y)), "n_participants": len(subs), "counts": {int(c): int((y == c).sum()) for c in CLIPS}}
    for a, X in arms.items():
        for clf in ("lr", "gbm"): out[f"{a}:{clf}"] = cv(X, clf, y); print(a, clf, out[f"{a}:{clf}"], flush=True)
    best = max([k for k in out if k.startswith("ubm")], key=lambda k: out[k]); a, clf = best.split(":")
    null = []
    for rep in range(100):
        rng = np.random.default_rng(rep); yy = y.copy()
        for s in subs:  # permute clip labels across each participant's trials (trial-level unit)
            m = g == s; u = np.unique(y[m]); p = dict(zip(u, rng.permutation(u))); yy[m] = [p[v] for v in y[m]]
        null.append(cv(arms[a], clf, yy))
    out["null_for"] = best; out["null_mean"] = float(np.mean(null)); out["null_p"] = float((1 + np.sum(np.array(null) >= out[best])) / 101)
    atomic_json(f"{RES}/ds2_results.json", out); print(out)
