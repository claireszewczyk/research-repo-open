"""One ds004040 session or one ds006437 recording -> window features.
Usage: python extract_trance.py trance <sub> <ses> <datadir> <outdir>
       python extract_trance.py hyp <sub> <ses> <datadir> <outdir>"""
import sys, os, glob, numpy as np, pandas as pd, mne, torch
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ubcore as U

torch.set_num_threads(int(os.environ.get("NT", "2")))
mode, sub, ses, dd, od = sys.argv[1:6]
out = os.path.join(od, f"{mode}_{sub}_{ses}.npz")
if os.path.exists(out):
    sys.exit(0)
EDGE = 15.0


def windows(t0, t1):
    a, b = t0 + EDGE, t1 - EDGE
    return list(np.arange(a, b - U.WIN + 1e-9, U.WIN))


def load(path):
    raw = mne.io.read_raw_eeglab(path, preload=False, verbose=False)
    raw.pick(U.CH).load_data(verbose=False)
    sd = raw.get_data().std(1)
    return raw, sd


rows = []  # (block_name, condition, block_index, start)
if mode == "trance":
    base = os.path.join(dd, sub, ses, "eeg", f"{sub}_{ses}_task-trance")
    raw, sd = load(base + "_eeg.set")
    ev = pd.read_csv(base + "_events.tsv", sep="\t")
    on = dict(zip(ev.value, ev.onset))
    blocks = []
    for c in ("trance", "rest"):
        for k in (1, 2, 3):
            if f"{c}{k}_start" in on and f"{c}{k}_end" in on:
                blocks.append((on[f"{c}{k}_start"], on[f"{c}{k}_end"], f"{c}{k}", c))
    blocks.sort()
    for bi, (t0, t1, name, c) in enumerate(blocks, 1):
        for s in windows(t0, t1):
            rows.append((name, c, bi, s, t1 - t0))
    recs = [(raw, sd, rows)]
else:  # hypnosis: trance window from hypnotherapy file, baseline from baseline file
    d = os.path.join(dd, sub, ses, "eeg")
    hyp = glob.glob(os.path.join(d, "*task-hypnotherapy_eeg.set"))
    bas = glob.glob(os.path.join(d, "*task-baseline*_eeg.set"))
    recs = []
    if hyp:
        ev = pd.read_csv(hyp[0].replace("_eeg.set", "_events.tsv"), sep="\t")
        col = "value" if "value" in ev else "trial_type"
        first = lambda k: ev.loc[ev[col] == k, "onset"].min() if (ev[col] == k).any() else np.nan
        tI = first("I_pressed")
        tD = first("D_pressed")
        if np.isnan(tD):
            cand = ev.loc[ev[col].isin(["P_pressed", "S_pressed"]) & (ev.onset > (tI if not np.isnan(tI) else -1)), "onset"]
            tD = cand.min() if len(cand) else np.nan
        tA = first("A_pressed")
        if np.isnan(tA):
            tA = first("F_pressed")
        raw, sd = load(hyp[0])
        r = []
        if not (np.isnan(tD) or np.isnan(tA)) and tA > tD:
            r += [("trance", "trance", 2, s, tA - tD) for s in windows(tD, min(tA, raw.times[-1]))]
        if not (np.isnan(tI) or np.isnan(tD)) and tD > tI:
            r += [("induction", "induction", 1, s, tD - tI) for s in windows(tI, tD)]
        recs.append((raw, sd, r))
    if bas:
        raw, sd = load(bas[0])
        recs.append((raw, sd, [("baseline", "rest", 0, s, raw.times[-1]) for s in windows(0, raw.times[-1])]))

parts = []
for raw, sd, r in recs:
    if not r:
        continue
    flat = bool((sd < 0.5e-6).any())
    prepped = U.prep_raw(raw)
    st = [x[3] for x in r]
    F = U.embed(prepped, st)
    M = U.raw_metrics(prepped, st)
    df = pd.DataFrame(r, columns=["block", "cond", "block_index", "start", "block_len"])
    df["gamma"], df["line"], df["alpha_ratio"] = M[:, 0], M[:, 1], M[:, 2]
    df["flat"] = flat
    parts.append((df, F))
if not parts:
    np.savez(out, skip="no windows"); sys.exit(0)
df = pd.concat([p[0] for p in parts], ignore_index=True)
F = {k: np.concatenate([p[1][k] for p in parts]) for k in parts[0][1]}
df["sub"], df["ses"], df["mode"] = sub, ses, mode
df.to_csv(out.replace(".npz", ".csv"), index=False)
np.savez(out, **F)
print(mode, sub, ses, df.groupby("cond").size().to_dict(), "flat" if df.flat.any() else "", flush=True)
