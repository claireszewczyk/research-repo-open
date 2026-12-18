"""Build preprocessed 8-s windows for human (train), mouse (test), rat (second species) and phantom (no brain).
Outputs npz files in $WORK. Follows docs/04_preregistration.md exactly; deviations are logged by the caller."""
import glob, json, os, subprocess, sys
from collections import Counter
import numpy as np, pandas as pd
from scipy import signal
from r2lib import DATA, WORK, preprocess_1ch

RNG = np.random.default_rng(0)
LOG = {}


def cap(idx_by_class, n):
    out = []
    for c, idx in idx_by_class.items():
        idx = np.asarray(idx)
        if len(idx) > n: idx = RNG.choice(idx, n, replace=False)
        out += [(int(i), c) for i in sorted(idx)]
    return out


def read_fdt(setpath, ch=0):
    from pymatreader import read_mat
    E = read_mat(setpath)
    n, T, sr = int(E["nbchan"]), int(E["pnts"]), float(E["srate"])
    d = np.fromfile(os.path.join(os.path.dirname(setpath), E["data"]), dtype=np.float32).reshape(T, n).T
    labels = [c["labels"] for c in E["chanlocs"]] if isinstance(E["chanlocs"], list) else list(E["chanlocs"]["labels"])
    return d, sr, labels, E


def to128(sig, sr):
    from fractions import Fraction
    f = Fraction(128, int(round(sr))).limit_denominator(1000)
    return signal.resample_poly(sig.astype(np.float64), f.numerator, f.denominator)


# ---------------- human ----------------
def build_human():
    out = f"{WORK}/human.npz"
    if os.path.exists(out): return
    MAP = {1: 0, 4: 1, 5: 1, 2: 2}  # W=0, NREM=1, REM=2
    X, P, Y, G = [], [], [], []
    for sp in sorted(glob.glob(f"{DATA}/ds006695/sub-*/eeg/*_eeg.set")):
        sub = sp.split("/")[-3]
        d, sr, labs, E = read_fdt(sp)
        sig = to128(d[labs.index("FP1-AFz")], sr)
        hyp = np.asarray(E["VisualHypnogram"]).ravel().astype(int)
        cand = {c: [] for c in (0, 1, 2)}
        for i, h in enumerate(hyp):
            if h in MAP:
                for off in (0, 8, 16):
                    st = 30 * i + off
                    if (st + 8) * 128 <= len(sig): cand[MAP[h]].append(st)
        sel = cap(cand, 300)
        x, p = preprocess_1ch(sig, 128, [s for s, _ in sel])
        X.append(x); P.append(p); Y += [c for _, c in sel]; G += [sub] * len(sel)
        print("human", sub, Counter(c for _, c in sel), flush=True)
    np.savez(out, x=np.concatenate(X), pos=np.concatenate(P), y=np.array(Y), g=np.array(G))


# ---------------- mouse ----------------
def decode_mouse_key():
    """Label-only rule from the pre-registration."""
    cnt, prev = Counter(), Counter()
    for ev in sorted(glob.glob(f"{DATA}/ds006366/sub-*/eeg/*_events.tsv")):
        s = pd.read_csv(ev, sep="\t")["stage"].astype(int).values
        cnt.update(s.tolist())
        entries = np.where((s[1:] != s[:-1]))[0] + 1
        for j in entries: prev[(int(s[j - 1]), int(s[j]))] += 1
    top3 = [c for c, _ in cnt.most_common(3)]
    rem = min(top3, key=lambda c: cnt[c])
    others = [c for c in top3 if c != rem]
    into_rem = {o: prev[(o, rem)] for o in others}
    nrem = max(others, key=lambda o: into_rem[o]); wake = [o for o in others if o != nrem][0]
    tot = sum(cnt[c] for c in top3)
    frac_rem = cnt[rem] / tot
    frac_prec = into_rem[nrem] / max(1, sum(prev[(a, rem)] for a in cnt if a != rem))
    key = dict(W=wake, NREM=nrem, REM=rem, counts={str(k): v for k, v in cnt.items()}, rem_fraction=frac_rem,
               nrem_precedes_rem_fraction=frac_prec, passes=bool(frac_rem < 0.20 and frac_prec >= 0.80))
    LOG["mouse_key"] = key
    print("mouse key", key, flush=True)
    return key


def build_mouse(shard=0, nshard=1, emg_only=False):
    """Per-mouse parts (sharded across processes; each mouse's sampling RNG is seeded by its number).
    emg_only (round 3): same windows (same seed, same first draw), EMG channel through the UBM processor."""
    import mne
    os.makedirs(f"{WORK}/mouse_parts", exist_ok=True); os.makedirs(f"{WORK}/mouse_emg_parts", exist_ok=True)
    kp = f"{WORK}/mouse_key.json"
    key = json.load(open(kp)) if os.path.exists(kp) else decode_mouse_key()
    json.dump(key, open(kp, "w"), indent=1)
    if not key["passes"]:
        print("STOP: mouse label key failed the pre-registered checks"); sys.exit(2)
    code2c = {key["W"]: 0, key["NREM"]: 1, key["REM"]: 2}
    labs = pd.read_csv(f"{DATA}/ds006366/participants.tsv", sep="\t").set_index("participant_id")["lab"].to_dict()
    WARP = {0.5: 1, 2: 4, 3: 6}  # k -> real epochs covered (4-s epochs)
    subs = sorted({p.split("/")[-3] for p in glob.glob(f"{DATA}/ds006366/sub-*/eeg/*_eeg.edf")})
    for sub in subs[shard::nshard]:
        part = f"{WORK}/mouse_{'emg_' if emg_only else ''}parts/{sub}.npz"
        if os.path.exists(part): continue
        rng = np.random.default_rng(int(sub[-3:]))
        store = {k: dict(x=[], pos=[], y=[], g=[]) for k in ["main"] + [f"warp{k}" for k in WARP]}
        emg_all, lab_all = [], []
        runs = sorted(glob.glob(f"{DATA}/ds006366/{sub}/eeg/*_eeg.edf"))
        cand = {c: [] for c in (0, 1, 2)}; wc = {k: {c: [] for c in (0, 1, 2)} for k in WARP}
        sigs = []
        for ri, edf in enumerate(runs):
            raw = mne.io.read_raw_edf(edf, preload=True)
            assert abs(raw.info["sfreq"] - 128) < 1e-6
            eeg = raw.get_data(picks=["EEG1"])[0]; emg = raw.get_data(picks=["EMG"])[0]
            st = pd.read_csv(edf.replace("_eeg.edf", "_events.tsv"), sep="\t")["stage"].astype(int).values
            lab = np.array([code2c.get(s, -1) for s in st])
            n = min(len(lab), len(eeg) // 512)
            sigs.append((eeg, emg))
            for k in range(1, n // 2 - 1):
                a, b = 2 * k, 2 * k + 1
                if lab[a] >= 0 and lab[a] == lab[b] == lab[a - 1] == lab[b + 1]:
                    cand[lab[a]].append((ri, 4.0 * a))
            for kk, ne in WARP.items():
                for j in range(1, n - ne - 1):
                    seg = lab[j - 1:j + ne + 1]
                    if seg[0] >= 0 and (seg == seg[0]).all():
                        wc[kk][seg[0]].append((ri, 4.0 * j))
        def pick(cd, m):
            out = []
            for c, L in cd.items():
                ii = rng.choice(len(L), min(m, len(L)), replace=False) if L else []
                out += [(L[i], c) for i in sorted(ii)]
            return out
        sel = pick(cand, 200)
        if emg_only:
            X, P, Y = [], [], []
            for ri, (eeg, emg) in enumerate(sigs):
                ss = [(t, c) for (r, t), c in sel if r == ri]
                if ss:
                    x, p = preprocess_1ch(emg, 128, [t for t, _ in ss]); X.append(x); P.append(p); Y += [c for _, c in ss]
            np.savez(part + ".tmp.npz", x=np.concatenate(X), pos=np.concatenate(P), y=np.array(Y), g=np.array([sub] * len(Y)))
            os.replace(part + ".tmp.npz", part); print("mouse-emg", sub, flush=True); continue
        wsel = {kk: pick(wc[kk], 100) for kk in WARP}
        for ri, (eeg, emg) in enumerate(sigs):
            ss = [(t, c) for (r, t), c in sel if r == ri]
            if ss:
                x, p = preprocess_1ch(eeg, 128, [t for t, _ in ss])
                D = store["main"]; D["x"].append(x); D["pos"].append(p); D["y"] += [c for _, c in ss]; D["g"] += [sub] * len(ss)
                emg_all += [float(np.sqrt(np.mean(emg[int(t * 128):int((t + 8) * 128)] ** 2))) for t, _ in ss]
                lab_all += [labs[sub]] * len(ss)
            for kk in WARP:
                ws = [(t, c) for (r, t), c in wsel[kk] if r == ri]
                if ws:
                    x, p = preprocess_1ch(eeg, 128 * kk, [t / kk for t, _ in ws])
                    D = store[f"warp{kk}"]; D["x"].append(x); D["pos"].append(p); D["y"] += [c for _, c in ws]; D["g"] += [sub] * len(ws)
        print("mouse", sub, labs[sub], Counter(c for _, c in sel), flush=True)
        arrs = {}
        for k, D in store.items():
            arrs.update({f"{k}__x": np.concatenate(D["x"]), f"{k}__pos": np.concatenate(D["pos"]), f"{k}__y": np.array(D["y"]), f"{k}__g": np.array(D["g"])})
        np.savez(part + ".tmp.npz", main__emg=np.array(emg_all), main__lab=np.array(lab_all), **arrs); os.replace(part + ".tmp.npz", part)
    return key


def merge_mouse():
    parts = sorted(p for p in glob.glob(f"{WORK}/mouse_parts/sub-*.npz") if ".tmp" not in p)
    assert len(parts) == 92, len(parts)
    Z = [np.load(p) for p in parts]
    for k in ["main", "warp0.5", "warp2", "warp3"]:
        cols = ["x", "pos", "y", "g"] + (["emg", "lab"] if k == "main" else [])
        out = f"{WORK}/mouse.npz" if k == "main" else f"{WORK}/mouse_{k}.npz"
        np.savez(out, **{c: np.concatenate([z[f"{k}__{c}"] for z in Z]) for c in cols})
    print("merged", len(parts))


# ---------------- rat ----------------
def build_rat():
    """Per-rat parts (resumable); downloads are size-checked against S3 and retried."""
    import urllib.request
    out = f"{WORK}/rat.npz"
    if os.path.exists(out): return
    B = "https://s3.amazonaws.com/openneuro.org"
    os.makedirs(f"{WORK}/rat_parts", exist_ok=True)
    info = json.load(open(f"{WORK}/rat_info.json")) if os.path.exists(f"{WORK}/rat_info.json") else {}
    for i in range(1, 13):
        sub = f"sub-{i:02d}"; part = f"{WORK}/rat_parts/{sub}.npz"
        if os.path.exists(part) or sub in info and info[sub].get("done"): continue
        vh = sorted(glob.glob(f"{DATA}/ds006269/{sub}/ses-01/eeg/*_eeg.vhdr"))
        rel = os.path.relpath(vh[0], DATA).replace(".vhdr", ".eeg")
        size = int(urllib.request.urlopen(urllib.request.Request(f"{B}/{rel}", method="HEAD"), timeout=60).headers["Content-Length"])
        tmp = f"{WORK}/rat_tmp.eeg"
        for attempt in range(4):
            subprocess.run(["curl", "-s", "--retry", "4", "-C", "-", "-o", tmp, f"{B}/{rel}"])
            if os.path.exists(tmp) and os.path.getsize(tmp) == size: break
        assert os.path.getsize(tmp) == size, (sub, os.path.getsize(tmp), size)
        d = np.memmap(tmp, dtype=np.float32, mode="r").reshape(-1, 33)
        eeg = np.asarray(d[:, 0], np.float64); acc = np.asarray(d[:, 32], np.float64)
        del d; os.remove(tmp)
        a = signal.sosfiltfilt(signal.butter(2, 0.5, "highpass", fs=1000, output="sos"), acc)
        ns = len(a) // 1000
        sd = a[:ns * 1000].reshape(ns, 1000).std(1)
        structured = float((np.abs(acc[:ns * 1000:1000] - np.median(acc)) > 1e-9).mean())
        still = sd < np.percentile(sd, 20)
        bouts, s0 = [], None
        for t, v in enumerate(np.append(still, False)):
            if v and s0 is None: s0 = t
            if not v and s0 is not None: bouts.append((s0, t)); s0 = None
        cand = {1: [], 0: []}
        for b0, b1 in bouts:
            L = b1 - b0
            if L >= 60: cand[1] += list(range(b0 + 20, b1 - 8 + 1, 8))
            elif 10 <= L <= 30: cand[0] += list(range(b0, b1 - 8 + 1, 8))
        rng = np.random.default_rng(i)
        sel = []
        for c, L in cand.items():
            L = np.asarray(L)
            if len(L) > 300: L = rng.choice(L, 300, replace=False)
            sel += [(int(t), c) for t in sorted(L)]
        info[sub] = dict(seconds=int(ns), accel_nonconstant_fraction=structured, n_sleep_likely=len(cand[1]),
                         n_quiet_wake_likely=len(cand[0]), n_bouts=len(bouts), done=True)
        print("rat", sub, info[sub], flush=True)
        if sel and structured >= 0.01:
            x, p = preprocess_1ch(to128(eeg, 1000), 128, [s for s, _ in sel])
            np.savez(part + ".tmp.npz", x=x, pos=p, y=np.array([c for _, c in sel]), g=np.array([sub] * len(sel))); os.replace(part + ".tmp.npz", part)
        json.dump(info, open(f"{WORK}/rat_info.json", "w"), indent=1)
    parts = [np.load(p) for p in sorted(glob.glob(f"{WORK}/rat_parts/sub-??.npz"))]
    np.savez(out, **{c: np.concatenate([z[c] for z in parts]) for c in ["x", "pos", "y", "g"]})


# ---------------- phantom ----------------
def build_phantom():
    out = f"{WORK}/phantom.npz"
    if os.path.exists(out): return
    X, P, G = [], [], []
    for sp in sorted(glob.glob(f"{DATA}/ds004784/sub-001/eeg/*_eeg.set")):
        cond = sp.split("task-")[1].split("_")[0]
        d, sr, labs, _ = read_fdt(sp)
        ci = labs.index("Fp1") if "Fp1" in labs else 0
        sig = to128(d[ci], sr)
        starts = np.arange(0, len(sig) / 128 - 8, 8.0)
        if len(starts) > 300: starts = np.sort(RNG.choice(starts, 300, replace=False))
        x, p = preprocess_1ch(sig, 128, starts)
        X.append(x); P.append(p); G += [cond] * len(x)
        print("phantom", cond, labs[ci], len(x), flush=True)
    np.savez(out, x=np.concatenate(X), pos=np.concatenate(P), g=np.array(G))


if __name__ == "__main__":
    which = sys.argv[1:] or ["human", "mouse", "phantom", "rat"]
    for w in which:
        if w.startswith("mouseemg:"):
            i, n = map(int, w.split(":")[1].split("/")); build_mouse(i, n, emg_only=True)
        elif w == "mouseemgmerge":
            Z = [np.load(p) for p in sorted(glob.glob(f"{WORK}/mouse_emg_parts/sub-???.npz"))]
            np.savez(f"{WORK}/mouse_emg.npz", **{c: np.concatenate([z[c] for z in Z]) for c in ["x", "pos", "y", "g"]}); print("emg merged", len(Z))
        elif w.startswith("mouse:"):
            i, n = map(int, w.split(":")[1].split("/")); build_mouse(i, n)
        elif w == "mousemerge": merge_mouse()
        else: globals()[f"build_{w}"]()
    if LOG: json.dump(LOG, open(f"{WORK}/build_log.json", "w"), indent=1)
