"""Build windows for one recording unit in a fresh process.
usage: build.py mac <sub> <ses> <task> | build.py ohsu <sub> | build.py wsu <sub>
Writes $WORK/<unit>.npz with x (W,C,400) processor output, hand (W,C,14), emg (W,C), kind, and metadata."""
import glob
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import w2lib as L  # noqa: E402
import mne  # noqa: E402

mne.set_log_level("ERROR")


def read_edf(path, include=None):
    r = mne.io.read_raw_edf(path, preload=False)
    if include is not None:
        r.pick(include)
    r.load_data()
    return r


def build_mac(sub, ses, task):
    unit = f"mac_{sub}_{ses}_{task}"
    out = f"{L.WORK}/{unit}.npz"
    base = f"{L.RAW}/ds006890/{sub}/{ses}/ieeg/{sub}_{ses}"
    X, H, E, K, T, I, info = [], [], [], [], [], [], {}
    for run_task in ["rest", task]:
        stem = f"{base}_task-{run_task}_run-01"
        r = read_edf(stem + "_ieeg.edf")
        sf = r.info["sfreq"]
        dur = r.n_times / sf
        d = r.get_data(picks=L.MAC_CH)
        interp = r.get_data(picks=["Misc_InterpMask"])[0] if "Misc_InterpMask" in r.ch_names else np.zeros(r.n_times)
        ext = r.get_data(picks=["EXT01"])[0] if "EXT01" in r.ch_names else None
        info[f"{run_task}_ext01_std"] = float(ext.std()) if ext is not None else None
        info[f"{run_task}_ext01_nuniq"] = int(len(np.unique(np.round(ext, 9)))) if ext is not None else None
        info[f"{run_task}_sfreq"] = sf
        ev = pd.read_csv(stem + "_events.tsv", sep="\t")
        info[f"{run_task}_event_types"] = ev.trial_type.value_counts().to_dict()
        kinds = {}
        if run_task == "rest":
            row = ev[ev.trial_type == "rest_start"].iloc[0]
            on, du = float(row.onset), float(row.duration)
            st = list(np.arange(on, on + du - L.WIN + 1e-9, L.WIN))
            kinds["rest"] = L.valid_starts(st, dur)[:60]
        else:
            mv = ev[ev.trial_type == "movement_start"]
            if len(mv) == 0:
                mv = ev[ev.trial_type == "movement_done"]
            on = np.sort(mv.onset.astype(float).values)
            kinds["move"] = L.valid_starts([t - 0.5 for t in on], dur)[:60]
            iti = [a + 3.0 for a, b in zip(on[:-1], on[1:]) if b - a >= 6.0]
            kinds["iti"] = L.valid_starts(iti, dur)[:60]
            info["move_side"] = mv.response_type.value_counts().to_dict()
        for k, st in kinds.items():
            if not st:
                continue
            w = L.cut(d, sf, st)
            fr = L.cut(interp[None], sf, st)[:, 0].mean(-1)
            x = L.proc_windows(d, sf, st)
            h, e = L.hand_channel_feats(w, sf)
            X.append(x); H.append(h); E.append(e); K += [k] * len(st); T += list(st); I.append(fr)
    scans = pd.read_csv(f"{L.RAW}/ds006890/{sub}/{ses}/{sub}_{ses}_scans.tsv", sep="\t")
    acq = {os.path.basename(f).split("_task-")[1].split("_ieeg")[0]: t for f, t in zip(scans.filename, scans.acq_time)}
    info["acq_rest"] = acq.get("rest_run-01")
    info["acq_task"] = acq.get(f"{task}_run-01")
    L.atomic_save(out, x=np.concatenate(X), hand=np.concatenate(H), emg=np.concatenate(E), kind=np.array(K),
                  start=np.array(T), interp=np.concatenate(I), chans=np.array(L.MAC_CH),
                  info=json.dumps(info), unit=unit, session=f"{sub}_{ses}", movetype=task, subject=sub)
    print(unit, len(K), {k: K.count(k) for k in set(K)}, info.get("rest_ext01_nuniq"), info.get(f"{task}_ext01_nuniq"))


def pick_channels(chtsv, eltsv, scale, types):
    ch = pd.read_csv(chtsv, sep="\t")
    el = pd.read_csv(eltsv, sep="\t")
    ch = ch[ch.type.str.upper().isin(types) & (ch.status.astype(str).str.lower() == "good")]
    norm = lambda n: str(n).replace(" ", "").upper()
    keep = {norm(n): n for n in ch.name}
    el = el[el.name.map(norm).isin(keep)].copy()
    el["name"] = el.name.map(lambda n: keep[norm(n)])
    xyz = el[["x", "y", "z"]].apply(pd.to_numeric, errors="coerce").values * scale
    ok = np.isfinite(xyz).all(1)
    el, xyz = el[ok], xyz[ok]
    dist = np.min(np.linalg.norm(xyz[:, None, :] - L.HAND_TARGETS[None], axis=-1), axis=1)
    order = np.argsort(dist)[:8]
    names = el.name.values[order].tolist()
    slots = [L.slot_label(xyz[i]) for i in order]
    return names, slots, dist[order].tolist(), xyz[order].tolist()


def build_ohsu(sub):
    unit = f"ohsu_{sub}"
    base = f"{L.RAW}/ds004473/{sub}/ieeg/{sub}"
    names, slots, dist, xyz = pick_channels(f"{base}_task-SlowFast_channels.tsv",
                                            f"{base}_space-ACPC_electrodes.tsv", 1000.0, {"SEEG", "ECOG"})
    r = mne.io.read_raw_edf(f"{base}_task-SlowFast_ieeg.edf", preload=False)
    m = {c.replace("POL ", "").replace("EEG ", "").replace(" ", "").upper(): c for c in r.ch_names}
    r.pick([m[n.replace(" ", "").upper()] for n in names]); r.load_data()
    sf = r.info["sfreq"]; dur = r.n_times / sf
    d = r.get_data()
    ev = pd.read_csv(f"{base}_task-SlowFast_events.tsv", sep="\t")
    ev["t"] = ev["sample"] / sf
    resp = np.sort(ev[ev.trial_type == "Response"].t.values)
    fix = np.sort(ev[ev.trial_type == "Fixation"].t.values)
    move = L.valid_starts([t - 0.5 for t in resp], dur)[:150]
    rest = []
    for F in fix:
        prev = resp[resp < F]
        if len(prev) and F - 2.0 >= prev[-1] + 2.5:
            rest.append(F - 2.0)
    rest = L.valid_starts(rest, dur)[:150]
    save_human(unit, d, sf, {"move": move, "rest": rest}, names, slots, dist, xyz, "OHSU", sub)


def build_wsu(sub):
    unit = f"wsu_{sub}"
    X, H, E, K, T = [], [], [], [], []
    names = slots = dist = xyz = None
    for ses in ["task", "base"]:
        for edf in sorted(glob.glob(f"{L.RAW}/ds004770/{sub}/ses-{ses}/ieeg/*_ieeg.edf")):
            stem = edf[:-len("_ieeg.edf")]
            if names is None:
                names, slots, dist, xyz = pick_channels(stem + "_channels.tsv", stem + "_electrodes.tsv", 1.0, {"ECOG", "SEEG"})
            r = mne.io.read_raw_edf(edf, preload=False)
            m = {c.replace("POL ", "").replace("EEG ", "").replace(" ", "").upper(): c for c in r.ch_names}
            ann = r.annotations
            r.pick([m[n.replace(" ", "").upper()] for n in names]); r.load_data()
            sf = r.info["sfreq"]; dur = r.n_times / sf
            d = r.get_data()
            kinds = {}
            if ses == "task":
                taps = np.sort([o for o, s in zip(ann.onset, ann.description) if s.strip().endswith(("401", "501"))])
                kept = []
                for t in taps:
                    if not kept or t - kept[-1] >= 1.5:
                        kept.append(t)
                kinds["move"] = L.valid_starts([t - 0.5 for t in kept], dur)[:150]
            else:
                kinds["rest"] = L.valid_starts([o for o, s in zip(ann.onset, ann.description) if s.strip().endswith("601")], dur)
            for k, st in kinds.items():
                if not st:
                    continue
                w = L.cut(d, sf, st)
                h, e = L.hand_channel_feats(w, sf)
                X.append(L.proc_windows(d, sf, st)); H.append(h); E.append(e); K += [k] * len(st); T += list(st)
    L.atomic_save(f"{L.WORK}/{unit}.npz", x=np.concatenate(X), hand=np.concatenate(H), emg=np.concatenate(E),
                  kind=np.array(K), start=np.array(T), chans=np.array(names), slots=np.array(slots),
                  info=json.dumps({"dist_mm": dist, "xyz": xyz}), unit=unit, session=unit, centre="WSU", subject=sub)
    print(unit, len(K), {k: K.count(k) for k in set(K)}, list(zip(names, slots, np.round(dist, 1))))


def save_human(unit, d, sf, kinds, names, slots, dist, xyz, centre, sub):
    X, H, E, K, T = [], [], [], [], []
    for k, st in kinds.items():
        w = L.cut(d, sf, st)
        h, e = L.hand_channel_feats(w, sf)
        X.append(L.proc_windows(d, sf, st)); H.append(h); E.append(e); K += [k] * len(st); T += list(st)
    L.atomic_save(f"{L.WORK}/{unit}.npz", x=np.concatenate(X), hand=np.concatenate(H), emg=np.concatenate(E),
                  kind=np.array(K), start=np.array(T), chans=np.array(names), slots=np.array(slots),
                  info=json.dumps({"dist_mm": dist, "xyz": xyz, "sfreq": sf}), unit=unit, session=unit, centre=centre, subject=sub)
    print(unit, len(K), {k: K.count(k) for k in set(K)}, list(zip(names, slots, np.round(dist, 1))))


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "mac":
        build_mac(*sys.argv[2:5])
    elif mode == "ohsu":
        build_ohsu(sys.argv[2])
    elif mode == "wsu":
        build_wsu(sys.argv[2])
