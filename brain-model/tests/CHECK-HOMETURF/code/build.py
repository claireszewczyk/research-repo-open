"""build.py <task> <unit> [--dry]: one fresh process per subject/patient/person.
Reads raw, cuts windows, computes HAND (µV) + HAND_scaled (processor input) + UBM + PERM embeddings.
Writes WORK/<task>/<unit>.npz atomically. Units are listed by `build.py <task> list`."""
import glob
import json
import os
import re
import sys
import zlib

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib  # noqa: E402
import mne  # noqa: E402

mne.set_log_level("ERROR")
D = lib.DATA
MI_EXCLUDE = {"sub-088", "sub-092", "sub-100", "sub-104"}


def rng_for(unit):
    return np.random.default_rng(zlib.crc32(unit.encode()))


def pick_rename(raw, wanted):
    low = {c.lower(): c for c in raw.ch_names}
    m = {low[w.lower()]: w for w in wanted if w.lower() in low}
    missing = [w for w in wanted if w.lower() not in low]
    if missing:
        raise RuntimeError(f"missing channels {missing}")
    raw = raw.copy().pick(list(m)).rename_channels(m)
    raw.reorder_channels(wanted)
    raw.set_channel_types({c: "eeg" for c in wanted})
    raw.set_montage("standard_1005", on_missing="ignore")
    return raw


# ---------------- unit lists ----------------
def units(task):
    if task == "sleep":
        return sorted({re.search(r"(sub-[^/]+)", p).group(1) for p in glob.glob(f"{D}/ds005555/sub-*/eeg/*psg_eeg.edf")}, key=lambda s: int(s[4:]))
    if task == "eoec":
        return sorted({re.search(r"(sub-[^/]+)", p).group(1) for p in glob.glob(f"{D}/ds004148/sub-*/ses-session1/eeg/*eyesopen_eeg.vhdr")})
    if task == "mi":
        return sorted({re.search(r"(sub-[^/]+)", p).group(1) for p in glob.glob(f"{D}/ds004362/sub-*/eeg/*run-4_eeg.set")} - MI_EXCLUDE)
    if task == "age":
        return sorted({re.search(r"(sub-[^/]+)", p).group(1) for p in glob.glob(f"{D}/ds005385/sub-*/ses-1/eeg/*EyesClosed_acq-pre_eeg.edf")})
    if task == "p300":
        return sorted({re.search(r"(sub-[^/]+)", p).group(1) for p in glob.glob(f"{D}/ds003061/sub-*/eeg/*_eeg.set")})
    if task == "seizure":
        return sorted({re.search(r"(sub-[^/]+)", p).group(1) for p in glob.glob(f"{D}/ds004100/sub-*/ses-*/ieeg/*_ieeg.edf")})
    raise ValueError(task)


# ---------------- per-task window extraction ----------------
# each returns dict(raw_ubm=<Raw for processor>, ubm_starts, ubm_dur, hand_sig (C,T) µV, hand_starts, hand_dur,
#                   ch, y, meta(dict of arrays), chunk (index of the item each UBM window belongs to))

def items_sleep(unit):
    f = glob.glob(f"{D}/ds005555/{unit}/eeg/*psg_eeg.edf")[0]
    ev = pd.read_csv(f.replace("_eeg.edf", "_events.tsv"), sep="\t")
    raw = mne.io.read_raw_edf(f, preload=True)
    raw = raw.pick(["PSG_" + c for c in lib.SLEEP_CH]).rename_channels({"PSG_" + c: c for c in lib.SLEEP_CH})
    raw.set_channel_types({c: "eeg" for c in lib.SLEEP_CH}); raw.set_montage("standard_1005")
    dur = raw.n_times / raw.info["sfreq"]
    ev = ev[ev.stage_hum.isin([0, 1, 2, 3, 4]) & (ev.onset + 30 <= dur)]
    rng = rng_for(unit)
    keep = []
    for s, d in ev.groupby("stage_hum"):
        keep += list(rng.choice(d.index.values, min(40, len(d)), replace=False))
    ev = ev.loc[sorted(keep)]
    on = ev.onset.values.astype(float)
    return [dict(raw=raw, starts=on + 7, dur=16.0, y=ev.stage_hum.values.astype(int), meta=dict(onset=on))]


def items_eoec(unit):
    out = []
    for task, y in (("eyesopen", 0), ("eyesclosed", 1)):
        f = glob.glob(f"{D}/ds004148/{unit}/ses-session1/eeg/*task-{task}_eeg.vhdr")[0]
        raw = pick_rename(mne.io.read_raw_brainvision(f, preload=True), lib.TEN20)
        dur = raw.n_times / raw.info["sfreq"]
        st = np.array([8.0 + 8 * i for i in range(20) if 8.0 + 8 * i + 8 <= dur])
        out.append(dict(raw=raw, starts=st, dur=8.0, y=np.full(len(st), y), meta=dict(start=st)))
    return out


def items_age(unit):
    f = glob.glob(f"{D}/ds005385/{unit}/ses-1/eeg/*EyesClosed_acq-pre_eeg.edf")[0]
    raw = pick_rename(mne.io.read_raw_edf(f, preload=True), lib.TEN20)
    dur = raw.n_times / raw.info["sfreq"]
    st = np.array([8.0 + 8 * i for i in range(10) if 8.0 + 8 * i + 8 <= dur])
    P = pd.read_csv(f"{D}/ds005385/participants.tsv", sep="\t") if os.path.exists(f"{D}/ds005385/participants.tsv") \
        else pd.read_csv("https://s3.amazonaws.com/openneuro.org/ds005385/participants.tsv", sep="\t")
    age = float(P.set_index("participant_id").loc[unit, "age"])
    return [dict(raw=raw, starts=st, dur=8.0, y=np.full(len(st), age), meta=dict(start=st))]


def items_mi(unit):
    out = []
    for run in (4, 8, 12):
        f = glob.glob(f"{D}/ds004362/{unit}/eeg/*run-{run}_eeg.set")[0]
        raw = pick_rename(mne.io.read_raw_eeglab(f, preload=True), lib.MI_CH)
        dur = raw.n_times / raw.info["sfreq"]
        a = raw.annotations
        on, y = [], []
        for o, d in zip(a.onset, a.description):
            if d in ("TASK2T1", "TASK2T2") and o >= 2.0 and o + 4.0 <= dur:
                on.append(o); y.append(0 if d == "TASK2T1" else 1)
        on = np.array(on)
        out.append(dict(raw=raw, starts=on, dur=4.0, y=np.array(y), meta=dict(onset=on, run=np.full(len(on), run)),
                        base_starts=on - 2.0))
    return out


def items_p300(unit):
    out = []
    rng = rng_for(unit)
    for f in sorted(glob.glob(f"{D}/ds003061/{unit}/eeg/*_eeg.set")):
        run = int(re.search(r"run-(\d+)", f).group(1))
        raw = mne.io.read_raw_eeglab(f, preload=True)
        eeg = [c for c in raw.ch_names if not c.startswith("EXG")]
        raw.pick(eeg).set_eeg_reference("average", verbose=False)  # BioSemi CMS/DRL: needs a reference
        raw = pick_rename(raw, lib.TEN20)
        dur = raw.n_times / raw.info["sfreq"]
        a = raw.annotations
        tg = [o for o, d in zip(a.onset, a.description) if d.startswith("oddball") and o >= 0.2 and o + 0.8 <= dur]
        st = [o for o, d in zip(a.onset, a.description) if d == "standard" and o >= 0.2 and o + 0.8 <= dur]
        st = sorted(rng.choice(st, min(len(st), 2 * len(tg)), replace=False))
        on = np.array(list(tg) + list(st)); y = np.array([1] * len(tg) + [0] * len(st))
        o = np.argsort(on); on, y = on[o], y[o]
        out.append(dict(raw=raw, starts=on - 0.2, dur=1.0, y=y, meta=dict(onset=on, run=np.full(len(on), run))))
    return out


ON = re.compile(r"(sz event|eeg sz|seizure onset|sz onset|^onset|eeg onset|ictal onset|\bsz\b(?!.*(off|end)))", re.I)
OFF = re.compile(r"(offset|\bend\b|sz off|electrographic end|seizure end|eeg off|szoff)", re.I)


def seizure_runs(unit):
    rows = []
    for vh in sorted(glob.glob(f"{D}/ds004100/{unit}/ses-*/ieeg/*_ieeg.edf")):
        base = vh[:-len("_ieeg.edf")]
        task = re.search(r"task-([a-z]+)", base).group(1)
        on = off = None
        if os.path.exists(base + "_events.tsv"):
            e = pd.read_csv(base + "_events.tsv", sep="\t")
            for _, r in e.iterrows():
                t = str(r["trial_type"])
                if OFF.search(t) and on is not None and off is None:
                    off = float(r["onset"])
                elif ON.search(t) and not OFF.search(t) and on is None:
                    on = float(r["onset"])
        rows.append(dict(vhdr=vh, base=base, task=task, onset=on, offset=off))
    return rows


def items_seizure(unit):
    runs = seizure_runs(unit)
    has_ict = any(r["task"] == "ictal" and r["onset"] is not None and r["offset"] is not None and r["offset"] - r["onset"] >= 8 for r in runs)
    has_inter = any(r["task"] == "interictal" for r in runs)
    if not (has_ict and has_inter):
        return []
    out = []
    for r in runs:
        ch = pd.read_csv(r["base"] + "_channels.tsv", sep="\t")
        st = ch.get("status", pd.Series(["good"] * len(ch))).astype(str).str.lower()
        good = ch[(st != "bad") & ch["type"].astype(str).str.upper().isin(["ECOG", "SEEG"])].name.tolist()
        if len(good) < 8:
            continue
        sel = [good[int(i)] for i in np.linspace(0, len(good) - 1, 8).round()]
        raw = mne.io.read_raw_edf(r["vhdr"], preload=False)
        sel = [c for c in sel if c in raw.ch_names]
        if len(sel) < 8:
            continue
        raw = raw.pick(sel).load_data()
        dummy = lib.TEN20[:8]
        raw.rename_channels(dict(zip(sel, dummy))); raw.set_channel_types({c: "eeg" for c in dummy})
        raw.set_montage("standard_1005")
        dur = raw.n_times / raw.info["sfreq"]
        if r["task"] == "ictal":
            if r["onset"] is None or r["offset"] is None:
                continue
            s = np.arange(r["onset"], min(r["offset"], dur) - 8 + 1e-9, 8.0); y = 1
        else:
            allw = np.arange(0, dur - 8 + 1e-9, 8.0)
            s = allw[np.linspace(0, len(allw) - 1, min(30, len(allw))).round().astype(int)] if len(allw) else allw; y = 0
        if len(s) == 0:
            continue
        out.append(dict(raw=raw, starts=s, dur=8.0, y=np.full(len(s), y),
                        meta=dict(start=s, run=np.full(len(s), os.path.basename(r["base"])))))
    return out


ITEMS = dict(sleep=items_sleep, eoec=items_eoec, age=items_age, mi=items_mi, p300=items_p300, seizure=items_seizure)


# ---------------- main ----------------
def build(task, unit, dry=False):
    out_path = f"{lib.WORK}/{task}/{unit}.npz"
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    if os.path.exists(out_path) and not dry:
        print("exists", out_path); return
    items = ITEMS[task](unit)
    if not items:
        lib.atomic_savez(out_path, empty=np.array(1)); print("no usable data", unit); return
    if dry:
        items = [dict(it, starts=it["starts"][:4], y=it["y"][:4], meta={k: v[:4] for k, v in it["meta"].items()},
                      **({"base_starts": it["base_starts"][:4]} if "base_starts" in it else {})) for it in items[:2]]
    acc = {k: [] for k in ("y", "ubm", "perm", "hand", "hand_scaled")}
    meta = {}
    extra = {k: [] for k in ("cov_mu", "cov_beta", "erd", "erp")}
    hand_names = None
    for it in items:
        raw, st, dur = it["raw"], np.asarray(it["starts"], float), it["dur"]
        ch = raw.ch_names
        sig = lib.hand_signal(raw)
        chunk_dur = 8.0 if task == "sleep" else dur
        sub_starts = np.concatenate([st + 8.0 * i for i in range(2)]) if task == "sleep" else st
        x, pos = lib.ubm_inputs(raw, sub_starts, chunk_dur)
        if task == "seizure":
            W, C, T = x.shape
            eu = lib.embed_single(x.reshape(W * C, T)).reshape(W, C, -1).mean(1)
            ep = lib.embed_single(x.reshape(W * C, T), perm=0).reshape(W, C, -1).mean(1)
        else:
            eu, ep = lib.embed(x, pos), lib.embed(x, pos, perm=0)
        hs = lib.per_channel(x)  # HAND_scaled on processor input
        if task == "sleep":
            n = len(st)
            eu, ep = (eu[:n] + eu[n:]) / 2, (ep[:n] + ep[n:]) / 2
            hs = (hs[:n] + hs[n:]) / 2
        hs = hs.reshape(len(st), -1) if task != "seizure" else np.concatenate([hs.mean(1), hs.std(1), hs.max(1)], 1)
        xh = lib.cut(sig, st, dur)
        if task == "seizure":
            h, hn = lib.hand_ieeg(xh)
        else:
            h, hn = [], None
            for i in range(0, len(xh), 64):
                hb, hn = lib.hand_general(xh[i:i + 64], ch)
                h.append(hb)
            h = np.concatenate(h)
        hand_names = hn
        if task == "mi":
            xb = lib.cut(sig, it["base_starts"], 2.0)
            pt, pb = lib.per_channel(xh), lib.per_channel(xb)
            im, ib = lib.PER_CH.index("logpow_alpha"), lib.PER_CH.index("logpow_beta")
            erd = np.concatenate([pt[..., im] - pb[..., im], pt[..., ib] - pb[..., ib]], 1)
            c3, c4 = ch.index("C3"), ch.index("C4")
            lat = np.stack([erd[:, c3] - erd[:, c4], erd[:, len(ch) + c3] - erd[:, len(ch) + c4]], 1)
            extra["erd"].append(np.concatenate([erd, lat], 1))
            extra["cov_mu"].append(lib.band_cov(xh, 8, 13)); extra["cov_beta"].append(lib.band_cov(xh, 13, 30))
        if task == "p300":
            xe = xh - xh[..., :40].mean(-1, keepdims=True)  # baseline -0.2..0
            bins = np.stack([xe[..., 40 + 10 * b:40 + 10 * (b + 1)].mean(-1) for b in range(16)], -1)  # 50 ms bins, 0-0.8 s
            t0 = 40
            def mwin(a, b):
                return xe[..., t0 + int(a * lib.FS):t0 + int(b * lib.FS)].mean(-1)
            comps = [mwin(.08, .15), mwin(.15, .25), mwin(.20, .30), mwin(.25, .50)]
            mid = [ch.index(c) for c in ("Fz", "Cz", "Pz")]
            seg = xe[:, mid, t0 + 50:t0 + 120]
            pk, lat = seg.max(-1), (seg.argmax(-1) + 50) / lib.FS
            erp = np.concatenate([bins.reshape(len(xe), -1)] + [c[:, mid] for c in comps] + [pk, lat], 1)
            extra["erp"].append(erp)
        acc["y"].append(it["y"]); acc["ubm"].append(eu); acc["perm"].append(ep)
        acc["hand"].append(h); acc["hand_scaled"].append(hs)
        for k, v in it["meta"].items():
            meta.setdefault(k, []).append(np.asarray(v))
    res = {k: np.concatenate(v) for k, v in acc.items()}
    res.update({f"meta_{k}": np.concatenate(v) for k, v in meta.items()})
    res.update({k: np.concatenate(v) for k, v in extra.items() if v})
    res["hand_names"] = np.array(hand_names)
    res["unit"] = np.array(unit)
    if dry:
        for k, v in res.items():
            print(k, getattr(v, "shape", v), np.isfinite(v).all() if np.asarray(v).dtype.kind == "f" else "")
        return
    lib.atomic_savez(out_path, **res)
    print("saved", task, unit, res["ubm"].shape, flush=True)


if __name__ == "__main__":
    task, unit = sys.argv[1], sys.argv[2]
    if unit == "list":
        print("\n".join(units(task)))
    else:
        build(task, unit, dry="--dry" in sys.argv)
