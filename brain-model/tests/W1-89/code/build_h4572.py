"""ds004572 subject -> per-window features. All 10 files concatenated in protocol order (one robust-scaling
recording per subject, like a BOAS night). Usage: build_h4572.py sub-XX [--keep-raw]"""
import sys, os, re, shutil, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib, embed_util, s3, mne
sub = sys.argv[1]
C = os.environ.get("CACHE", "DATA_DIR/work/cache"); D = f"DATA_DIR/data/h4572/{sub}"
out = f"{C}/h4572_{sub}.npz"
if os.path.exists(out): sys.exit(0)
try: os.mkdir(f"{C}/lock_{os.path.basename(out)}")   # lets two worker loops run safely in opposite orders
except FileExistsError: sys.exit(0)
files = [(k, s) for k, s in s3.listing(f"ds004572/{sub}/") if re.search(r"_eeg\.(vhdr|vmrk|eeg)$", k)]
import concurrent.futures as _cf
with _cf.ThreadPoolExecutor(4) as _ex:   # parallel streams (single-stream S3 is ~3 MB/s here)
    list(_ex.map(lambda ks: s3.fetch(ks[0], ks[1], f"{D}/{os.path.basename(ks[0])}"), files))
vhdrs = {re.search(r"task-([a-z]+\d)", k).group(1): f"{D}/{os.path.basename(k)}" for k, _ in files if k.endswith(".vhdr")}
order = ["baseline1"] + [f"{p}{i}" for i in range(1, 5) for p in ("induction", "experience")] + ["baseline2"]
missing = [t for t in order if t not in vhdrs]
segs, datas, seg_alpha = [], [], {}
for t in order:
    if t not in vhdrs: continue
    r = mne.io.read_raw_brainvision(vhdrs[t], preload=False)
    need = lib.CH + ["Fp1", "Fp2"]
    if not all(c in r.ch_names for c in need):
        print("MISSING CHANNELS", sub, t, [c for c in need if c not in r.ch_names]); continue
    r.pick(need).load_data().resample(200.0)
    d = r.get_data() * 1e6
    segs.append((t, d.shape[1] / 200.0)); datas.append(d)
    from scipy import signal as _sg
    ff, pp = _sg.welch(d[2:4], fs=200.0, nperseg=400)          # C3, C4 absolute alpha (alignment check)
    seg_alpha[t] = float(pp[:, (ff >= 8) & (ff < 13)].sum(-1).mean() * (ff[1] - ff[0]))
sf = 200.0
data_all = np.concatenate(datas, 1)
eeg = lib.car(data_all[:6]); fpocc = data_all[6:8].mean(0) - data_all[4:6].mean(0)
starts, seg, pos, tin, tses = [], [], [], [], []
t0 = 0.0
for (t, dur) in segs:
    p = 0 if t == "baseline1" else 5 if t == "baseline2" else int(t[-1])
    for s in np.arange(4.0, dur - 4.0 - lib.WIN + 1e-9, lib.WIN):   # skip 4 s at each junction (filter edges)
        starts.append(t0 + s); seg.append(t); pos.append(p); tin.append(s); tses.append(t0 + s)
    t0 += dur
starts = np.array(starts)
f = embed_util.features(eeg, sf, starts)
f["blinks"] = embed_util.blink_counts(fpocc, sf, starts)
# K10 variant: robust scaling per file instead of per subject-session (UBM only)
pf, o0 = [], 0.0
for (t, dur), d in zip(segs, datas):
    st = starts[(starts >= o0) & (starts < o0 + dur)] - o0
    raw1 = lib.make_raw(lib.car(d[:6]), sf); pf.append(lib.embed(lib.preprocess(raw1, st))); o0 += dur
f["emb_ubm_perfile"] = np.concatenate(pf)
lib.atomic_save(out, seg=np.array(seg), pos=np.array(pos, np.int8), t_in_seg=np.array(tin, np.float32),
                t_session=np.array(tses, np.float32), missing=np.array(missing),
                alpha_seg_names=np.array(list(seg_alpha)), alpha_seg_vals=np.array(list(seg_alpha.values())), **f)
print(sub, len(starts), "segments", len(segs), "missing", missing)
if "--keep-raw" not in sys.argv: shutil.rmtree(D, ignore_errors=True)
