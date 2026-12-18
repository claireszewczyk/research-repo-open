"""One night -> cache/{ds}/{rec}.npz (fresh process per night; atomic; skip if done).
usage: build_night.py ds007181 sub-02 EDF_PATH EVENTS_TSV
       build_night.py hmc SN001 SHARD_PARQUET"""
import sys, os, time, json, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
import mne
mne.set_log_level("ERROR")

ds, rec = sys.argv[1], sys.argv[2]
OUT = f"{C.CACHE}/{ds}"; os.makedirs(OUT, exist_ok=True)
outp = f"{OUT}/{rec}.npz"
if os.path.exists(outp):
    print("exists", outp); sys.exit(0)
t0 = time.time(); rng = np.random.default_rng(int.from_bytes(rec.encode(), "little") % (2 ** 31))

if ds == "ds007181":
    raw = mne.io.read_raw_edf(sys.argv[3], preload=False, verbose=False)
    ev = pd.read_csv(sys.argv[4], sep="\t")
    ren = {c: c.split("-")[0] for c in raw.ch_names if c.split("-")[0] in
           ("Fp1", "Fp2", "F3", "F4", "C3", "C4", "O1", "O2", "Cz", "Fz", "Pz", "F7", "F8", "T3", "T4", "T5", "T6", "P3", "P4")}
    raw.rename_channels(ren)
    EEG_HAND = ["Fp1", "Fp2", "F3", "F4", "C3", "C4", "O1", "O2", "Cz"]
    UBM_MAIN = ["Fp1", "Fp2", "F3", "F4", "C3", "C4", "O1", "O2"]
    UBM_NOEYE = ["F3", "F4", "C3", "C4", "O1", "O2"]
    UBM_SHARED = None  # W5: lab-ID / HMC-channel-set embedding dropped (within-lab only; saves one encoder pass)
    EOG = ["E1-M2", "E2-M2"]; EMG = "Chin 1-Chin 2"; OCC = ["O1", "O2"]; CEN = ["Cz", "C3", "C4"]
    stage = ev["stage"].astype(str).values; onset = ev["onset"].values.astype(float)
    dur_rec = raw.n_times / raw.info["sfreq"]
elif ds == "ds005207":  # W5 addition: Surrey PSG (loader and traps from W4 UBMz sleep confirmation, D1/D2 there)
    import re, datetime as dt
    hdr = mne.io.read_raw_edf(sys.argv[3], preload=False, verbose=False).ch_names
    std = {"F3:A2": "F3", "F4:A1": "F4", "C3:A2": "C3", "C4:A1": "C4", "O1:A2": "O1", "O2:A1": "O2",
           "EOG1:A2": "E1-M2", "EOG2:A1": "E2-M1", "EMG1:EMG3": "EMG"}
    if "F3:A2" not in hdr and "F3:M2" in hdr:  # sub-019/026 name the same montage with M1/M2 and E1/E2
        std = {"F3:M2": "F3", "F4:M1": "F4", "C3:M2": "C3", "C4:M1": "C4", "O1:M2": "O1", "O2:M1": "O2",
               "E1:M2": "E1-M2", "E2:M1": "E2-M1", "EMG1:EMG3": "EMG"}
    raw = mne.io.read_raw_edf(sys.argv[3], include=list(std), preload=False, verbose=False)
    raw.rename_channels(std)
    EEG_HAND = ["F3", "F4", "C3", "C4", "O1", "O2"]; UBM_MAIN = ["F3", "F4", "C3", "C4", "O1", "O2"]
    UBM_NOEYE = ["C3", "C4", "O1", "O2"]; UBM_SHARED = None
    EOG = ["E1-M2", "E2-M1"]; EMG = "EMG"; OCC = ["O1", "O2"]; CEN = ["C3", "C4"]
    prof = open(sys.argv[4], errors="replace").read().splitlines()
    tmeas = raw.info["meas_date"].replace(tzinfo=None)
    d0 = dt.datetime.strptime([l for l in prof if l.startswith("Start Time:")][0].split(": ", 1)[1].strip(), "%d/%m/%Y %H:%M:%S")
    rows, prev = [], None
    for line in prof:
        m = re.match(r"(\d\d\.\d\d\.\d{4} \d\d:\d\d:\d\d),000; ?(.+)$", line.strip())
        m2 = re.match(r"(\d\d:\d\d:\d\d),000; ?(.+)$", line.strip())  # sub-004: times without dates
        if not (m or m2): continue
        if m: t = dt.datetime.strptime(m.group(1), "%d.%m.%Y %H:%M:%S")
        else:
            m = m2; t = dt.datetime.combine(d0.date(), dt.datetime.strptime(m.group(1), "%H:%M:%S").time())
            while prev is not None and t < prev: t += dt.timedelta(days=1)
        prev = t
        rows.append(((t - tmeas).total_seconds(), {"Wake": "W", "N1": "N1", "N2": "N2", "N3": "N3", "N4": "N3", "REM": "R"}.get(m.group(2).strip(), "X")))
    onset = np.array([r[0] for r in rows], float); stage = np.array([r[1] for r in rows])
    dur_rec = raw.n_times / raw.info["sfreq"]
else:
    import pyarrow.parquet as pq
    tb = pq.read_table(sys.argv[3], filters=[("recording", "=", rec)]).to_pandas().sort_values("epoch")
    sig = np.concatenate([np.stack([np.asarray(ch, np.float64) for ch in s]) for s in tb.signal], 1)
    r0 = tb.iloc[0]; lo, hi = np.array(r0.dig_min)[:, None], np.array(r0.dig_max)[:, None]
    pl, ph = np.array(r0.phys_min)[:, None], np.array(r0.phys_max)[:, None]
    uv = (sig - lo) * (ph - pl) / (hi - lo) + pl
    units = list(r0.units)
    scale = np.array([1e-6 if u.lower() in ("uv", "µv") else (1e-3 if u.lower() == "mv" else 1.0) for u in units])[:, None]
    names = [c.split(" ")[1].split("-")[0] if c.startswith("EEG") else c for c in r0.channels]
    names = ["E1-M2" if c == "EOG E1-M2" else "E2-M2" if c == "EOG E2-M2" else "EMG" if c == "EMG chin" else c for c in names]
    types = ["eeg" if c in ("F4", "C4", "O2", "C3") else "eog" if c.startswith("E") and "M2" in c else "emg" if c == "EMG" else "ecg" for c in names]
    raw = mne.io.RawArray(uv * scale, mne.create_info(names, 256.0, types), verbose=False)
    EEG_HAND = ["F4", "C4", "C3", "O2"]; UBM_MAIN = ["F4", "C4", "C3", "O2"]; UBM_NOEYE = ["C4", "C3", "O2"]; UBM_SHARED = None
    EOG = ["E1-M2", "E2-M2"]; EMG = "EMG"; OCC = ["O2"]; CEN = ["C3", "C4"]
    keep = tb.stage.notna().values
    stage = np.where(tb.stage.values[keep] == "R", "R", tb.stage.values[keep]).astype(str); onset = tb.onset_s.values[keep].astype(float)
    dur_rec = raw.n_times / 256.0
stage = np.array(["R" if s in ("REM", "R") else s for s in stage])
ok = (onset >= 0) & (onset + 30 <= dur_rec - 1e-6) & np.isin(stage, C.STAGES)
stage, onset = stage[ok], onset[ok]; n = len(stage)

# ---- epoch selection (pre-registered) ----
trans = [i for i in range(4, n) if stage[i] == "N1" and all(stage[i - 4:i] == "W")]
in_trans = np.zeros(n, bool); trans_id = np.full(n, -1); rel = np.full(n, -99)
for k, i in enumerate(trans):
    for j in range(max(0, i - 10), min(n, i + 11)):
        in_trans[j] = True
        if trans_id[j] < 0: trans_id[j], rel[j] = k, j - i
sel5 = np.zeros(n, bool); w5 = np.zeros(n)
for s, cap in (("W", 150), ("N1", 10 ** 6), ("N2", 20), ("N3", 20), ("R", 20)):
    ii = np.where(stage == s)[0]
    if len(ii) == 0: continue
    pick = ii if len(ii) <= cap else np.sort(rng.choice(ii, cap, replace=False))
    sel5[pick] = True; w5[pick] = len(ii) / len(pick)
wn1 = np.isin(stage, ["W", "N1"])
sel = sel5 | in_trans | wn1
S = np.where(sel)[0]
print(rec, "epochs", n, "selected", len(S), "transitions", len(trans), flush=True)

# one load + resample to 200 Hz for everything downstream (anti-aliased by MNE)
need = sorted(set(EEG_HAND + UBM_MAIN + UBM_NOEYE + (UBM_SHARED or []) + EOG + [EMG]))
if raw.info["sfreq"] != C.FS:  # resample 3 channels at a time to keep peak memory low (identical result: per-channel)
    parts = []
    for i in range(0, len(need), 3):
        r = raw.copy().pick(need[i:i + 3]).load_data(verbose=False); r.resample(C.FS, verbose=False); parts.append(r)
    raw = parts[0].add_channels(parts[1:], force_update_info=True) if len(parts) > 1 else parts[0]
else:
    raw = raw.pick(need).load_data(verbose=False)

# ---- HAND on ALL epochs (stats for per-recording z-scoring are label-free) ----
def prep(chs, hp, notch=True):
    r = raw.copy().pick(chs).load_data(verbose=False)
    if hp: r.filter(hp, None, picks="all", verbose=False)
    if notch and r.info["sfreq"] > 125: r.notch_filter([50.0], picks="all", verbose=False)
    r.resample(C.FS, verbose=False); return r.get_data() * 1e6
def cut(x, starts):
    m = int(C.EPOCH * C.FS); return np.stack([x[..., int(round(s * C.FS)):int(round(s * C.FS)) + m] for s in starts])
eeg = cut(prep(EEG_HAND, 0.5), onset); eog = cut(prep(EOG, 0.1), onset); emg = cut(prep([EMG], 10.0), onset)[:, 0]
H, hnames = [], None
for i in range(0, n, 200):
    h, hnames = C.hand_all(eeg[i:i + 200], EEG_HAND, eog[i:i + 200], emg[i:i + 200], OCC, CEN); H.append(h)
H = np.concatenate(H)
mu, sd = H.mean(0), H.std(0) + 1e-6
HZ = (H - mu) / sd
RP, RA = [], []
for i in range(0, n, 200):
    rp, rpn, ra, ran = C.rich_blocks(eeg[i:i + 200], EEG_HAND, eog[i:i + 200], emg[i:i + 200]); RP.append(rp); RA.append(ra)
RP, RA = np.concatenate(RP), np.concatenate(RA)
RPZ = (RP - RP.mean(0)) / (RP.std(0) + 1e-6); RAZ = (RA - RA.mean(0)) / (RA.std(0) + 1e-6)
del eeg, eog, emg
print("hand", H.shape, f"{time.time()-t0:.0f}s", flush=True)

# ---- UBM (official processor on the whole night per channel set) ----
def ubm_raw(chs):
    r = raw.copy().pick(chs)
    r.rename_channels({"T3": "T7", "T4": "T8"}) if "T3" in chs else None
    r.set_montage("standard_1020", on_missing="ignore"); return r
res = {}
rm = ubm_raw(UBM_MAIN); x, pos = C.ubm_inputs(rm, onset[S]); del rm
res["pos_main"] = pos
for tag, size, perm in (("small", "small", None), ("base", "base", None), ("perm", "base", C.PERM_SEED)):
    m_, c_ = C.ubm_tokens(x, pos, size, perm)
    res[f"emb_{tag}"] = m_
    if tag != "small": res[f"comp_{tag}"] = c_
    print(tag, m_.shape, f"{time.time()-t0:.0f}s", flush=True)
del x
mask_ne = (wn1 | in_trans)[S]
rn = ubm_raw(UBM_NOEYE); x, pos = C.ubm_inputs(rn, onset[S][mask_ne]); del rn
res["emb_noeye"], _ = C.ubm_tokens(x, pos, "base"); del x
print("noeye", res["emb_noeye"].shape, f"{time.time()-t0:.0f}s", flush=True)
if UBM_SHARED:
    mask_sh = wn1[S]; rs = ubm_raw(UBM_SHARED); x, pos = C.ubm_inputs(rs, onset[S][mask_sh]); del rs
    res["emb_shared"], _ = C.ubm_tokens(x, pos, "base"); res["mask_shared"] = mask_sh; del x
    print("shared", res["emb_shared"].shape, f"{time.time()-t0:.0f}s", flush=True)

C.atomic_savez(outp, stage=stage[S], onset=onset[S], idx=S, n_epochs=n, dur_rec=dur_rec,
               tnight=onset[S] / dur_rec, hours=onset[S] / 3600.0, sel5=sel5[S], w5=w5[S], in_trans=in_trans[S],
               trans_id=trans_id[S], rel=rel[S], n_trans=len(trans), hand=H[S], handz=HZ[S], periphz=RPZ[S], alphaz=RAZ[S], periph_names=np.array(rpn), alpha_names=np.array(ran), mask_noeye=mask_ne,
               hand_names=np.array(hnames), eeg_hand=np.array(EEG_HAND), ubm_main=np.array(UBM_MAIN),
               ubm_noeye=np.array(UBM_NOEYE), **res)
print("done", rec, f"{time.time()-t0:.0f}s", flush=True)
