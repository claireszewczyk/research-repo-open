"""F2: per-subject feature extraction from native fMRIPrep CIFTI-91k (resumable, one process per subject).

For one subject: download each run's dtseries + confounds (+ events, + fsaverage5 GIFTIs for the
resampled-input secondary), clean as UBM's extractor does (detrend + z per grayordinate per run),
cut jittered T1 windows (and D4 within-run T2 block windows), compute HAND / PTS / nuisance features
and frozen UBM + PERM (small) embeddings, write one .npz atomically and delete the raw files.

Usage: python -I pipeline.py <ds> <sub> [--mode main|base]
  main: UBM-small + PERM (+ resampled-input UBM/HAND/PTS for ds000009)
  base: UBM-base embeddings of the same T1 windows only
Adapted from P-B fMRI side code/pipeline.py (static assets, PERM, embed readouts, to_1hz, clean).
"""
import hashlib, json, os, shutil, subprocess, sys, time
from pathlib import Path
import numpy as np, pandas as pd, nibabel as nib, scipy.signal
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[1]
RAW, FEAT = ROOT / "cache" / "raw", ROOT / "cache" / "feat"
HUB = Path.home() / ".cache/torch/hub"
WIN, OFFSET, NWIN, FIRST = 20, 5, 8, 10
WIN2 = 14  # T2 block windows
RESAMPLED = {"ds000009"}
T2_TASK = {"ds001242": ("task-ppalocalizer", ("object", "place", "scrambled_object"))}


# ---------------------------------------------------------------- static assets (from P-B)
def static():
    out = ROOT / "cache" / "static.npz"
    if out.exists():
        return dict(np.load(out))
    import nilearn.datasets, nilearn.surface
    from sklearn.cluster import KMeans
    tpl = nib.load(HUB / "hcp" / "91282_Greyordinates.dscalar.nii")
    bm = tpl.header.get_axis(1)
    fs5 = nilearn.datasets.fetch_surf_fsaverage("fsaverage5")
    idx, wts, cort_xyz = [], [], []
    for hemi, h in (("left", "L"), ("right", "R")):
        name = f"CIFTI_STRUCTURE_CORTEX_{hemi.upper()}"
        verts = [m for n, s, m in bm.iter_structures() if n == name][0].vertex
        src = nilearn.surface.load_surf_mesh(fs5[f"sphere_{hemi}"]).coordinates
        src = src / np.linalg.norm(src, axis=1, keepdims=True)
        dst = nib.load(ROOT / "assets" / f"tpl-fsLR_hemi-{h}_space-fsaverage_den-32k_sphere.surf.gii").darrays[0].data
        dst = dst / np.linalg.norm(dst, axis=1, keepdims=True)
        d, i = cKDTree(src).query(dst[verts], k=3)
        w = 1.0 / np.maximum(d, 1e-6); w /= w.sum(1, keepdims=True)
        idx.append(i + (0 if h == "L" else src.shape[0])); wts.append(w)
        mid = nib.load(HUB / "templateflow/tpl-fsLR" / f"tpl-fsLR_den-32k_hemi-{h}_midthickness.surf.gii").darrays[0].data
        cort_xyz.append(mid[verts])
    sub_ijk = np.concatenate([m.voxel for n, s, m in bm.iter_structures() if "CORTEX" not in n])
    sub_mm = nib.affines.apply_affine(bm.affine, sub_ijk)
    xyz = np.concatenate(cort_xyz + [sub_mm])
    labels = np.load(HUB / "hcp_utils" / "mmp_1.0.npz")["map_all"]  # 1..379 over 91282
    cent = np.stack([xyz[labels == p].mean(0) for p in range(1, 380)])
    region = KMeans(20, random_state=0, n_init=10).fit_predict(cent)  # data-free, label-free
    st = dict(fs_idx=np.concatenate(idx), fs_w=np.concatenate(wts), labels=labels, region_of_parcel=region,
              bm_names=np.array([n for n, s, m in bm.iter_structures()]),
              bm_counts=np.array([len(m) for n, s, m in bm.iter_structures()]))
    tmp = out.with_suffix(".tmp.npz"); np.savez(tmp, **st); os.replace(tmp, out)
    return st


# ---------------------------------------------------------------- encoders (from P-B)
_ENC = {}
def encoders(mode):
    if not _ENC:
        import torch, universal_brain as ub
        torch.set_num_threads(4)
        if mode == "base":
            _ENC["base"] = ub.load_encoder("base", device="fmri", progress=False).eval()
            return _ENC
        _ENC["ubm"] = ub.load_encoder("small", device="fmri", progress=False).eval()
        perm = ub.load_encoder("small", device="fmri", progress=False).eval()
        g = torch.Generator().manual_seed(7)
        with torch.no_grad():
            for _, p in perm.named_parameters():
                flat = p.data.view(-1)
                flat.copy_(flat[torch.randperm(flat.numel(), generator=g)])
        _ENC["perm"] = perm
    return _ENC


def embed(x, names, mode):
    """x: (n, 91282, L) float32 -> pooled (n, D) and time (n, L/2*D) readouts per encoder."""
    import torch
    out = {}
    for name in names:
        enc = encoders(mode)[name]
        pooled, timer = [], []
        with torch.no_grad():
            for b in range(0, len(x), 4):
                tok = enc(torch.from_numpy(np.ascontiguousarray(x[b:b + 4])))  # (b, 407*T, D) space-major
                tok = tok.unflatten(1, (407, -1))
                valid = (tok.abs().sum(-1) > 0).float().unsqueeze(-1)
                pooled.append(((tok * valid).sum((1, 2)) / valid.sum((1, 2)).clamp(min=1)).numpy())
                timer.append(((tok * valid).sum(1) / valid.sum(1).clamp(min=1)).flatten(1).numpy())
        out[f"{name}_pooled"] = np.concatenate(pooled).astype(np.float32)
        out[f"{name}_time"] = np.concatenate(timer).astype(np.float16)
    return out


# ---------------------------------------------------------------- data
def fetch(url, size, folder):
    folder.mkdir(parents=True, exist_ok=True)
    dest = folder / url.rsplit("/", 1)[1]
    if not (dest.exists() and dest.stat().st_size == size):
        for attempt in range(5):
            r = subprocess.run(["curl", "-sSf", "-o", str(dest), url])
            if r.returncode == 0 and dest.stat().st_size == size:
                break
            time.sleep(2 ** attempt)
        else:
            raise IOError(f"download failed or size mismatch: {url}")
    return dest


def clean(x):
    x = scipy.signal.detrend(x, axis=1, type="linear")
    sd = x.std(1, keepdims=True)
    return np.where(sd > 0, (x - x.mean(1, keepdims=True)) / np.where(sd > 0, sd, 1), 0).astype(np.float32)


def load_cifti(path, st):
    img = nib.load(path)
    bm = img.header.get_axis(1)
    names = np.array([n for n, s, m in bm.iter_structures()])
    counts = np.array([len(m) for n, s, m in bm.iter_structures()])
    if not (np.array_equal(names, st["bm_names"]) and np.array_equal(counts, st["bm_counts"])):
        raise ValueError("CIFTI brain models differ from the 91k template order")
    tr = float(img.header.get_axis(0).step)
    x = np.asarray(img.get_fdata(dtype=np.float32)).T  # (91282, T)
    return x, tr


def resampled_cortex(fL, fR, st):
    L = np.stack([d.data for d in nib.load(fL).darrays], 1)
    R = np.stack([d.data for d in nib.load(fR).darrays], 1)
    surf = np.concatenate([L, R]).astype(np.float32)
    return np.einsum("vk,vkt->vt", st["fs_w"], surf[st["fs_idx"]])  # (59412, T)


def interp_matrix(T, tr):
    """Linear interpolation weights from samples at k*tr to 1 Hz grid (UBM's np.interp)."""
    t_old = np.arange(T) * tr
    t_new = np.arange(0, t_old[-1] + 1e-6, 1.0)
    W = np.zeros((len(t_new), T), np.float32)
    for i, t in enumerate(t_new):
        j = min(int(np.floor(t / tr)), T - 1)
        if j == T - 1:
            W[i, j] = 1
        else:
            f = (t - t_old[j]) / tr
            W[i, j], W[i, j + 1] = 1 - f, f
    return W


def window_plan(ds, sub, ent, dur, n):
    """Jittered, non-overlapping 20-s window starts in [FIRST, dur-25]; label-free rule."""
    seed = int(hashlib.sha256(f"{ds}|{sub}|{ent}".encode()).hexdigest()[:8], 16)
    rng = np.random.default_rng(seed)
    lo, hi = FIRST, dur - OFFSET - WIN - 1  # dur = length of the 1 Hz grid; -1 s margin for rounding
    L = hi - lo
    if L < 0:
        return []
    w = L / n if n > 0 else 0
    if n > 0 and w >= WIN:
        return [float(lo + i * w + rng.uniform(0, w - WIN)) for i in range(n)]
    m = int(np.floor(L / WIN)) + 1
    return [float(s) for s in np.linspace(lo, hi, m)][:n]


def subject(ds, sub, entry, st, mode="main"):
    out = (FEAT if mode == "main" else ROOT / "cache" / "feat_base") / ds / f"{sub}.npz"
    if out.exists():
        return "cached"
    folder = RAW / ds / sub
    labels = st["labels"]
    P = np.zeros((379, labels.size), np.float32); P[labels - 1, np.arange(labels.size)] = 1; P /= P.sum(1, keepdims=True)
    reg = st["region_of_parcel"][labels - 1]
    Rm = np.zeros((20, labels.size), np.float32); Rm[reg, np.arange(labels.size)] = 1; Rm /= Rm.sum(1, keepdims=True)
    # windows per run: 8 per class, round-robin over that class's runs
    by_class = {}
    for ent, e in entry.items():
        by_class.setdefault(e["class"], []).append(ent)
    nper = {}
    for cls, ents in by_class.items():
        for i in range(NWIN):
            nper[ents[i % len(ents)]] = nper.get(ents[i % len(ents)], 0) + 1
    do_rs = mode == "main" and ds in RESAMPLED
    feats = {k: [] for k in ("X1", "hand_mean", "hand_sd", "region_ts", "pts")}
    rs = {k: [] for k in ("X1", "hand_mean", "hand_sd", "region_ts", "pts")} if do_rs else None
    feats2 = {k: [] for k in ("X1", "hand_mean", "hand_sd", "region_ts", "pts")}
    rows, rows2 = [], []
    for ent, e in entry.items():
        f = e["files"]
        local = {k: fetch(u, s, folder) for k, (u, s) in f.items() if k in ("cifti", "conf", "events") or (do_rs and k in ("L", "R"))}
        xraw, tr = load_cifti(local["cifti"], st)
        T = xraw.shape[1]
        conf = pd.read_csv(local["conf"], sep="\t")
        if len(conf) != T:
            raise ValueError(f"confound rows {len(conf)} != CIFTI time points {T}")
        fd = conf["framewise_displacement"].fillna(0).to_numpy()
        gs = conf["global_signal"].to_numpy()
        dur = T * tr
        W = interp_matrix(T, tr)
        dur1 = W.shape[0]  # samples on the 1 Hz grid = (T-1)*tr + 1
        variants = [("native", clean(xraw), feats)]
        if do_rs:
            cort = resampled_cortex(local["L"], local["R"], st)
            if cort.shape[1] != T:
                raise ValueError("fsaverage5 time points differ from CIFTI")
            xr = xraw.copy(); xr[:59412] = cort; del cort
            variants.append(("resampled", clean(xr), rs)); del xr
        del xraw
        starts = window_plan(ds, sub, ent, dur1, nper.get(ent, 0))
        if len(starts) < nper.get(ent, 0):
            print(f"  WINDOW SHORTFALL {ent}: {len(starts)}/{nper[ent]}", flush=True)
        blocks = []
        if ds in T2_TASK and ent == T2_TASK[ds][0]:
            ev = pd.read_csv(local["events"], sep="\t")
            for _, r in ev[ev.trial_type.isin(T2_TASK[ds][1])].sort_values("onset").iterrows():
                if int(round(r.onset + OFFSET)) + WIN2 <= dur1:
                    blocks.append((r.trial_type, float(r.onset)))
        for vname, x, store in variants:
            x1 = x @ W.T                     # (91282, T1hz)
            parcel, parcel1 = P @ x, P @ x1  # original TR / 1 Hz
            regions = Rm @ x
            for kind, items, win, dst in (("task", [(e["class"], s) for s in starts], WIN, store),
                                           ("block", blocks, WIN2, feats2 if vname == "native" else None)):
                if dst is None:
                    continue
                for k, (lab, s) in enumerate(items):
                    a = int(round(s + OFFSET))
                    trs = np.minimum(int(np.ceil(a / tr)) + np.arange(int(round(win / tr))), T - 1)
                    dst["X1"].append(x1[:, a:a + win])
                    dst["hand_mean"].append(parcel[:, trs].mean(1)); dst["hand_sd"].append(parcel[:, trs].std(1))
                    dst["region_ts"].append(regions[:, trs].T)
                    dst["pts"].append(parcel1[:, a:a + win].reshape(379, win // 2, 2).mean(-1).astype(np.float16))
                    if vname == "native":
                        (rows if kind == "task" else rows2).append(dict(
                            kind=kind, run=ent, cls=e["class"], label=lab, k=k, start=s, run_len=dur, tr=tr,
                            fd_mean=fd[trs].mean(), fd_max=fd[trs].max(), gs_mean=gs[trs].mean(), gs_sd=gs[trs].std()))
            del x1, parcel, parcel1, regions
        del variants, x
        for p in local.values():
            p.unlink()
    res = {}
    if mode == "base":
        res.update({k: v for k, v in embed(np.stack(feats["X1"]), ["base"], mode).items()})
    else:
        for tag, store, names in (("", feats, ["ubm", "perm"]), ("b_", feats2, ["ubm", "perm"]), ("rs_", rs, ["ubm"])):
            if not store or not store["X1"]:
                continue
            emb = embed(np.stack(store["X1"]), names, mode)
            res.update({tag + k: v for k, v in emb.items()})
            for k in ("hand_mean", "hand_sd", "region_ts"):
                res[tag + k] = np.stack(store[k]).astype(np.float32)
            res[tag + "pts"] = np.stack(store["pts"])
    res["meta"] = pd.DataFrame(rows).to_json()
    if rows2:
        res["b_meta"] = pd.DataFrame(rows2).to_json()
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(out.stem + ".tmp.npz")
    np.savez(tmp, **res)
    os.replace(tmp, out)
    shutil.rmtree(folder, ignore_errors=True)
    return f"{len(rows)} task windows, {len(rows2)} block windows"


if __name__ == "__main__":
    ds, sub = sys.argv[1], sys.argv[2]
    mode = sys.argv[sys.argv.index("--mode") + 1] if "--mode" in sys.argv else "main"
    inv = json.load(open(ROOT / "results" / "inventory.json"))[ds]
    t0 = time.time()
    try:
        msg = subject(ds, sub, inv[sub], static(), mode)
    except Exception as e:
        msg = f"EXCLUDED: {type(e).__name__}: {e}"
        shutil.rmtree(RAW / ds / sub, ignore_errors=True)
    line = f"{sub}\t{mode}\t{msg}\t{time.time() - t0:.0f}s"
    with open(ROOT / "results" / f"extract_log_{ds}.tsv", "a") as fh:
        fh.write(line + "\n")
    print(ds, line, flush=True)
