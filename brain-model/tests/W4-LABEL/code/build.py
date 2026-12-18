"""build.py <task> <unit> | <task> list : one fresh process per person.
Reads raw, cuts windows (same windows as CHECK home-turf), computes HAND (µV; + ERD for MI) and token-mean
embeddings for UBM-small, PERM-small, UBM-base, PERM-base. Writes WORK/<task>/<unit>.npz atomically.
Optionally (W4_TOKENS=1) also saves UBM-base and PERM-base tokens (fp16) for the attention-pooling secondary."""
import glob, os, re, sys, zlib
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib  # noqa: E402
import mne  # noqa: E402
mne.set_log_level("ERROR")
D = lib.DATA
MI_EXCLUDE = {"sub-088", "sub-092", "sub-100", "sub-104"}  # as in CHECK home-turf (bad sampling rate / annotations)
ENCODERS = [("ubm_s", "small", None), ("perm_s", "small", lib.PERM_SEED),
            ("ubm_b", "base", None), ("perm_b", "base", lib.PERM_SEED)]


def rng_for(unit):
    return np.random.default_rng(zlib.crc32(unit.encode()))


def pick_rename(raw, wanted):
    low = {c.lower().strip("."): c for c in raw.ch_names}
    m = {low[w.lower()]: w for w in wanted if w.lower() in low}
    missing = [w for w in wanted if w.lower() not in low]
    if missing:
        raise RuntimeError(f"missing channels {missing}")
    raw = raw.copy().pick(list(m)).rename_channels(m)
    raw.reorder_channels(wanted)
    raw.set_channel_types({c: "eeg" for c in wanted})
    raw.set_montage("standard_1005", on_missing="ignore")
    return raw


def units(task):
    if task == "sleep":
        return sorted({re.search(r"(sub-[^/]+)", p).group(1) for p in glob.glob(f"{D}/ds005555/sub-*/eeg/*psg_eeg.edf")}, key=lambda s: int(s[4:]))
    if task == "eoec":
        return sorted({re.search(r"(sub-[^/]+)", p).group(1) for p in glob.glob(f"{D}/ds004148/sub-*/ses-session1/eeg/*eyesopen_eeg.vhdr")})
    if task == "mi":
        return sorted({re.search(r"(sub-[^/]+)", p).group(1) for p in glob.glob(f"{D}/ds004362/sub-*/eeg/*run-4_eeg.set")} - MI_EXCLUDE)
    raise ValueError(task)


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


def items_mi(unit):
    out = []
    for run in (4, 8, 12):
        f = glob.glob(f"{D}/ds004362/{unit}/eeg/*run-{run}_eeg.set")[0]
        raw = pick_rename(mne.io.read_raw_eeglab(f, preload=True), lib.MI_CH)
        dur = raw.n_times / raw.info["sfreq"]
        on, y = [], []
        for o, d in zip(raw.annotations.onset, raw.annotations.description):
            if d in ("TASK2T1", "TASK2T2") and o >= 2.0 and o + 4.0 <= dur:
                on.append(o); y.append(0 if d == "TASK2T1" else 1)
        on = np.array(on)
        out.append(dict(raw=raw, starts=on, dur=4.0, y=np.array(y), meta=dict(onset=on, run=np.full(len(on), run)),
                        base_starts=on - 2.0))
    return out


ITEMS = dict(sleep=items_sleep, eoec=items_eoec, mi=items_mi)


def build(task, unit):
    out_path = f"{lib.WORK}/{task}/{unit}.npz"
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    if os.path.exists(out_path):
        print("exists", out_path); return
    tokens = os.environ.get("W4_TOKENS") == "1"
    items = ITEMS[task](unit)
    acc = {k: [] for k in ["y", "hand", "erd", "fileidx"] + [e[0] for e in ENCODERS]}
    tok = {"tok_b": [], "tok_pb": []}
    meta = {}
    hand_names = None
    for fi, it in enumerate(items):
        raw, st, dur = it["raw"], np.asarray(it["starts"], float), it["dur"]
        ch = raw.ch_names
        sig = lib.hand_signal(raw)
        if task == "sleep":   # two 8-s UBM windows per 16-s segment, averaged (as in CHECK home-turf)
            chunk_dur, sub_starts = 8.0, np.concatenate([st, st + 8.0])
        else:
            chunk_dur, sub_starts = dur, st
        for key, size, perm in ENCODERS:
            x, pos = lib.ubm_inputs(raw, sub_starts, chunk_dur, size)
            if tokens and size == "base":
                import torch
                enc = lib.encoder(size, perm); T = []
                with torch.no_grad():
                    for i in range(0, len(x), 32):
                        xb = torch.tensor(x[i:i + 32]); pb = torch.tensor(np.broadcast_to(pos, (len(xb),) + pos.shape).copy())
                        T.append(enc(x=xb, channel_positions=pb).float().numpy().astype(np.float16))
                T = np.concatenate(T); e = T.astype(np.float32).mean(1)
                if task == "sleep":
                    n = len(st); T = np.concatenate([T[:n], T[n:]], 1)  # tokens of both halves
                tok["tok_b" if perm is None else "tok_pb"].append(T)
            else:
                e = lib.embed(x, pos, size, perm)
            if task == "sleep":
                n = len(st); e = (e[:n] + e[n:]) / 2
            acc[key].append(e.astype(np.float32))
        xh = lib.cut(sig, st, dur)
        h = []
        for i in range(0, len(xh), 64):
            hb, hand_names = lib.hand_general(xh[i:i + 64], ch)
            h.append(hb)
        acc["hand"].append(np.concatenate(h))
        if task == "mi":
            xb = lib.cut(sig, it["base_starts"], 2.0)
            pt, pb = lib.per_channel(xh), lib.per_channel(xb)
            im, ib = lib.PER_CH.index("logpow_alpha"), lib.PER_CH.index("logpow_beta")
            erd = np.concatenate([pt[..., im] - pb[..., im], pt[..., ib] - pb[..., ib]], 1)
            c3, c4 = ch.index("C3"), ch.index("C4")
            lat = np.stack([erd[:, c3] - erd[:, c4], erd[:, len(ch) + c3] - erd[:, len(ch) + c4]], 1)
            acc["erd"].append(np.concatenate([erd, lat], 1).astype(np.float32))
        acc["y"].append(it["y"]); acc["fileidx"].append(np.full(len(st), fi))
        for k, v in it["meta"].items():
            meta.setdefault(k, []).append(np.asarray(v))
    res = {k: np.concatenate(v) for k, v in acc.items() if v}
    res.update({f"meta_{k}": np.concatenate(v) for k, v in meta.items()})
    res["hand_names"] = np.array(hand_names); res["unit"] = np.array(unit)
    for k, v in res.items():
        if np.asarray(v).dtype.kind == "f":
            assert np.isfinite(v).all(), (unit, k)
    lib.atomic_savez(out_path, **res)
    if tokens:
        for k, v in tok.items():
            if v:
                p = f"{lib.WORK}/{task}_tok/{unit}_{k}.npy"; os.makedirs(os.path.dirname(p), exist_ok=True)
                np.save(p + ".tmp.npy", np.concatenate(v)); os.replace(p + ".tmp.npy", p)
    print("saved", task, unit, {k: v.shape for k, v in res.items() if k.startswith(("ubm", "perm", "hand"))}, flush=True)


if __name__ == "__main__":
    task, unit = sys.argv[1], sys.argv[2]
    if unit == "list":
        print("\n".join(units(task)))
    else:
        build(task, unit)
