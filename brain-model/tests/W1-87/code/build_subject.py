"""Build windows + embeddings + HAND for one subject, in its own process.
usage: python build_subject.py <dataset> <subject> <datadir> <outdir>
Writes <outdir>/<dataset>/<subject>.npz atomically. Skips if it exists."""
import os, sys, json
import numpy as np
import mne
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C

mne.set_log_level("ERROR")
ds, sub, datadir, outdir = sys.argv[1:5]
out = os.path.join(outdir, ds, f"{sub}.npz")
if os.path.exists(out):
    print("exists", out); sys.exit(0)

EGI = {"E22": "Fp1", "E9": "Fp2", "E24": "F3", "E124": "F4", "E33": "F7", "E122": "F8", "E11": "Fz",
       "E36": "C3", "E104": "C4", "E45": "T7", "E108": "T8", "E52": "P3", "E92": "P4", "E58": "P7",
       "E96": "P8", "E62": "Pz", "E70": "O1", "E83": "O2"}
GROUP = {"ds004635": "infant", "synthDrug": "drugstudy", "ds005106": "infant", "ds004577": "infant", "ds003825": "adult", "ds004148": "adult",
         "synthA_inf": "infant", "synthA_ad": "adult", "synthB_inf": "infant", "synthB_ad": "adult"}
PAIR = {"ds004635": "B", "synthDrug": "D", "ds005106": "A", "ds003825": "A", "ds004577": "X", "ds004148": "B",
        "synthA_inf": "A", "synthA_ad": "A", "synthB_inf": "B", "synthB_ad": "B"}


def synth_raw(kind, seed, dur=300.0):
    """Fake EEG: infants = theta-rich, little alpha; adults = posterior alpha. Device differs by pair."""
    rng = np.random.default_rng(seed)
    sf = 500.0 if kind.startswith("synthA") else 250.0
    n = int(dur * sf); t = np.arange(n) / sf
    X = np.cumsum(rng.standard_normal((18, n)), 1); X -= X.mean(1, keepdims=True)
    X = mne.filter.filter_data(X, sf, 0.5, None, verbose=False) * 0.3
    X += rng.standard_normal((18, n))
    age = float(rng.uniform(5, 12)) if "inf" in kind else 30.0
    if "inf" in kind:
        amp_a, f_a, amp_t = 0.3 + 0.08 * (age - 5), 6.0 + 0.2 * (age - 5), 2.0
    else:
        amp_a, f_a, amp_t = 2.5, 10.0, 0.6
    occ = np.array([1.0 if c in ("O1", "O2", "P7", "P8", "Pz", "P3", "P4") else 0.3 for c in C.CHANNELS])
    env = 1 + 0.5 * np.sin(2 * np.pi * 0.1 * t + rng.uniform(0, 6))
    X += occ[:, None] * amp_a * env * np.sin(2 * np.pi * f_a * t + rng.uniform(0, 6))
    X += amp_t * np.sin(2 * np.pi * 5.0 * t + rng.uniform(0, 6))[None] * rng.uniform(0.5, 1, (18, 1))
    if kind.startswith("synthA"):
        X += 0.4 * np.sin(2 * np.pi * 50 * t)  # device signature
    X *= (40e-6 if "inf" in kind else 10e-6) / X.std()
    raw = mne.io.RawArray(X, mne.create_info(C.CHANNELS, sf, "eeg"), verbose=False)
    return raw, age


def segments():
    """Yield (condition, raw_harmonised_cropped, age, meta)."""
    p = lambda *a: os.path.join(datadir, ds, *a)
    if ds == "synthDrug":  # H4 dry-run: placebo = adult; drug = adult with alpha halved and more theta
        import zlib
        seed = zlib.crc32(f"{ds}{sub}".encode())
        rp, _ = synth_raw("synthB_ad", seed); yield "placebo", C.harmonise(rp), 30.0, {}
        rd, _ = synth_raw("synthB_ad", seed + 1)
        X = rd.get_data(); sf = rd.info["sfreq"]
        a = mne.filter.filter_data(X, sf, 8, 13, verbose=False); X = X - 0.5 * a
        X += 0.5 * X.std() * np.sin(2 * np.pi * 6 * np.arange(X.shape[1]) / sf)
        yield "drug", C.harmonise(mne.io.RawArray(X, rd.info, verbose=False)), 30.0, {}
        return
    if ds.startswith("synth"):
        import zlib; raw, age = synth_raw(ds, zlib.crc32(f"{ds}{sub}".encode()))
        h = C.harmonise(raw)
        yield "main", h, age, {}
        if GROUP[ds] == "adult":
            yield "bs", C.bandstop_alpha(h), age, {}
            if ds == "synthB_ad":
                yield "ec", C.harmonise(synth_raw("synthA_ad", 7 + int(sub[1:]))[0]), age, {}
        return
    if ds == "ds005106":
        import pandas as pd
        raw = mne.io.read_raw_eeglab(p(sub, "eeg", f"{sub}_task-fix_eeg.set"), preload=True)
        ev = pd.read_csv(p(sub, "eeg", f"{sub}_task-fix_events.tsv"), sep="\t")
        parts = pd.read_csv(p("participants.tsv"), sep="\t").set_index("participant_id")
        on = ev["onset"].astype(float)
        t0, t1 = float(on.min()), min(float(on.max()) + 1.0, raw.times[-1])
        h = C.harmonise(raw.crop(t0, t1))
        yield "main", h, float(parts.loc[sub, "age_months"]), {"t0": t0, "t1": t1}
    elif ds == "ds004635":
        import pandas as pd
        raw = mne.io.read_raw_eeglab(p(sub, "eeg", f"{sub}_task-resting_eeg.set"), preload=False)
        raw.pick([c for c in EGI]); raw.load_data(); raw.rename_channels(EGI)
        ev = pd.read_csv(p(sub, "eeg", f"{sub}_task-resting_events.tsv"), sep="\t").sort_values("onset")
        parts = pd.read_csv(p("participants.tsv"), sep="\t").set_index("participant_id")
        segs, cur = [], None
        for _, r in ev.iterrows():
            if r["value"] == "bgin":
                cur = float(r["onset"])
            elif r["value"] == "TRSP" and cur is not None:
                segs.append((cur, float(r["onset"]))); cur = None
        h = C.harmonise(raw)
        yield "main", h, float(parts.loc[sub, "Age"]), {"segments": segs}
    elif ds == "ds003825":
        raw = mne.io.read_raw_brainvision(p(sub, f"{sub}_task-rsvp_eeg.vhdr"), preload=True)
        h = C.harmonise(raw)
        yield "main", h, np.nan, {}
        yield "bs", C.bandstop_alpha(h), np.nan, {}
    elif ds == "ds004577":
        import pandas as pd
        ses = sorted(os.listdir(p(sub)))[0]
        base = p(sub, ses, "eeg", f"{sub}_{ses}_task-EEG")
        ev = pd.read_csv(base + "_events.tsv", sep="\t")
        raw = mne.io.read_raw_edf(base + "_eeg.edf", preload=True)
        end = raw.times[-1]
        eo = ev[ev.trial_type == "eyes_open"].onset.astype(float).tolist()
        ec = ev[ev.trial_type == "eyes_closed"].onset.astype(float).tolist()
        others = sorted(ev.onset.astype(float).tolist() + [end])
        if eo:
            t0 = eo[0]; t1 = min([o for o in others if o > t0 + 1e-6] + [end])
            if t1 - t0 >= 24:
                yield "main", C.harmonise(raw.copy().crop(t0, t1)), np.nan, {"t0": t0, "t1": t1, "ses": ses}
        if ec:
            t0 = ec[0]; t1 = min([o for o in others if o > t0 + 1e-6] + [end, t0 + 240])
            if t1 - t0 >= 24:
                yield "ec", C.harmonise(raw.copy().crop(t0, t1)), np.nan, {"t0": t0, "t1": t1, "ses": ses}
    elif ds == "ds004148":
        for cond, task in (("main", "eyesopen"), ("ec", "eyesclosed")):
            f = p(sub, "ses-session1", "eeg", f"{sub}_ses-session1_task-{task}_eeg.vhdr")
            raw = mne.io.read_raw_brainvision(f, preload=True)
            h = C.harmonise(raw)
            yield cond, h, np.nan, {}
            if cond == "main":
                yield "bs", C.bandstop_alpha(h), np.nan, {}


arrs = {k: [] for k in ("ubm", "perm", "hand", "clampfrac", "cond", "start")}
age = np.nan; metas = {}
for cond, h, age, meta in segments():
    if "segments" in meta:
        allst = [s for a, b in meta["segments"] for s in C.window_starts(a, min(b, h.times[-1]), maxwin=10**6)]
        idx = np.round(np.linspace(0, len(allst) - 1, min(C.MAXWIN, len(allst)))).astype(int) if allst else []
        starts = [allst[i] for i in idx]
    else:
        starts = C.window_starts(0.0, h.times[-1])
    if len(starts) < 1:
        continue
    e = C.embed(h, starts)
    xw = C.cut_windows(h, starts)
    arrs["ubm"].append(e["ubm"]); arrs["perm"].append(e["perm"])
    arrs["clampfrac"].append(e["clampfrac"]); arrs["hand"].append(C.hand_features(xw))
    arrs["cond"] += [cond] * len(starts); arrs["start"] += starts
    metas[cond] = meta
    print(ds, sub, cond, len(starts), "windows", flush=True)
if not arrs["cond"]:
    C.save_atomic(out, empty=np.array(1)); sys.exit(0)
C.save_atomic(out, ubm=np.concatenate(arrs["ubm"]), perm=np.concatenate(arrs["perm"]),
              hand=np.concatenate(arrs["hand"]), clampfrac=np.concatenate(arrs["clampfrac"]),
              cond=np.array(arrs["cond"]), start=np.array(arrs["start"]),
              dataset=np.array(ds), subject=np.array(sub), group=np.array(GROUP[ds]),
              pair=np.array(PAIR[ds]), age=np.array(age), meta=np.array(json.dumps(metas)))
print("saved", out)
