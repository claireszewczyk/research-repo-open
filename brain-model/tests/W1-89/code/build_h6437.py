"""ds006437 subject -> per-window features. Each visit (ses-1/4/8: baseline then hypnotherapy) is one
robust-scaling recording; ses-0 baseline is its own. Phase label = last hypnotherapist key press."""
import sys, os, re, shutil, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib, embed_util, s3, mne
sub = sys.argv[1]
C = os.environ.get("CACHE", "DATA_DIR/work/cache"); D = f"DATA_DIR/data/h6437/{sub}"
out = f"{C}/h6437_{sub}.npz"
if os.path.exists(out): sys.exit(0)
try: os.mkdir(f"{C}/lock_{os.path.basename(out)}")   # lets two worker loops run safely in opposite orders
except FileExistsError: sys.exit(0)
files = s3.listing(f"ds006437/{sub}/")
import concurrent.futures as _cf
_need = [(k, s) for k, s in files if re.search(r"_(eeg\.set|eeg\.fdt|events\.tsv)$", k)]
with _cf.ThreadPoolExecutor(4) as _ex:
    list(_ex.map(lambda ks: s3.fetch(ks[0], ks[1], f"{D}/{os.path.basename(ks[0])}"), _need))
sets = sorted(f for f in os.listdir(D) if f.endswith("_eeg.set"))
rows, feats = [], []
for ses in sorted({re.search(r"ses-(\d+)", f).group(1) for f in sets}, key=int):
    parts = [f for f in sets if f"ses-{ses}_" in f]
    parts = sorted(parts, key=lambda f: 0 if "baseline" in f else 1)      # baseline first, then hypnotherapy
    datas, segs = [], []
    for fn in parts:
        r = mne.io.read_raw_eeglab(f"{D}/{fn}", preload=True)
        need = lib.CH + ["Fp1", "Fp2"]
        if not all(c in r.ch_names for c in need): print("MISSING CH", fn); continue
        r.pick(need).resample(200.0)
        datas.append(r.get_data() * 1e6); segs.append((fn, r.n_times / 200.0))
    if not datas: continue
    data_all = np.concatenate(datas, 1); eeg = lib.car(data_all[:6])
    fpocc = data_all[6:8].mean(0) - data_all[4:6].mean(0)
    starts, meta, t0 = [], [], 0.0
    for fn, dur in segs:
        kind = "baseline" if "baseline" in fn else "hyp"
        evf = f"{D}/{fn.replace('_eeg.set', '_events.tsv')}"
        ev = pd.read_csv(evf, sep="\t") if os.path.exists(evf) else pd.DataFrame(columns=["onset", "value"])
        ev = ev.sort_values("onset")
        for s in np.arange(4.0, dur - 4.0 - lib.WIN + 1e-9, lib.WIN):
            prev = ev[ev.onset <= s]
            phase = str(prev.value.iloc[-1])[0] if (kind == "hyp" and len(prev)) else ("pre" if kind == "hyp" else "base")
            since = float(s - prev.onset.iloc[-1]) if (kind == "hyp" and len(prev)) else np.nan
            starts.append(t0 + s); meta.append((int(ses), kind, phase, s, since, t0 + s))
        t0 += dur
    f = embed_util.features(eeg, 200.0, np.array(starts))
    f["blinks"] = embed_util.blink_counts(fpocc, 200.0, np.array(starts))
    feats.append(f); rows += meta
keys = feats[0].keys()
F = {k: np.concatenate([f[k] for f in feats]) for k in keys}
m = pd.DataFrame(rows, columns=["ses", "kind", "phase", "t_in_seg", "t_since_phase", "t_session"])
lib.atomic_save(out, ses=m.ses.values.astype(np.int8), kind=m.kind.values.astype(str), phase=m.phase.values.astype(str),
                t_in_seg=m.t_in_seg.values.astype(np.float32), t_since_phase=m.t_since_phase.values.astype(np.float32),
                t_session=m.t_session.values.astype(np.float32), **F)
print(sub, len(m), m.groupby(["ses", "kind"]).size().to_dict())
if "--keep-raw" not in sys.argv: shutil.rmtree(D, ignore_errors=True)
