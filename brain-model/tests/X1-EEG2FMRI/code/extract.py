"""X1 per-person feature extraction (resumable, checkpoint per person, raw files deleted after).
For each run: EEG -> 8-s windows every 4 s (window end grid g = 8,12,... s after the first fMRI
volume onset) -> HAND band powers, VIG, CARD, GRAD and frozen UBM / PERM embeddings
(token mean + 5 scalp-region means; plus a no-frontal/temporal UBM re-embedding for kill K3).
fMRI: fMRIPrep fsLR-91k dtseries -> Yeo-7 network means + thalamus + global signal; confounds kept.
Usage: python -I extract.py <rennes|pennstate> [size=small] [max_people]"""
import json, os, re, shutil, subprocess, sys, time
from pathlib import Path
import numpy as np, pandas as pd, nibabel as nib, mne, scipy.signal as ss

ROOT = Path(__file__).resolve().parents[1]
CACHE = Path("DATA_DIR/x1cache")
RAWB = {"raw": "https://s3.amazonaws.com/openneuro.org/", "der": "https://openneuro-derivatives.s3.amazonaws.com/"}
WIN, STEP, SF = 8.0, 4.0, 200.0
BANDS = [(1, 4), (4, 8), (8, 13), (13, 30), (30, 45)]
mne.set_log_level("ERROR")

def region_of(name):
    n = name.upper()
    if n.startswith(("FP", "AF")) or (n.startswith("F") and not n.startswith(("FC", "FT"))): return "frontal"
    if n.startswith(("FT", "T", "TP")): return "temporal"
    if n.startswith(("FC", "C")) and not n.startswith("CP"): return "central"
    if n.startswith(("CP", "P")) and not n.startswith("PO"): return "parietal"
    if n.startswith(("PO", "O", "I")): return "occipital"
    return "other"
REGIONS = ["frontal", "temporal", "central", "parietal", "occipital"]

def fetch(key, size, folder):
    src = RAWB["der"] + key if key.startswith("fmriprep/") else RAWB["raw"] + key
    folder.mkdir(parents=True, exist_ok=True)
    dest = folder / Path(key).name
    for attempt in range(4):
        if dest.exists() and (size == 0 or dest.stat().st_size == size): return dest
        subprocess.run(["curl", "-sSf", "-o", str(dest), src])
        time.sleep(2 ** attempt if not dest.exists() else 0)
    if dest.exists() and (size == 0 or dest.stat().st_size == size): return dest
    raise IOError(f"download failed: {key}")

# ------------------------------------------------------------------ encoders
_ENC = {}
def encoders(size):
    if not _ENC:
        import torch, universal_brain as ub
        torch.set_num_threads(4)
        _ENC["proc"] = ub.load_processor(size, device="eeg")
        _ENC["ubm"] = ub.load_encoder(size, device="eeg", progress=False).eval()
        perm = ub.load_encoder(size, device="eeg", progress=False).eval()
        g = torch.Generator().manual_seed(7)
        with torch.no_grad():
            for _, p in perm.named_parameters():
                flat = p.data.view(-1); flat.copy_(flat[torch.randperm(flat.numel(), generator=g)])
        _ENC["perm"] = perm
    return _ENC

def embed(raw, starts, size, names_keep=None):
    """raw: EEG-only mne Raw with montage; returns dict name->(n, 6*D) [all-token mean, 5 regions]."""
    import torch
    E = encoders(size)
    r = raw if names_keep is None else raw.copy().pick(names_keep)
    inp = E["proc"](r, starts=list(starts), duration=WIN)
    x, pos = inp["x"], inp["channel_positions"]
    ch = r.ch_names
    assert x.shape[1] == len(ch), (x.shape, len(ch))
    reg = np.array([region_of(c) for c in ch])
    out = {}
    models = ["ubm", "perm"] if names_keep is None else ["ubm"]
    for m in models:
        feats = []
        with torch.no_grad():
            for b in range(0, len(x), 32):
                tok = E[m](x=x[b:b + 32], channel_positions=pos[b:b + 32])  # (b, ch*T, D) space-major
                tok = tok.unflatten(1, (len(ch), -1)).mean(2)                 # (b, ch, D)
                parts = [tok.mean(1)] + [tok[:, torch.from_numpy(reg == R)].mean(1) if (reg == R).any()
                                         else torch.zeros_like(tok[:, 0]) for R in REGIONS]
                feats.append(torch.cat(parts, 1).numpy())
        out[m] = np.concatenate(feats).astype(np.float16)
    return out

# ------------------------------------------------------------------ hand features
def hand_features(data, starts, ch_names, slice_hz):
    """data: (ch, n) µV at 200 Hz, CAR applied. Returns HAND (n_win, 2*5*ch), VIG (n_win,), GRAD (n_win,)."""
    n = int(WIN * SF)
    segs = np.stack([data[:, int(s * SF):int(s * SF) + n] for s in starts])  # win, ch, n
    f, P = ss.welch(segs, SF, nperseg=400, noverlap=200, axis=-1)          # win, ch, freq
    bp = np.stack([P[..., (f >= a) & (f < b)].mean(-1) for a, b in BANDS], -1)  # win, ch, 5
    tot = P[..., (f >= 1) & (f < 45)].mean(-1, keepdims=True)
    hand = np.concatenate([np.log(bp + 1e-12), np.log(bp / (tot + 1e-12) + 1e-12)], -1).reshape(len(starts), -1)
    up = np.array([n_.upper() for n_ in ch_names])
    post = np.isin(up, ["O1", "O2", "OZ", "PZ", "P3", "P4", "POZ", "PO3", "PO4", "P7", "P8"])
    fc = np.isin(up, ["FZ", "CZ", "F3", "F4", "FC1", "FC2", "C3", "C4", "FCZ"])
    vig = np.log(bp[:, post, 2].mean(1)) - np.log(bp[:, fc, 1].mean(1))
    if slice_hz:
        harm = [k * slice_hz for k in range(1, 10) if k * slice_hz < 48]
        m = np.zeros_like(f, bool)
        for h in harm: m |= np.abs(f - h) <= 0.5
        grad = np.log(P[..., m].mean((-1, -2)) + 1e-12) if m.any() else np.zeros(len(starts))
    else:
        grad = np.zeros(len(starts))
    return hand.astype(np.float32), vig.astype(np.float32), grad.astype(np.float32)

def card_features(rpk, starts):
    """rpk: R-peak times (s, EEG time). HR and RR std per window."""
    hr, sd = [], []
    for s in starts:
        p = rpk[(rpk >= s) & (rpk < s + WIN)]
        rr = np.diff(p)
        rr = rr[(rr > 0.33) & (rr < 2.0)]
        hr.append(60 / rr.mean() if len(rr) else np.nan); sd.append(rr.std() if len(rr) > 1 else np.nan)
    a = np.array([hr, sd], np.float32).T
    for j in range(2):  # fill gaps by interpolation
        bad = ~np.isfinite(a[:, j])
        if bad.all(): a[:, j] = 0
        elif bad.any(): a[bad, j] = np.interp(np.flatnonzero(bad), np.flatnonzero(~bad), a[~bad, j])
    return a

# ------------------------------------------------------------------ fMRI targets
_ATL = {}
def atlas():
    if not _ATL:
        import hcp_utils as hcp
        y = hcp.yeo7.map_all
        nets = {"visual": 1, "somatomotor": 2, "dorsal_attention": 3, "salience_ventral_attention": 4,
                "limbic": 5, "frontoparietal": 6, "default": 7}
        M = {k: (y == v) for k, v in nets.items()}
        th = np.zeros(91282, bool)
        for key in ("thalamus_left", "thalamus_right"):
            th[hcp.struct[key]] = True
        M["thalamus"] = th
        _ATL.update(M)
    return _ATL

def targets(dts):
    im = nib.load(dts)
    X = np.asarray(im.dataobj, dtype=np.float32)   # T, 91282
    tr = float(im.header.get_axis(0).step)
    A = atlas()
    T = {k: X[:, m].mean(1) for k, m in A.items()}
    T["global_signal"] = X.mean(1)
    return pd.DataFrame(T), tr, X.shape[0]

# ------------------------------------------------------------------ EEG loading per dataset
def rennes_eeg(local, n_bold, tr):
    raw = mne.io.read_raw_brainvision(local["vhdr"], preload=True)
    ev, ids = mne.events_from_annotations(raw)
    def times(tag):
        codes = [v for k, v in ids.items() if k.endswith(tag)]
        return np.sort(ev[np.isin(ev[:, 2], codes), 0] / raw.info["sfreq"]) if codes else np.array([])
    r128 = times("R128"); rp = times("/R") if any(k.endswith("/R") for k in ids) else np.array([])
    s2 = times("S  2"); s99 = times("S 99")
    # Pre-registered alignment rule (from marker metadata only):
    # A) as many R128 markers as BOLD volumes -> marker k is volume k.
    # B) standard protocol run (first S 2 at 20 s, first R128 within one TR of the S 99 segment start):
    #    README says the scan starts 2 s before the protocol, so volume of marker = round((t + 2) / TR).
    # C) otherwise the run is excluded.
    if len(r128) == n_bold:
        j_of, rule = np.arange(n_bold), "A"
    elif len(s2) and abs(s2[0] - 20.0) < 0.5 and len(r128) and 0 < r128[0] <= tr + 0.1:
        j_of, rule = np.rint((r128 + 2.0) / tr).astype(int), "B"
        if j_of.max() > n_bold - 1 or len(np.unique(j_of)) != len(j_of):
            raise ValueError(f"rule B maps beyond BOLD ({j_of.max()} >= {n_bold})")
    else:
        raise ValueError(f"alignment rule C: excluded (R128 {len(r128)}, BOLD {n_bold}, first S2 {s2[:1]})")
    resid = r128 - j_of * tr
    offset = float(np.median(resid))
    ecg = [c for c in raw.ch_names if c.upper() == "ECG"]
    raw.set_channel_types({c: "ecg" for c in ecg})
    eeg = raw.copy().pick("eeg")
    return eeg, rp, dict(vol0_eeg_time=offset, r128=len(r128), r128_resid_sd=float(resid.std()), align_rule=rule,
                         task_on=(s2 - offset).tolist(), rest_on=(s99 - offset).tolist(), j_first=int(j_of.min()))

def pennstate_eeg(local, n_bold, tr):
    sys.path.insert(0, str(Path(__file__).parent))
    from clean_eeg import clean_run
    r, rp, n_vol, onsets = clean_run(str(local["vhdr"]), tr=tr)
    if n_vol != n_bold:
        raise ValueError(f"R128 {n_vol} != BOLD {n_bold}")
    eeg = r.copy().pick(["eeg"])
    return eeg, rp, dict(vol0_eeg_time=0.0, r128=n_vol, bcg=r.info["description"])

# ------------------------------------------------------------------ person
def person(dset, pid, runs, size):
    out = CACHE / "feat" / dset / f"{pid.replace(':', '_')}.npz"
    if out.exists(): return "cached"
    folder = CACHE / "raw" / dset / pid.replace(":", "_")
    store, meta = {}, []
    for rn, files in sorted(runs.items()):
        try:
            local = {k: fetch(key, sz, folder) for k, (key, sz) in files.items()}
            if dset == "rennes":  # BrainVision derivative headers point at original names; fix in a copy
                for ext in ("vhdr", "vmrk"):
                    t = Path(local[ext]).read_text(encoding="utf-8", errors="replace")
                    t = re.sub(r"DataFile=.*", f"DataFile={Path(local['dat']).name}", t)
                    t = re.sub(r"MarkerFile=.*", f"MarkerFile={Path(local['vmrk']).name}", t)
                    Path(local[ext]).write_text(t, encoding="utf-8")
            bj = json.load(open(local["bold_json"]))
            n_slices = len(bj.get("SliceTiming", [])) or None
            T, tr, n_bold = targets(local["dts"])
            conf = pd.read_csv(local["conf"], sep="\t")
            assert len(conf) == n_bold
            loader = rennes_eeg if dset == "rennes" else pennstate_eeg
            eeg, rpk, info = loader(local, n_bold, tr)
            eeg.set_montage("standard_1005", on_missing="ignore")
            have_pos = [c for c, chd in zip(eeg.ch_names, eeg.info["chs"]) if np.isfinite(chd["loc"][:3]).all() and np.abs(chd["loc"][:3]).sum() > 0]
            eeg.pick(have_pos)
            dur = eeg.n_times / SF
            v0 = info["vol0_eeg_time"]   # EEG time of BOLD volume 0 onset
            # window end grid relative to volume-0 onset; must lie inside EEG
            g_rel = np.arange(WIN, n_bold * tr + 1e-6, STEP)
            starts = g_rel - WIN + v0
            ok = (starts >= 0) & (starts + WIN <= dur)
            g_rel, starts = g_rel[ok], starts[ok]
            data = eeg.get_data() * 1e6
            car = data - data.mean(0, keepdims=True)
            sl = (n_slices / tr) if n_slices else None
            hand, vig, grad = hand_features(car, starts, eeg.ch_names, sl)
            card = card_features(rpk - v0 if len(rpk) else np.array([]), g_rel - WIN)
            emb = embed(eeg, starts, size)
            keep = [c for c in eeg.ch_names if region_of(c) not in ("frontal", "temporal")]
            emb_nft = embed(eeg, starts, size, names_keep=keep)
            reg = np.array([region_of(c) for c in eeg.ch_names])
            hand_cols_ch = np.repeat(np.arange(len(eeg.ch_names)), 10)
            nft_mask = ~np.isin(reg[hand_cols_ch], ["frontal", "temporal"])
            key = rn
            store[f"{key}|g"] = g_rel.astype(np.float32)
            store[f"{key}|hand"] = hand; store[f"{key}|hand_nft_mask"] = nft_mask
            store[f"{key}|vig"] = vig; store[f"{key}|grad"] = grad; store[f"{key}|card"] = card
            store[f"{key}|ubm"] = emb["ubm"]; store[f"{key}|perm"] = emb["perm"]; store[f"{key}|ubm_nft"] = emb_nft["ubm"]
            store[f"{key}|targets"] = T.to_numpy(np.float32)
            cc = [c for c in conf.columns if re.match(r"(trans|rot)_[xyz]", c) or c.startswith(("cosine", "non_steady_state"))
                  or c in ("framewise_displacement", "csf", "white_matter") or re.match(r"a_comp_cor_0[0-4]$", c)]
            store[f"{key}|conf"] = conf[cc].fillna(0).to_numpy(np.float32)
            meta.append(dict(run=rn, tr=tr, n_bold=n_bold, n_win=len(g_rel), n_ch=len(eeg.ch_names), dur_eeg=dur,
                             n_slices=n_slices, target_cols=list(T.columns), conf_cols=cc, n_rpeaks=len(rpk),
                             ch_names=eeg.ch_names, nft_ch=keep, fd_mean=float(conf["framewise_displacement"].fillna(0).mean()), **info))
        except Exception as e:
            meta.append(dict(run=rn, error=f"{type(e).__name__}: {e}"))
        finally:
            for f in folder.glob("*"): f.unlink()
    out.parent.mkdir(parents=True, exist_ok=True)
    np.savez(out, meta=json.dumps(meta), **store)
    shutil.rmtree(folder, ignore_errors=True)
    return f"{sum('error' not in m for m in meta)}/{len(meta)} runs ok; errors: {[m['error'] for m in meta if 'error' in m]}"

def main(dset, size="small", nmax=10**6):
    inv = json.load(open(ROOT / "results" / "inventory.json"))[dset]
    log = ROOT / "results" / f"extract_log_{dset}.tsv"
    for i, pid in enumerate(sorted(inv)):
        if i >= nmax: break
        t0 = time.time()
        msg = person(dset, pid, inv[pid], size)
        with open(log, "a") as fh: fh.write(f"{pid}\t{msg}\t{time.time() - t0:.0f}s\n")
        print(dset, pid, msg, f"{time.time() - t0:.0f}s", flush=True)

if __name__ == "__main__":
    main(sys.argv[1], *(sys.argv[2:3] or ["small"]), *([int(sys.argv[3])] if len(sys.argv) > 3 else []))
