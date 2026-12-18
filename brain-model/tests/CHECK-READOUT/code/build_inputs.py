"""Lean rebuild for CHECK: cache the exact UBM-small processor input (x, channel_positions) + HAND13 + TA
per subject, same windows / channels / CAR / stage caps / seeds as #89's build_boas.py and build_h4572.py.
usage: build_inputs.py boas sub-N | h4572 sub-XX"""
import sys, os, re, shutil, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib, s3, mne
kind, sub = sys.argv[1], sys.argv[2]
C = "DATA_DIR/data/hypcache"; out = f"{C}/{kind}_{sub}.npz"
if os.path.exists(out): sys.exit(0)
def feats(data, sf, starts):
    inp = lib.preprocess(lib.make_raw(data, sf, lib.CH), starts)
    x = np.asarray(inp["x"], np.float32)
    return dict(x=x.astype(np.float16), pos=np.asarray(inp["channel_positions"], np.float32),
                hand=lib.hand_features(x), ta=lib.theta_alpha(x).astype(np.float32))
if kind == "boas":
    D = "DATA_DIR/data/boas"; B = "https://s3.amazonaws.com/openneuro.org/ds005555"
    keys = dict(s3.listing(f"ds005555/{sub}/eeg/"))
    for f in (f"{sub}_task-Sleep_acq-psg_eeg.edf", f"{sub}_task-Sleep_acq-psg_events.tsv"):
        s3.fetch(f"ds005555/{sub}/eeg/{f}", keys[f"ds005555/{sub}/eeg/{f}"], f"{D}/{f}")
    raw = mne.io.read_raw_edf(f"{D}/{sub}_task-Sleep_acq-psg_eeg.edf", include=["PSG_" + c for c in lib.CH], preload=True)
    raw.reorder_channels(["PSG_" + c for c in lib.CH]); raw.resample(200.0)
    data = lib.car(raw.get_data() * 1e6); sf = raw.info["sfreq"]; dur = data.shape[1] / sf
    ev = pd.read_csv(f"{D}/{sub}_task-Sleep_acq-psg_events.tsv", sep="\t")
    ev = ev[ev.stage_hum.isin([0, 1, 2, 3, 4])].reset_index(drop=True)
    ev = ev[ev.onset + 19 <= dur]
    rng = np.random.default_rng(int(sub.split("-")[1]))
    cap = {0: 120, 1: 10**6, 2: 100, 3: 100, 4: 100}
    keep = []
    for st, g in ev.groupby("stage_hum"):
        idx = g.index.values
        keep += list(idx if len(idx) <= cap[st] else rng.choice(idx, cap[st], replace=False))
    ev = ev.loc[sorted(keep)]
    starts = (ev.onset.values + 11.0).astype(float)
    f = feats(data, sf, starts)
    pid = pd.read_csv(f"{D}/participants.tsv", sep="\t").set_index("participant_id").loc[sub, "pid"]
    lib.atomic_save(out, stage=ev.stage_hum.values.astype(np.int8), t=starts.astype(np.float32), pid=np.array(int(pid)), **f)
    for f_ in os.listdir(D):
        if f_.startswith(sub + "_"): os.remove(f"{D}/{f_}")
    print(sub, len(starts), np.bincount(ev.stage_hum.values, minlength=5), flush=True)
else:
    D = f"DATA_DIR/data/h4572/{sub}"
    files = [(k, s) for k, s in s3.listing(f"ds004572/{sub}/") if re.search(r"_eeg\.(vhdr|vmrk|eeg)$", k)]
    import concurrent.futures as cf
    with cf.ThreadPoolExecutor(4) as ex:
        list(ex.map(lambda ks: s3.fetch(ks[0], ks[1], f"{D}/{os.path.basename(ks[0])}"), files))
    vh = {re.search(r"task-([a-z]+\d)", k).group(1): f"{D}/{os.path.basename(k)}" for k, _ in files if k.endswith(".vhdr")}
    order = ["baseline1"] + [f"{p}{i}" for i in range(1, 5) for p in ("induction", "experience")] + ["baseline2"]
    segs, datas = [], []
    for t in order:
        if t not in vh: continue
        r = mne.io.read_raw_brainvision(vh[t], preload=False)
        need = lib.CH + ["Fp1", "Fp2"]
        if not all(c in r.ch_names for c in need):
            print("MISSING CHANNELS", sub, t); continue
        r.pick(need).load_data().resample(200.0)
        d = r.get_data() * 1e6; segs.append((t, d.shape[1] / 200.0)); datas.append(d)
    sf = 200.0; data_all = np.concatenate(datas, 1); eeg = lib.car(data_all[:6])
    starts, seg, pos, tin = [], [], [], []; t0 = 0.0
    for (t, dur) in segs:
        p = 0 if t == "baseline1" else 5 if t == "baseline2" else int(t[-1])
        for s in np.arange(4.0, dur - 4.0 - lib.WIN + 1e-9, lib.WIN):
            starts.append(t0 + s); seg.append(t); pos.append(p); tin.append(s)
        t0 += dur
    f = feats(eeg, sf, np.array(starts))
    lib.atomic_save(out, seg=np.array(seg), tpos=np.array(pos, np.int8), t_in_seg=np.array(tin, np.float32), **f)
    shutil.rmtree(D, ignore_errors=True)
    print(sub, len(starts), "segments", len(segs), flush=True)
