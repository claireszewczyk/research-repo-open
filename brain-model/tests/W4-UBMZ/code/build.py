"""build.py <ds> <unit> | <ds> list : one fresh process per night (resumable, atomic).
Per night: downloads the PSG + scoring from s3.amazonaws.com/openneuro.org, picks F3 F4 C3 C4 O1 O2 (as W4 / CHECK
home-turf sleep), and for the UNION of three epoch sets computes
  - token-mean embeddings: UBM-small, UBM-base, PERM-base (seed 7), two 8-s windows at onset+7 and onset+15 s, averaged (W4 readout)
  - HAND (W4 / CHECK home-turf, unchanged) on onset+7..+23 s
  - EXG: HAND per-channel block on the two EOG channels + one chin EMG (kill test only)
Epoch sets (flags saved; analysis decides which windows z-score statistics come from):
  eval  : <= 40 epochs per stage W/N1/N2/N3/REM (rng = crc32(ds/unit)), exactly the W4 sampling rule  -> scored windows
  hour  : every 30-s epoch whose onset lies in the first 3600 s of the scored record (label-free)
  night : 100 epochs evenly spaced over the whole scored record (label-free)
Writes WORK/<ds>/<unit>.npz. Deletes the downloaded raw files afterwards."""
import glob, os, re, shutil, subprocess, sys, zlib, datetime as dt
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib  # noqa: E402
import mne  # noqa: E402
mne.set_log_level("ERROR")
S3 = "https://s3.amazonaws.com/openneuro.org"
DL = f"{lib.DATA}/dl"
ENCODERS = [("ubm_s", "small", None), ("ubm_b", "base", None), ("perm_b", "base", lib.PERM_SEED)]
STAGE7181 = {"W": 0, "N1": 1, "N2": 2, "N3": 3, "REM": 4}
STAGE5207 = {1: 0, 3: 1, 4: 2, 5: 3, 2: 4}  # Surrey code: 1 W, 2 REM, 3 N1, 4 N2, 5 N3 (ntlab_create_scoringfile_tsv.py)
PICK = {"ds007181": dict(eeg={"F3-M2": "F3", "F4-M1": "F4", "C3-M2": "C3", "C4-M1": "C4", "O1-M2": "O1", "O2-M1": "O2"},
                         exg=["E1-M2", "E2-M2", "Chin 1-Chin 2"]),
        "ds005207": dict(eeg={"F3:A2": "F3", "F4:A1": "F4", "C3:A2": "C3", "C4:A1": "C4", "O1:A2": "O1", "O2:A1": "O2"},
                         exg=["EOG1:A2", "EOG2:A1", "EMG1:EMG3"])}
N_EVAL, HOUR_S, N_NIGHT, MAX_SF = 40, 3600.0, 100, 256.0


def keys(ds):
    return [l.split("\t")[0] for l in open(f"DATA_DIR/w5/meta/s3_{ds}.tsv")]


def units(ds):
    if ds == "ds007181":
        return sorted({re.search(r"(sub-\d+)", k).group(1) for k in keys(ds) if k.endswith("acq-PSG_events.tsv")})
    ks = keys(ds)
    return sorted({re.search(r"sourcedata/(sub-\d+)/", k).group(1) for k in ks if re.search(r"sourcedata/sub-\d+/ses-001/VAL\d+_psg\.edf$", k)}
                  & {re.search(r"sourcedata/(sub-\d+)/", k).group(1) for k in ks if k.endswith("_Sleep profile_psg.txt")})


def fetch(key, dest):
    if not os.path.exists(dest):
        subprocess.run(["curl", "-sfS", "--retry", "4", "-o", dest + ".part", f"{S3}/{key.replace(' ', '%20')}"], check=True)
        os.replace(dest + ".part", dest)
    return dest


def load_night(ds, unit, d):
    """-> raw (EEG 6 ch + EXG 3 ch, <=256 Hz), epochs DataFrame(onset [s from raw start], y [0-4 or -1])."""
    if ds == "ds007181":
        base = f"{ds}/{unit}/eeg/{unit}_task-sleep_acq-PSG"
        edf = fetch(base + "_eeg.edf", f"{d}/psg.edf"); ev = pd.read_csv(fetch(base + "_events.tsv", f"{d}/ev.tsv"), sep="\t")
        ep = pd.DataFrame(dict(onset=ev.onset.astype(float), y=ev.stage.map(STAGE7181).fillna(-1).astype(int)))
        raw = mne.io.read_raw_edf(edf, include=list(PICK[ds]["eeg"]) + PICK[ds]["exg"], preload=True)
    else:
        ks = keys(ds)
        ke = [k for k in ks if re.search(rf"sourcedata/{unit}/ses-001/VAL\d+_psg\.edf$", k)][0]
        kp = [k for k in ks if k.startswith(f"{ds}/sourcedata/{unit}/") and k.endswith("_Sleep profile_psg.txt")][0]
        edf = fetch(ke, f"{d}/psg.edf"); prof = open(fetch(kp, f"{d}/profile.txt"), errors="replace").read().splitlines()
        hdr = mne.io.read_raw_edf(edf, preload=False).ch_names
        if "F3:A2" not in hdr and "F3:M2" in hdr:  # D1: sub-019/026 use M1/M2 + E1/E2 names for the same montage
            ren = {a.replace("A1", "M1").replace("A2", "M2"): b for a, b in PICK[ds]["eeg"].items()}
            ren.update({"E1:M2": "EOG1:A2", "E2:M1": "EOG2:A1"})
            raw = mne.io.read_raw_edf(edf, include=list(ren) + ["EMG1:EMG3"], preload=True)
            raw.rename_channels({k: (v if k.startswith("E") else [a for a, b in PICK[ds]["eeg"].items() if b == v][0]) for k, v in ren.items()})
        else:
            raw = mne.io.read_raw_edf(edf, include=list(PICK[ds]["eeg"]) + PICK[ds]["exg"], preload=True)
        t0 = raw.info["meas_date"].replace(tzinfo=None)
        rows = []
        d0 = dt.datetime.strptime([l for l in prof if l.startswith("Start Time:")][0].split(": ", 1)[1].strip(), "%d/%m/%Y %H:%M:%S")
        prev = None
        for line in prof:
            m = re.match(r"(\d\d\.\d\d\.\d{4} \d\d:\d\d:\d\d),000; ?(.+)$", line.strip())
            m2 = re.match(r"(\d\d:\d\d:\d\d),000; ?(.+)$", line.strip())  # D2: sub-004 profile has times without dates
            if m or m2:
                if m:
                    t = dt.datetime.strptime(m.group(1), "%d.%m.%Y %H:%M:%S")
                else:
                    m = m2; t = dt.datetime.combine(d0.date(), dt.datetime.strptime(m.group(1), "%H:%M:%S").time())
                    while prev is not None and t < prev:
                        t += dt.timedelta(days=1)
                prev = t
                lab = m.group(2).strip()
                y = {"Wake": 0, "N1": 1, "N2": 2, "N3": 3, "N4": 3, "REM": 4}.get(lab, -1)
                rows.append(((t - t0).total_seconds(), y))
        ep = pd.DataFrame(rows, columns=["onset", "y"])
    if raw.info["sfreq"] > MAX_SF:  # memory: 1024 Hz nights -> 256 Hz (anti-aliased); UBM/HAND resample to 200 Hz anyway
        raw.resample(MAX_SF)
    dur = raw.n_times / raw.info["sfreq"]
    ep = ep[(ep.onset >= 0) & (ep.onset + 30 <= dur)].sort_values("onset").reset_index(drop=True)
    return raw, ep


def choose(ds, unit, ep):
    rng = np.random.default_rng(zlib.crc32(f"{ds}/{unit}".encode()))
    keep = []
    for s, g in ep[ep.y >= 0].groupby("y"):
        keep += list(rng.choice(g.index.values, min(N_EVAL, len(g)), replace=False))
    ev = np.zeros(len(ep), bool); ev[keep] = True
    hr = (ep.onset.values - ep.onset.values[0]) < HOUR_S
    nt = np.zeros(len(ep), bool); nt[np.unique(np.round(np.linspace(0, len(ep) - 1, N_NIGHT)).astype(int))] = True
    return ev, hr, nt


def build(ds, unit):
    out = f"{lib.WORK}/{ds}/{unit}.npz"
    os.makedirs(os.path.dirname(out), exist_ok=True)
    if os.path.exists(out):
        print("exists", out); return
    d = f"{DL}/{ds}_{unit}"; os.makedirs(d, exist_ok=True)
    raw_all, ep = load_night(ds, unit, d)
    ev, hr, nt = choose(ds, unit, ep)
    U = np.where(ev | hr | nt)[0]
    on = ep.onset.values[U]
    eeg = raw_all.copy().pick(list(PICK[ds]["eeg"])).rename_channels(PICK[ds]["eeg"])
    eeg.reorder_channels(lib.SLEEP_CH); eeg.set_channel_types({c: "eeg" for c in lib.SLEEP_CH}); eeg.set_montage("standard_1005")
    res = dict(y=ep.y.values[U].astype(int), onset=on, is_eval=ev[U], is_hour=hr[U], is_night=nt[U],
               n_epochs_record=np.array(len(ep)), stage_counts_record=np.bincount(ep.y.values[ep.y.values >= 0], minlength=5),
               unit=np.array(unit), ds=np.array(ds), sfreq_orig=np.array(raw_all.info["sfreq"]))
    sub = np.concatenate([on + 7.0, on + 15.0]); n = len(on)
    xs = {}
    for key, size, perm in ENCODERS:
        if size not in xs:
            xs = {size: lib.ubm_inputs(eeg, sub, 8.0, size)}
        x, pos = xs[size]
        e = lib.embed(x, pos, size, perm)
        res[key] = ((e[:n] + e[n:]) / 2).astype(np.float32)
    del xs
    sig = lib.hand_signal(eeg); xh = lib.cut(sig, on + 7.0, 16.0); del sig
    h = []
    for i in range(0, len(xh), 64):
        hb, names = lib.hand_general(xh[i:i + 64], lib.SLEEP_CH); h.append(hb)
    res["hand"] = np.concatenate(h); res["hand_names"] = np.array(names)
    exg = raw_all.copy().pick(PICK[ds]["exg"]); exg.set_channel_types({c: "misc" for c in exg.ch_names})
    r = exg.copy().load_data(); r.filter(0.5, None, picks="all"); r.notch_filter([50.0, 60.0], picks="all") if r.info["sfreq"] > 125 else None
    r.resample(lib.FS); xe = lib.cut(r.get_data(picks="all") * 1e6, on + 7.0, 16.0)
    res["exg"] = lib.per_channel(xe).reshape(len(xe), -1)
    for k, v in res.items():
        if np.asarray(v).dtype.kind == "f":
            assert np.isfinite(v).all(), (unit, k)
    lib.atomic_savez(out, **res)
    shutil.rmtree(d, ignore_errors=True)
    print("saved", ds, unit, "epochs", len(ep), "built", n, "eval", int(ev.sum()), "hour", int(hr.sum()), flush=True)


if __name__ == "__main__":
    ds, unit = sys.argv[1], sys.argv[2]
    if unit == "list":
        print("\n".join(units(ds)))
    else:
        build(ds, unit)
