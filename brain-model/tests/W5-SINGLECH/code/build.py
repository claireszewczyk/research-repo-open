"""build.py <ds> <unit> | <ds> list : one fresh process per night (resumable, atomic).
Loaders/stage decoding copied from W4 UBMz sleep confirmation build.py (incl. its D1/D2 fixes).
Per night, for EVERY 30-s epoch of the scored record (so that +-2-epoch context and label-free whole-night z-scoring
are possible), computes per channel set:
  A_F  = F4-M1 only           : UBM-base, PERM-base (seed 7), UBM-small, HAND (1 ch)
  A_C  = C4-M1 only (kill K3) : UBM-base, PERM-base, UBM-small, HAND (1 ch)
  A_P  = Fp2-M1 only (ds007181 only, descriptive): UBM-base, HAND (1 ch)
  B    = F4-M1 + C4-M1        : UBM-base, PERM-base, HAND (2 ch + F4-C4 coherence)
  C    = F3 F4 C3 C4 O1 O2    : UBM-base, PERM-base, HAND (6 ch + coherence); EXG (2 EOG + chin EMG) stored separately
UBM readout = W4: two 8-s windows at onset+7 and +15 s, token mean, averaged. HAND on the full 30-s epoch.
is_eval = <= 40 epochs per stage per night (W4 rule, rng crc32(ds/unit)) -> the windows that are scored.
Compute is limited to the epochs the analysis needs: need = (eval epochs and their +-2 neighbours) | is_night, where
is_night = 100 epochs evenly spaced over the whole scored record (label-free source of the per-night z statistics).
Feature arrays are stored for `idx` (indices of needed epochs into the full epoch list) only.
Writes WORK/<ds>/<unit>.npz, deletes the download afterwards."""
import os, re, shutil, subprocess, sys, zlib, datetime as dt
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib  # noqa: E402
import mne  # noqa: E402
mne.set_log_level("ERROR")
S3 = "https://s3.amazonaws.com/openneuro.org"
DL = f"{lib.DATA}/dl"
META = "DATA_DIR/w5/meta"
STAGE7181 = {"W": 0, "N1": 1, "N2": 2, "N3": 3, "REM": 4}
SIX = ["F3", "F4", "C3", "C4", "O1", "O2"]
PICK = {"ds007181": dict(eeg={"F3-M2": "F3", "F4-M1": "F4", "C3-M2": "C3", "C4-M1": "C4", "O1-M2": "O1", "O2-M1": "O2",
                              "Fp2-M1": "Fp2"},
                         exg=["E1-M2", "E2-M2", "Chin 1-Chin 2"]),
        "ds005207": dict(eeg={"F3:A2": "F3", "F4:A1": "F4", "C3:A2": "C3", "C4:A1": "C4", "O1:A2": "O1", "O2:A1": "O2"},
                         exg=["EOG1:A2", "EOG2:A1", "EMG1:EMG3"]),
        "ds005555": dict(eeg={"HB_1": "AF7", "HB_2": "AF8"}, exg=[])}
SETS = {"A_F": (["F4"], ["ubm_b", "perm_b", "ubm_s"]), "A_C": (["C4"], ["ubm_b", "perm_b", "ubm_s"]),
        "A_P": (["Fp2"], ["ubm_b"]), "B": (["F4", "C4"], ["ubm_b", "perm_b"]), "C": (SIX, ["ubm_b", "perm_b"]),
        "H_1": (["AF7"], ["ubm_b", "perm_b", "ubm_s"]), "H_2": (["AF7", "AF8"], ["ubm_b", "perm_b"])}
DS_SETS = {"ds007181": ["A_F", "A_C", "A_P", "B", "C"], "ds005207": ["A_F", "A_C", "B", "C"], "ds005555": ["H_1"]}  # D2: H_2 dropped for compute
ENC = {"ubm_b": ("base", None), "perm_b": ("base", lib.PERM_SEED), "ubm_s": ("small", None)}
N_EVAL, MAX_SF, N_NIGHT, CTX = 40, 256.0, 100, 2


def keys(ds):
    return [l.split("\t")[0] for l in open(f"{META}/s3_{ds}.tsv")]


def units(ds):
    ks = keys(ds)
    if ds == "ds007181":
        return sorted({re.search(r"(sub-\d+)", k).group(1) for k in ks if k.endswith("acq-PSG_events.tsv")})
    if ds == "ds005555":  # bonus: one night per person (lowest sub number per pid), at most 60 people
        p = pd.read_csv(f"{META}/ds005555_participants.tsv", sep="\t")
        p["n"] = p.participant_id.str[4:].astype(int)
        first = p.sort_values("n").groupby("pid").head(1).sort_values("n")
        have = {re.search(r"(sub-\d+)/", k).group(1) for k in ks if k.endswith("acq-headband_eeg.edf")}
        return [u for u in first.participant_id if u in have][:60]
    return sorted({re.search(r"sourcedata/(sub-\d+)/", k).group(1) for k in ks if re.search(r"sourcedata/sub-\d+/ses-001/VAL\d+_psg\.edf$", k)}
                  & {re.search(r"sourcedata/(sub-\d+)/", k).group(1) for k in ks if k.endswith("_Sleep profile_psg.txt")})


def fetch(key, dest):
    if not os.path.exists(dest):
        subprocess.run(["curl", "-sfS", "--retry", "4", "-o", dest + ".part", f"{S3}/{key.replace(' ', '%20')}"], check=True)
        os.replace(dest + ".part", dest)
    return dest


def load_night(ds, unit, d):
    """-> raw (EEG + EXG, <=256 Hz), epochs DataFrame(onset [s from raw start], y [0-4 or -1])."""
    P = PICK[ds]
    if ds == "ds007181":
        base = f"{ds}/{unit}/eeg/{unit}_task-sleep_acq-PSG"
        edf = fetch(base + "_eeg.edf", f"{d}/psg.edf"); ev = pd.read_csv(fetch(base + "_events.tsv", f"{d}/ev.tsv"), sep="\t")
        ep = pd.DataFrame(dict(onset=ev.onset.astype(float), y=ev.stage.map(STAGE7181).fillna(-1).astype(int)))
        raw = mne.io.read_raw_edf(edf, include=list(P["eeg"]) + P["exg"], preload=True)
    elif ds == "ds005555":
        base = f"{ds}/{unit}/eeg/{unit}_task-Sleep_acq-"
        edf = fetch(base + "headband_eeg.edf", f"{d}/hb.edf")
        ev = pd.read_csv(fetch(base + "psg_events.tsv", f"{d}/ev.tsv"), sep="\t")  # human consensus labels (stage_hum)
        evh = pd.read_csv(fetch(base + "headband_events.tsv", f"{d}/evh.tsv"), sep="\t")
        assert len(evh) == len(ev) and np.allclose(evh.onset.values, ev.onset.values), "headband/PSG epoch grids differ"
        ep = pd.DataFrame(dict(onset=ev.onset.astype(float), y=ev.stage_hum.where(ev.stage_hum.isin([0, 1, 2, 3, 4]), -1).astype(int)))
        raw = mne.io.read_raw_edf(edf, include=list(P["eeg"]), preload=True)
    else:
        ks = keys(ds)
        ke = [k for k in ks if re.search(rf"sourcedata/{unit}/ses-001/VAL\d+_psg\.edf$", k)][0]
        kp = [k for k in ks if k.startswith(f"{ds}/sourcedata/{unit}/") and k.endswith("_Sleep profile_psg.txt")][0]
        edf = fetch(ke, f"{d}/psg.edf"); prof = open(fetch(kp, f"{d}/profile.txt"), errors="replace").read().splitlines()
        hdr = mne.io.read_raw_edf(edf, preload=False).ch_names
        if "F3:A2" not in hdr and "F3:M2" in hdr:  # W4 D1: sub-019/026 use M1/M2 + E1/E2 names for the same montage
            ren = {a.replace("A1", "M1").replace("A2", "M2"): b for a, b in P["eeg"].items()}
            ren.update({"E1:M2": "EOG1:A2", "E2:M1": "EOG2:A1"})
            raw = mne.io.read_raw_edf(edf, include=list(ren) + ["EMG1:EMG3"], preload=True)
            raw.rename_channels({k: (v if k.startswith("E") else [a for a, b in P["eeg"].items() if b == v][0]) for k, v in ren.items()})
        else:
            raw = mne.io.read_raw_edf(edf, include=list(P["eeg"]) + P["exg"], preload=True)
        t0 = raw.info["meas_date"].replace(tzinfo=None)
        rows = []
        d0 = dt.datetime.strptime([l for l in prof if l.startswith("Start Time:")][0].split(": ", 1)[1].strip(), "%d/%m/%Y %H:%M:%S")
        prev = None
        for line in prof:
            m = re.match(r"(\d\d\.\d\d\.\d{4} \d\d:\d\d:\d\d),000; ?(.+)$", line.strip())
            m2 = re.match(r"(\d\d:\d\d:\d\d),000; ?(.+)$", line.strip())  # W4 D2: sub-004 profile has times without dates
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


def choose(ds, unit, ep):  # W4 rule
    rng = np.random.default_rng(zlib.crc32(f"{ds}/{unit}".encode()))
    keep = []
    for s, g in ep[ep.y >= 0].groupby("y"):
        keep += list(rng.choice(g.index.values, min(N_EVAL, len(g)), replace=False))
    ev = np.zeros(len(ep), bool); ev[keep] = True
    return ev


def coh_pairs(x, chs):
    """coherence features: mean over all pairs per band (+ each homologous pair), W4 lib.coherence logic."""
    from scipy import signal as ss
    N, C, T = x.shape
    nper = int(2 * lib.FS)
    f, S = None, None
    step = nper // 2; win = ss.get_window("hann", nper); acc = None; n = 0
    for s0 in range(0, T - nper + 1, step):
        s = ss.detrend(x[..., s0:s0 + nper], axis=-1) * win
        F = np.fft.rfft(s, axis=-1); cs = np.einsum("nif,njf->nijf", F, np.conj(F))
        acc = cs if acc is None else acc + cs; n += 1
    f = np.fft.rfftfreq(nper, 1 / lib.FS); S = acc / n
    iu = np.triu_indices(C, 1); out = []
    for b in ["delta", "theta", "alpha", "sigma", "beta", "gamma"]:
        lo, hi = lib.BANDS[b]; m = (f >= lo) & (f < hi); Sb = S[..., m].mean(-1)
        P = np.real(np.einsum("nii->ni", Sb)); coh = np.abs(Sb) ** 2 / (P[:, :, None] * P[:, None, :] + 1e-30)
        out.append(coh[:, iu[0], iu[1]].mean(-1))
        if C == 6:
            idx = {c: i for i, c in enumerate(chs)}
            for a, c in [("F3", "F4"), ("C3", "C4"), ("O1", "O2"), ("F4", "C4"), ("C4", "O2")]:
                out.append(coh[:, idx[a], idx[c]])
    return np.stack(out, -1).astype(np.float32)


def build(ds, unit):
    out = f"{lib.WORK}/{ds}/{unit}.npz"
    os.makedirs(os.path.dirname(out), exist_ok=True)
    if os.path.exists(out):
        print("exists", out); return
    d = f"{DL}/{ds}_{unit}"; os.makedirs(d, exist_ok=True)
    raw_all, ep = load_night(ds, unit, d)
    ev = choose(ds, unit, ep)
    nt = np.zeros(len(ep), bool); nt[np.unique(np.round(np.linspace(0, len(ep) - 1, N_NIGHT)).astype(int))] = True
    need = nt.copy()
    for k in range(-CTX, CTX + 1):
        need[np.clip(np.where(ev)[0] + k, 0, len(ep) - 1)] = True
    idx = np.where(need)[0]
    on = ep.onset.values[idx]
    res = dict(y_all=ep.y.values.astype(int), onset_all=ep.onset.values, is_eval_all=ev, is_night_all=nt, idx=idx,
               n_epochs_record=np.array(len(ep)),
               unit=np.array(unit), ds=np.array(ds), sfreq_orig=np.array(raw_all.info["sfreq"]))
    P = PICK[ds]
    eeg_all = raw_all.copy().pick([c for c in P["eeg"] if c in raw_all.ch_names]).rename_channels(P["eeg"])
    eeg_all.set_channel_types({c: "eeg" for c in eeg_all.ch_names}); eeg_all.set_montage("standard_1005")
    sub = np.concatenate([on + 7.0, on + 15.0]); n = len(on)
    sig_all = lib.hand_signal(eeg_all); names = eeg_all.ch_names
    for key in DS_SETS[ds]:
        chs, encs = SETS[key]
        raw = eeg_all.copy().pick(chs); raw.reorder_channels(chs)
        xs = {}
        for e in encs:
            size, perm = ENC[e]
            if size not in xs:
                xs = {size: lib.ubm_inputs(raw, sub, 8.0, size)}
            x, pos = xs[size]
            emb = lib.embed(x, pos, size, perm)
            res[f"{e}_{key}"] = ((emb[:n] + emb[n:]) / 2).astype(np.float32)
        del xs
        xh = lib.cut(sig_all[[names.index(c) for c in chs]], on, 30.0)
        h = [lib.hand_block(xh[i:i + 128]) for i in range(0, n, 128)]
        if len(chs) > 1:
            h = [np.concatenate([hb, coh_pairs(xh[i * 128:(i + 1) * 128], chs)], 1) for i, hb in enumerate(h)]
        res[f"hand_{key}"] = np.concatenate(h)
        print(unit, key, "done", flush=True)
    if P["exg"]:
        exg = raw_all.copy().pick(P["exg"]); exg.set_channel_types({c: "misc" for c in exg.ch_names})
        xe = lib.cut(lib.hand_signal(exg), on, 30.0)
        res["exg"] = lib.per_channel(xe).reshape(n, -1)
    for k, v in res.items():
        if np.asarray(v).dtype.kind == "f":
            assert np.isfinite(v).all(), (unit, k)
    lib.atomic_savez(out, **res)
    shutil.rmtree(d, ignore_errors=True)
    print("saved", ds, unit, "epochs", len(ep), "built", n, "eval", int(ev.sum()), flush=True)


if __name__ == "__main__":
    ds, unit = sys.argv[1], sys.argv[2]
    if unit == "list":
        print("\n".join(units(ds)))
    else:
        build(ds, unit)
