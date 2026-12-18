"""build.py <lab> <unit> | <lab> list  -- one fresh process per recording (resumable, atomic).
Writes WORK/<lab>/<unit>.npz with, for EVERY built epoch of the recording:
  y (-1 = unscored), person, onset, eidx (epoch index in recording), n_rec (number of built epochs),
  hand (W5 hand_block per channel + band-mean coherence), exg (W4 per_channel on EOG/EMG),
  ubm_s, ubm_b, perm_s, perm_b (one centred 8-s window, token mean).
Labs: hmc (anchor), ds003768 (raw EEG-fMRI, AAS gradient + BCG), ds003574 (cleaned EEG-fMRI)."""
import os, re, shutil, subprocess, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib  # noqa: E402
import mne  # noqa: E402
from scipy import signal  # noqa: E402
mne.set_log_level("ERROR")
S3 = "https://s3.amazonaws.com/openneuro.org"
DL = f"{lib.DATA}/dl"
SURV = "DATA_DIR/w6/survey"
SIX = ["F3", "F4", "C3", "C4", "O1", "O2"]
ENC = {"ubm_s": ("small", None), "ubm_b": ("base", None), "perm_s": ("small", lib.PERM_SEED), "perm_b": ("base", lib.PERM_SEED)}
HMC_N, HMC_STEP = 30, 3
A3574_OK = ["02", "05", "06", "08", "09", "10", "11", "12", "13", "14", "15", "16", "17", "18"]


def fetch(key, dest):
    if not os.path.exists(dest):
        subprocess.run(["curl", "-sfS", "--retry", "4", "-o", dest + ".part", f"{S3}/{key}"], check=True)
        os.replace(dest + ".part", dest)
    return dest


# ---------------------------------------------------------------- unit lists
def hmc_table():
    r = pd.read_parquet(f"{lib.DATA}/hmc/recordings/train-00000-of-00001.parquet")
    r["shard"] = np.arange(len(r)) // 8          # README: rows ordered by recording, 8 recordings per shard
    r = r[r.prefilter.map(lambda x: "LP:35.0Hz" in x[0])].head(HMC_N)
    return r


def units(lab):
    if lab == "hmc":
        return list(hmc_table().recording)
    if lab == "ds003574":
        return [f"sub-{s}" for s in A3574_OK]
    keys = [l.strip() for l in open(f"{SURV}/all_ds003768.txt")]
    have = set(keys)
    out = []
    for k in keys:
        m = re.match(r"ds003768/(sub-\d+)/eeg/(sub-\d+_(task-\w+_run-\d+))_eeg\.vhdr$", k)
        if m and k[:-5] + ".eeg" in have:          # D4: sub-16 sleep_run-1 has no .eeg on S3
            out.append(f"{m.group(1)}__{m.group(3)}")
    return sorted(out)


# ---------------------------------------------------------------- loaders -> (eeg Raw [SIX], exg Raw|None, epochs df)
def load_hmc(unit, d):
    import pyarrow.parquet as pq
    t = hmc_table(); row = t[t.recording == unit].iloc[0]
    shard = f"{lib.DATA}/hmc/data/train-{int(row.shard):05d}-of-00019.parquet"
    df = pq.read_table(shard, filters=[("recording", "=", unit)]).to_pandas()
    for alt in (int(row.shard) - 1, int(row.shard) + 1):      # guard against the 8-per-shard assumption
        if len(df) == 0 and 0 <= alt < 19:
            df = pq.read_table(f"{lib.DATA}/hmc/data/train-{alt:05d}-of-00019.parquet", filters=[("recording", "=", unit)]).to_pandas()
    assert len(df) > 0, unit
    df = df.sort_values("epoch").reset_index(drop=True)
    sigs = []
    for _, r in df.iterrows():
        raw = np.asarray(list(r.signal), dtype=np.float64) if not isinstance(r.signal, np.ndarray) else r.signal
        raw = np.stack([np.asarray(c, np.float64) for c in raw])
        lo, hi = np.array(r.dig_min, float)[:, None], np.array(r.dig_max, float)[:, None]
        pl, ph = np.array(r.phys_min, float)[:, None], np.array(r.phys_max, float)[:, None]
        sigs.append((raw - lo) * (ph - pl) / (hi - lo) + pl)
    x = np.concatenate(sigs, 1) * 1e-6        # contiguous rows of ONE recording = the original EDF
    chn = list(df.channels.iloc[0])
    info = mne.create_info(chn, 256.0, "misc")
    raw = mne.io.RawArray(x, info)
    eeg = raw.copy().pick(["EEG F4-M1", "EEG C4-M1", "EEG O2-M1", "EEG C3-M2"])
    eeg.rename_channels({"EEG F4-M1": "F4", "EEG C4-M1": "C4", "EEG O2-M1": "O2", "EEG C3-M2": "C3"})
    exg = raw.copy().pick(["EOG E1-M2", "EOG E2-M2", "EMG chin"])
    st = df.stage.map({"W": 0, "N1": 1, "N2": 2, "N3": 3, "R": 4})
    ep = pd.DataFrame(dict(onset=df.onset_s.astype(float).values, y=st.fillna(-1).astype(int).values,
                           eidx=df.epoch.astype(int).values))
    ep = ep[df.stage.notna().values]
    ep = ep[ep.eidx % HMC_STEP == 0]          # label-blind thinning for compute (prereg 2)
    return eeg, exg, ep


def _aas(seg_starts, L, data, half):
    """average artefact subtraction: data (C, T); artefact epochs start at seg_starts, length L;
    template for epoch v = mean of epochs v-half..v+half (clipped)."""
    V = len(seg_starts)
    E = np.stack([data[:, s:s + L] for s in seg_starts])          # (V, C, L)
    cs = np.concatenate([np.zeros((1,) + E.shape[1:]), np.cumsum(E, 0)])
    for v in range(V):
        a, b = max(0, v - half), min(V, v + half + 1)
        data[:, seg_starts[v]:seg_starts[v] + L] -= (cs[b] - cs[a]) / (b - a)
    return data


def load_3768(unit, d):
    sub, sess = unit.split("__")
    base = f"ds003768/{sub}/eeg/{sub}_{sess}_eeg"
    for e in ("vhdr", "vmrk", "eeg"):
        fetch(f"{base}.{e}", f"{d}/r.{e}")
    txt = open(f"{d}/r.vhdr", encoding="utf-8", errors="replace").read()
    txt = re.sub(r"DataFile=.*", "DataFile=r.eeg", txt); txt = re.sub(r"MarkerFile=.*", "MarkerFile=r.vmrk", txt)
    open(f"{d}/r.vhdr", "w").write(txt)
    raw = mne.io.read_raw_brainvision(f"{d}/r.vhdr", preload=True)
    keep = SIX + ["TP9", "TP10", "EOG", "ECG"]
    raw.pick(keep)
    sf = raw.info["sfreq"]
    trig = np.array([int(round(a["onset"] * sf)) for a in raw.annotations if "R128" in a["description"]])
    TRs = int(round(np.median(np.diff(trig))))
    data = raw.get_data().astype(np.float64)
    trig = trig[trig + TRs <= data.shape[1]]
    data = _aas(trig, TRs, data, 15)                                 # gradient AAS, 31 volumes
    r2 = mne.io.RawArray(data, mne.create_info(keep, sf, "misc"))
    r2.filter(None, 70.0, picks="all"); r2.resample(250.0)
    sf2 = 250.0; x = r2.get_data()
    # BCG: R-peaks on ECG (5-20 Hz band, adaptive height), AAS over 21 beats
    ecg = x[keep.index("ECG")]
    sos = signal.butter(3, [5, 20], btype="band", fs=sf2, output="sos"); e = signal.sosfiltfilt(sos, ecg)
    e = e if np.abs(e.max()) > np.abs(e.min()) else -e
    pk, _ = signal.find_peaks(e, distance=int(0.4 * sf2), height=np.percentile(e, 98) * 0.4)
    n_beats = len(pk)
    if n_beats > 50:
        rr = int(np.median(np.diff(pk)))
        pre = int(0.3 * rr); L = rr
        st = pk - pre; st = st[(st >= 0) & (st + L <= x.shape[1])]
        idx = [keep.index(c) for c in SIX + ["TP9", "TP10", "EOG"]]
        sub_x = x[idx].copy(); sub_x = _aas(st, L, sub_x, 10); x[idx] = sub_x
    ref = (x[keep.index("TP9")] + x[keep.index("TP10")]) / 2
    eegx = x[[keep.index(c) for c in SIX]] - ref
    eeg = mne.io.RawArray(eegx, mne.create_info(SIX, sf2, "eeg"))
    exg = mne.io.RawArray(x[[keep.index("EOG")]], mne.create_info(["EOG"], sf2, "misc"))
    t0 = trig[0] / sf
    stf = pd.read_csv(fetch(f"ds003768/sourcedata/{sub}-sleep-stage.tsv", f"{d}/st.tsv"), sep="\t", dtype=str)
    stf.columns = [c.strip() for c in stf.columns]
    scol, tcol, lcol = [c for c in stf.columns if c.startswith("session")][0], [c for c in stf.columns if "start" in c][0], stf.columns[-1]
    stf = stf[stf[scol].str.strip() == sess]
    def lab(s):
        s = str(s).strip().lower()
        if "unscor" in s or " or " in s or s in ("", "nan"):
            return -1
        s = s.replace("(uncertain)", "").strip()
        return {"w": 0, "1": 1, "2": 2, "3": 2}.get(s, -1)          # N3 merged into N2 (prereg 2)
    tt, ll = [], []
    for tv_, lv_ in zip(stf[tcol], stf[lcol]):          # D4: sub-32 has rows like "810 W" with a missing tab
        tv_ = str(tv_).strip(); mm = re.match(r"^(\d+(?:\.\d+)?)\s+(.+)$", tv_)
        if mm and (pd.isna(lv_) or str(lv_).strip() in ("", "nan")):
            tv_, lv_ = mm.group(1), mm.group(2)
        tt.append(float(tv_)); ll.append(lv_)
    on = t0 + np.array(tt)
    ep = pd.DataFrame(dict(onset=on, y=[lab(s) for s in ll], eidx=np.arange(len(on))))
    ep = ep[(ep.onset >= 0) & (ep.onset + 30 <= eegx.shape[1] / sf2)]
    qc = dict(n_vol=len(trig), TR=TRs / sf, n_beats=n_beats)
    return eeg, exg, ep, qc


def load_3574(unit, d):
    s = unit
    edf = fetch(f"ds003574/{s}/eeg/{s}_task-rest_eeg.edf", f"{d}/r.edf")
    ev = pd.read_csv(fetch(f"ds003574/{s}/eeg/{s}_task-rest_events.tsv", f"{d}/ev.tsv"), sep="\t")
    hyp = fetch(f"ds003574/derivatives/{s}_task-rest_hypnogram-powerspectrum.tsv", f"{d}/hy.tsv")
    enc = "utf-16" if open(hyp, "rb").read(2) in (b"\xff\xfe", b"\xfe\xff") else "utf-8"   # D2: sub-05 file is UTF-16
    hy = pd.read_csv(hyp, sep="\t", encoding=enc)
    keep = SIX + ["TP9", "TP10", "EOGh", "EOGv", "EMG"]
    raw = mne.io.read_raw_edf(edf, include=keep, preload=True)
    sf = raw.info["sfreq"]; x = raw.get_data()
    ref = (x[keep.index("TP9")] + x[keep.index("TP10")]) / 2
    eeg = mne.io.RawArray(x[[keep.index(c) for c in SIX]] - ref, mne.create_info(SIX, sf, "eeg"))
    exg = mne.io.RawArray(x[[keep.index(c) for c in ["EOGh", "EOGv", "EMG"]]], mne.create_info(["EOGh", "EOGv", "EMG"], sf, "misc"))
    tt = ev[ev.category.astype(str).str.contains("MRI_trigger")].onset.astype(float).values / 5000.0
    assert len(hy) == len(tt) - 1, (len(hy), len(tt))
    tv, sv = tt[:len(hy)], hy.hypnogram.astype(int).values
    dur = x.shape[1] / sf; end = min(dur, tv[-1] + 2.1)
    starts = np.arange(tv[0], end - 30 + 1e-9, 30.0)
    ys = []
    for st in starts:
        m = (tv >= st) & (tv < st + 30)
        if m.sum() == 0:
            ys.append(-1); continue
        vals, cnt = np.unique(sv[m], return_counts=True)
        ys.append(int(vals[cnt.argmax()]) if cnt.max() / m.sum() >= 0.8 and vals[cnt.argmax()] in (0, 1, 2, 3) else -1)
    ep = pd.DataFrame(dict(onset=starts, y=ys, eidx=np.arange(len(starts))))
    qc = dict(n_vol=len(tv), first_trig=tv[0], dur=dur)
    return eeg, exg, ep, qc


# ---------------------------------------------------------------- features
def coh_mean(x):
    N, C, T = x.shape
    nper = int(2 * lib.FS); win = signal.get_window("hann", nper); acc = None; n = 0
    for s0 in range(0, T - nper + 1, nper // 2):
        s = signal.detrend(x[..., s0:s0 + nper], axis=-1) * win
        F = np.fft.rfft(s, axis=-1); cs = np.einsum("nif,njf->nijf", F, np.conj(F))
        acc = cs if acc is None else acc + cs; n += 1
    f = np.fft.rfftfreq(nper, 1 / lib.FS); S = acc / n
    iu = np.triu_indices(C, 1); out = []
    for b in lib.BANDS:
        lo, hi = lib.BANDS[b]; m = (f >= lo) & (f < hi); Sb = S[..., m].mean(-1)
        P = np.real(np.einsum("nii->ni", Sb)); coh = np.abs(Sb) ** 2 / (P[:, :, None] * P[:, None, :] + 1e-30)
        out.append(coh[:, iu[0], iu[1]].mean(-1))
    return np.stack(out, -1).astype(np.float32)


def features(eeg, exg, on):
    eeg.set_channel_types({c: "eeg" for c in eeg.ch_names}); eeg.set_montage("standard_1005")
    res = {}
    xs = {}
    starts = on + 11.0
    for k, (size, perm) in ENC.items():
        if size not in xs:
            xs[size] = lib.ubm_inputs(eeg, starts, 8.0, size)
        x, pos = xs[size]
        res[k] = lib.embed(x, pos, size, perm).astype(np.float32)
    sig = lib.hand_signal(eeg)
    xh = lib.cut(sig, on, 30.0)
    hb = []
    for i in range(0, len(on), 128):
        b = xh[i:i + 128]
        hb.append(np.concatenate([lib.hand_block(b), coh_mean(b)], 1))
    res["hand"] = np.concatenate(hb)
    if exg is not None:
        exg.set_channel_types({c: "misc" for c in exg.ch_names})
        res["exg"] = lib.per_channel(lib.cut(lib.hand_signal(exg), on, 30.0)).reshape(len(on), -1)
    return res


def build(lab, unit):
    out = f"{lib.WORK}/{lab}/{unit}.npz"
    os.makedirs(os.path.dirname(out), exist_ok=True)
    if os.path.exists(out):
        print("exists", out); return
    d = f"{DL}/{lab}_{unit}"; os.makedirs(d, exist_ok=True)
    qc = {}
    if lab == "hmc":
        eeg, exg, ep = load_hmc(unit, d); person = unit
    elif lab == "ds003768":
        eeg, exg, ep, qc = load_3768(unit, d); person = unit.split("__")[0]
    else:
        eeg, exg, ep, qc = load_3574(unit, d); person = unit
    dur = eeg.n_times / eeg.info["sfreq"]
    ep = ep[(ep.onset >= 0) & (ep.onset + 30 <= dur)].reset_index(drop=True)
    assert len(ep) >= 5, f"too few epochs {len(ep)}"
    on = ep.onset.values
    res = features(eeg, exg, on)
    res.update(y=ep.y.values.astype(int), onset=on, eidx=ep.eidx.values, n_rec=np.array(len(ep)),
               person=np.array(person), unit=np.array(unit), lab=np.array(lab),
               qc=np.array(repr(qc)))
    for k, v in res.items():
        if np.asarray(v).dtype.kind == "f":
            assert np.isfinite(v).all(), (unit, k)
    lib.atomic_savez(out, **res)
    shutil.rmtree(d, ignore_errors=True)
    print("saved", lab, unit, "epochs", len(ep), "scored", int((ep.y >= 0).sum()), qc, flush=True)


if __name__ == "__main__":
    lab, unit = sys.argv[1], sys.argv[2]
    if unit == "list":
        print("\n".join(units(lab)))
    else:
        for u in sys.argv[2:]:      # several recordings of ONE subject per process; each still built and saved separately
            try:
                build(lab, u)
            except Exception as ex:   # one bad run must not skip the subject's other runs
                print("FAILED", lab, u, repr(ex)[:300], flush=True)
