"""build.py <lab> <item> : one fresh process per night. Resumable (skips if output exists), atomic writes.

Per night:
  1. fetch the PSG + expert stages (S3 openneuro.org, or the HMC Hugging Face parquet shard), load scalp EEG with
     standard names (lab's own montage: 6 ch, or 4 ch in HMC) and EXG (EOG x2 where present, chin EMG).
  2. RUNS (label-free): the scored record is cut into 6 equal sixths; in each sixth one run of 16 consecutive 30-s epochs
     starts at a seeded random offset (rng = crc32(lab/unit)). Inner 12 epochs of each run are ANCHORS (they have the
     full +-2-epoch context inside the run). 96 embedded epochs, <= 72 anchors per night.
  3. ZSET (label-free): 150 epochs evenly spaced over the scored record (HAND/EXG z-score statistics).
  4. HAND (W4 edges lib.hand_sleep on the 30-s epoch, uV) and EXG on runs + zset.
  5. UBM token-mean embeddings for every run epoch: small, base, and PERM twins (weights permuted within each tensor,
     seed 7); two 8-s windows at onset+7 s and onset+15 s, averaged (CHECK home-turf / W4 readout).
Writes WORK/<lab>/<unit>.npz; deletes downloads after the night."""
import os, re, shutil, subprocess, sys, zlib, datetime as dt
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib  # noqa: E402
import mne  # noqa: E402
mne.set_log_level("ERROR")

S3 = "https://s3.amazonaws.com/openneuro.org"
DL = "DATA_DIR/data/dl"
META = "DATA_DIR/w5m/meta"
N_RUNS, RUN_LEN, CTX, N_Z, MAX_SF = 6, 16, 2, 150, 256.0
SURREY_MAP = {1: 0, 3: 1, 4: 2, 5: 3, 2: 4}  # 1 W, 2 REM, 3 N1, 4 N2, 5 N3 (ntlab code); same key in EESM19 createBIDSs1.m
ZAN_MAP = {"W": 0, "N1": 1, "N2": 2, "N3": 3, "REM": 4}
HMC_MAP = {"W": 0, "N1": 1, "N2": 2, "N3": 3, "R": 4}


def fetch(key, dest):
    if not os.path.exists(dest):
        subprocess.run(["curl", "-sfS", "--retry", "4", "-o", dest + ".part", f"{S3}/{key.replace(' ', '%20')}"], check=True)
        os.replace(dest + ".part", dest)
    return dest


def keys(ds):
    return [l.split("\t")[0] for l in open(f"{META}/s3_{ds}.tsv")]


def finish(raw, eeg_map, exg_map):
    """-> (eeg Raw with standard names + montage, exg Raw)"""
    if raw.info["sfreq"] > MAX_SF:
        raw.resample(MAX_SF)
    eeg = raw.copy().pick(list(eeg_map)).rename_channels(eeg_map)
    chs = [c for c in lib.SLEEP_CH if c in eeg.ch_names]
    eeg.reorder_channels(chs); eeg.set_channel_types({c: "eeg" for c in chs}); eeg.set_montage("standard_1005")
    exg = raw.copy().pick(list(exg_map)).rename_channels(exg_map)
    exg.set_channel_types({c: "eeg" for c in exg.ch_names})
    return eeg, exg


def load(lab, item, d):
    unit = item.split("|")[0]
    if lab == "BOAS":
        stem = f"ds005555/{unit}/eeg/{unit}_task-Sleep_acq-psg"
        raw = mne.io.read_raw_edf(fetch(stem + "_eeg.edf", f"{d}/psg.edf"), preload=False)
        ev = pd.read_csv(fetch(stem + "_events.tsv", f"{d}/ev.tsv"), sep="\t")
        eog = "PSG_EOG" if "PSG_EOG" in raw.ch_names else "PSG_EOGL"
        eeg_map = {"PSG_" + c: c for c in lib.SLEEP_CH}; exg_map = {eog: "EOG1", "PSG_EMG": "EMG"}
        raw = raw.pick(list(eeg_map) + list(exg_map)).load_data()
        ep = pd.DataFrame(dict(onset=ev.onset.astype(float), y=ev.stage_hum.map({0: 0, 1: 1, 2: 2, 3: 3, 4: 4}).fillna(-1).astype(int)))
    elif lab == "ZAN":
        stem = f"ds007181/{unit}/eeg/{unit}_task-sleep_acq-PSG"
        eeg_map = {"F3-M2": "F3", "F4-M1": "F4", "C3-M2": "C3", "C4-M1": "C4", "O1-M2": "O1", "O2-M1": "O2"}
        exg_map = {"E1-M2": "EOG1", "E2-M2": "EOG2", "Chin 1-Chin 2": "EMG"}
        raw = mne.io.read_raw_edf(fetch(stem + "_eeg.edf", f"{d}/psg.edf"), include=list(eeg_map) + list(exg_map), preload=True)
        ev = pd.read_csv(fetch(stem + "_events.tsv", f"{d}/ev.tsv"), sep="\t")
        ep = pd.DataFrame(dict(onset=ev.onset.astype(float), y=ev["stage"].astype(str).str.strip().map(ZAN_MAP).fillna(-1).astype(int)))
    elif lab == "SURREY":  # loader copied from W4 UBMz confirmation build.py (incl. its D1/D2 fixes)
        ks = keys("ds005207")
        ke = [k for k in ks if re.search(rf"sourcedata/{unit}/ses-001/VAL\d+_psg\.edf$", k)][0]
        kp = [k for k in ks if k.startswith(f"ds005207/sourcedata/{unit}/") and k.endswith("_Sleep profile_psg.txt")][0]
        edf = fetch(ke, f"{d}/psg.edf"); prof = open(fetch(kp, f"{d}/profile.txt"), errors="replace").read().splitlines()
        eeg_map = {"F3:A2": "F3", "F4:A1": "F4", "C3:A2": "C3", "C4:A1": "C4", "O1:A2": "O1", "O2:A1": "O2"}
        exg_map = {"EOG1:A2": "EOG1", "EOG2:A1": "EOG2", "EMG1:EMG3": "EMG"}
        hdr = mne.io.read_raw_edf(edf, preload=False).ch_names
        if "F3:A2" not in hdr and "F3:M2" in hdr:
            ren = {a.replace("A1", "M1").replace("A2", "M2"): a for a in eeg_map}
            ren.update({"E1:M2": "EOG1:A2", "E2:M1": "EOG2:A1"})
            raw = mne.io.read_raw_edf(edf, include=list(ren) + ["EMG1:EMG3"], preload=True); raw.rename_channels(ren)
        else:
            raw = mne.io.read_raw_edf(edf, include=list(eeg_map) + list(exg_map), preload=True)
        t0 = raw.info["meas_date"].replace(tzinfo=None)
        d0 = dt.datetime.strptime([l for l in prof if l.startswith("Start Time:")][0].split(": ", 1)[1].strip(), "%d/%m/%Y %H:%M:%S")
        rows, prev = [], None
        for line in prof:
            m = re.match(r"(\d\d\.\d\d\.\d{4} \d\d:\d\d:\d\d),000; ?(.+)$", line.strip())
            m2 = re.match(r"(\d\d:\d\d:\d\d),000; ?(.+)$", line.strip())
            if m or m2:
                if m:
                    t = dt.datetime.strptime(m.group(1), "%d.%m.%Y %H:%M:%S")
                else:
                    m = m2; t = dt.datetime.combine(d0.date(), dt.datetime.strptime(m.group(1), "%H:%M:%S").time())
                    while prev is not None and t < prev:
                        t += dt.timedelta(days=1)
                prev = t
                rows.append(((t - t0).total_seconds(), {"Wake": 0, "N1": 1, "N2": 2, "N3": 3, "N4": 3, "REM": 4}.get(m.group(2).strip(), -1)))
        ep = pd.DataFrame(rows, columns=["onset", "y"])
    elif lab == "EESM19":
        sessions = item.split("|")[1].split(",")
        raw = ep = None
        for ses in sessions:  # first PSG night whose scalp channels + mastoids are all finite (QC rule, pre-registered)
            stem = f"ds005185/{unit}/{ses}/eeg/{unit}_{ses}_task-sleep_acq-"
            fetch(stem + "PSG_eeg.fdt", f"{d}/psg.fdt"); st = fetch(stem + "PSG_eeg.set", f"{d}/psg.set")
            r = mne.io.read_raw_eeglab(st, preload=False)
            need = ["F3", "C3", "O1", "F4", "C4", "O2", "M1", "M2", "EOGl", "EOGr", "EMGl", "EMGr"]
            if all(c in r.ch_names for c in need):
                r = r.pick(need).load_data()
                if np.isfinite(r.get_data()).all():
                    raw = r; ev = pd.read_csv(fetch(stem + "scoring1_events.tsv", f"{d}/ev.tsv"), sep="\t"); used = ses
                    break
            for f in os.listdir(d):
                os.remove(f"{d}/{f}")
        if raw is None:
            raise RuntimeError("EESM19: no PSG night passes QC")
        x = raw.get_data(); ix = {c: i for i, c in enumerate(raw.ch_names)}
        bip = [("F3", "M2"), ("C3", "M2"), ("O1", "M2"), ("F4", "M1"), ("C4", "M1"), ("O2", "M1"), ("EOGl", "M2"), ("EOGr", "M1"), ("EMGl", "EMGr")]
        names = ["F3", "C3", "O1", "F4", "C4", "O2", "EOG1", "EOG2", "EMG"]
        info = mne.create_info(names, raw.info["sfreq"], "eeg")
        raw = mne.io.RawArray(np.stack([x[ix[a]] - x[ix[b]] for a, b in bip]), info)
        eeg_map = {c: c for c in names[:6]}; exg_map = {"EOG1": "EOG1", "EOG2": "EOG2", "EMG": "EMG"}
        ep = pd.DataFrame(dict(onset=ev.onset.astype(float), y=ev["Scoring1"].map(SURREY_MAP).fillna(-1).astype(int)))
        item = f"{unit}|{used}"
    elif lab == "HMC":
        import pyarrow.parquet as pq
        rec = pd.read_parquet("DATA_DIR/data/hmc/recordings/train-00000-of-00001.parquet")
        i = int(np.where(rec.recording.values == unit)[0][0]); shard = i // 8  # rows ordered by recording, 8 per shard (card)
        from huggingface_hub import hf_hub_download
        p = hf_hub_download("dronefreak/HMC-Sleep-Staging", f"data/train-{shard:05d}-of-00019.parquet", repo_type="dataset", local_dir="DATA_DIR/data/hmc")
        t = pq.read_table(p, filters=[("recording", "=", unit)]).to_pandas()
        if len(t) == 0:
            raise RuntimeError(f"{unit} not in shard {shard}")
        t = t.sort_values("epoch")
        r0 = t.iloc[0]
        gain = (np.array(r0.phys_max) - np.array(r0.phys_min)) / (np.array(r0.dig_max) - np.array(r0.dig_min))
        off = np.array(r0.phys_min) - gain * np.array(r0.dig_min)
        sig = np.concatenate([np.stack(list(s)).astype(np.float64) for s in t.signal], 1)
        sig = (sig * gain[:, None] + off[:, None]) * 1e-6  # uV -> V
        chn = [c.replace("EEG ", "").replace("EOG ", "").replace("EMG ", "") for c in r0.channels]
        info = mne.create_info(chn, 256.0, "eeg")
        raw = mne.io.RawArray(sig, info)
        # pre-registered harmonisation: two filter settings in HMC -> low-pass every EEG/EOG channel at 35 Hz, EMG high-pass 1 Hz
        raw.filter(None, 35.0, picks=["F4-M1", "C4-M1", "O2-M1", "C3-M2", "E1-M2", "E2-M2"])
        raw.filter(1.0, None, picks=["chin"])
        eeg_map = {"F4-M1": "F4", "C4-M1": "C4", "O2-M1": "O2", "C3-M2": "C3"}; exg_map = {"E1-M2": "EOG1", "E2-M2": "EOG2", "chin": "EMG"}
        ep = pd.DataFrame(dict(onset=t.onset_s.astype(float).values, y=t.stage.map(HMC_MAP).fillna(-1).astype(int).values))
        item = f"{unit}|shard{shard}|LP35"
    else:
        raise ValueError(lab)
    eeg, exg = finish(raw, eeg_map, exg_map)
    dur = eeg.n_times / eeg.info["sfreq"]
    ep = ep[(ep.onset >= 0) & (ep.onset + 30 <= dur)].sort_values("onset").drop_duplicates("onset").reset_index(drop=True)
    return eeg, exg, ep, item


def choose(lab, unit, ep):
    """Runs: label-free. The scored record = epochs from the first to the last epoch with a valid stage."""
    sc = np.where(ep.y.values >= 0)[0]
    lo, hi = sc[0], sc[-1] + 1
    rng = np.random.default_rng(zlib.crc32(f"{lab}/{unit}".encode()))
    edges = np.linspace(lo, hi, N_RUNS + 1).astype(int)
    run_id = np.full(len(ep), -1); anchor = np.zeros(len(ep), bool)
    for r in range(N_RUNS):
        a, b = edges[r], edges[r + 1] - RUN_LEN
        if b < a:
            continue
        s = int(rng.integers(a, b + 1))
        # require contiguity in time (30-s steps); otherwise skip the run
        on = ep.onset.values[s:s + RUN_LEN]
        if len(on) < RUN_LEN or not np.allclose(np.diff(on), 30.0, atol=0.5):
            continue
        run_id[s:s + RUN_LEN] = r
        anchor[s + CTX:s + RUN_LEN - CTX] = True
    z = np.zeros(len(ep), bool); z[np.unique(np.round(np.linspace(lo, hi - 1, N_Z)).astype(int))] = True
    return run_id, anchor, z


def build(lab, item):
    unit = item.split("|")[0]
    out = f"{lib.WORK}/{lab}/{unit}.npz"
    os.makedirs(os.path.dirname(out), exist_ok=True)
    if os.path.exists(out):
        print("exists", out); return
    d = f"{DL}/{lab}_{unit}"; os.makedirs(d, exist_ok=True)
    eeg, exg, ep, item = load(lab, item, d)
    run_id, anchor, z = choose(lab, unit, ep)
    R = np.where(run_id >= 0)[0]; Z = np.where(z)[0]; U = np.union1d(R, Z)
    on = ep.onset.values
    sc = np.where(ep.y.values >= 0)[0]
    rec0, rec1 = on[sc[0]], on[sc[-1]] + 30
    # HAND / EXG on U (runs + zset)
    sig = lib.hand_signal(eeg); xs = lib.hand_signal(exg)
    H, X = [], []
    for i in range(0, len(U), 64):
        h, hn = lib.hand_sleep(lib.cut(sig, on[U[i:i + 64]], 30.0), eeg.ch_names); H.append(h)
        e, en = lib.exg_features(lib.cut(xs, on[U[i:i + 64]], 30.0), exg.ch_names); X.append(e)
    H, X = np.concatenate(H), np.concatenate(X)
    del sig, xs
    inU = {u: k for k, u in enumerate(U)}
    zi = [inU[u] for u in Z]; ri = [inU[u] for u in R]
    res = dict(y=ep.y.values[R].astype(int), onset=on[R], run_id=run_id[R], anchor=anchor[R],
               t_rec=(on[R] - rec0) / 3600.0, frac=(on[R] - rec0) / (rec1 - rec0),
               hand=H[ri], exg=X[ri], hand_mu=H[zi].mean(0), hand_sd=H[zi].std(0), exg_mu=X[zi].mean(0), exg_sd=X[zi].std(0),
               hand_names=np.array(hn), exg_names=np.array(en), eeg_ch=np.array(eeg.ch_names), exg_ch=np.array(exg.ch_names),
               n_epochs_record=np.array(len(ep)), stage_counts_record=np.bincount(ep.y.values[ep.y.values >= 0], minlength=5),
               item=np.array(item), lab=np.array(lab), unit=np.array(unit), rec_hours=np.array((rec1 - rec0) / 3600))
    starts = np.concatenate([on[R] + 7.0, on[R] + 15.0]); n = len(R)
    for size in ("small", "base"):
        x, pos = lib.ubm_inputs(eeg, starts, 8.0, size)
        for perm in (False, True):
            e = lib.embed(x, pos, size, perm)
            res[f"{size}{'_perm' if perm else ''}"] = ((e[:n] + e[n:]) / 2).astype(np.float32)
        del x
    for k, v in res.items():
        if np.asarray(v).dtype.kind == "f":
            assert np.isfinite(v).all(), (unit, k)
    lib.atomic_savez(out, **res)
    shutil.rmtree(d, ignore_errors=True)
    print("saved", lab, item, "epochs", len(ep), "run", n, "anchors", int(anchor[R].sum()), "ch", eeg.ch_names, flush=True)


if __name__ == "__main__":
    build(sys.argv[1], sys.argv[2])
