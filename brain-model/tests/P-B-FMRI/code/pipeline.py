"""P-B fMRI side: per-subject feature extraction (resumable).

For each subject: download the 4 task runs' fMRIPrep derivatives from the OpenNeuro S3
bucket, build the CIFTI-91k-like matrix (fsaverage5->fsLR32k cortex + MNI-sampled
subcortex), clean it as UBM's extractor does, cut windows, compute HAND / nuisance
features and frozen UBM + PERM (small) embeddings, save one .npz and delete the raw files.

Usage: python -I pipeline.py <ds> <n_subjects>
"""
import json, os, shutil, subprocess, sys, time, hashlib
from pathlib import Path
import numpy as np, pandas as pd, nibabel as nib, scipy.signal
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "cache" / "raw"          # untrusted downloads live only here
FEAT = ROOT / "cache" / "feat"
B = "https://s3.amazonaws.com/openneuro.org/"
TR = 2.0
WIN, FIRST, STEP, OFFSET, MAXWIN = 20, 10, 20, 5, 8
TASKS = {"ds002790": ["restingstate", "workingmemory", "stopsignal", "emomatching"],
         "ds002785": ["anticipation", "emomatching", "gstroop", "workingmemory"]}
SIZE = "small"
HUB = Path.home() / ".cache/torch/hub"


# ---------------------------------------------------------------- static assets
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
    st = dict(fs_idx=np.concatenate(idx), fs_w=np.concatenate(wts), sub_mm=sub_mm,
              labels=labels, region_of_parcel=region)
    np.savez(out, **st)
    return st


# ---------------------------------------------------------------- encoders
_ENC = {}
def encoders():
    if not _ENC:
        import torch, universal_brain as ub
        torch.set_num_threads(4)
        _ENC["ubm"] = ub.load_encoder(SIZE, device="fmri", progress=False).eval()
        perm = ub.load_encoder(SIZE, device="fmri", progress=False).eval()
        g = torch.Generator().manual_seed(7)
        with torch.no_grad():
            for _, p in perm.named_parameters():
                flat = p.data.view(-1)
                flat.copy_(flat[torch.randperm(flat.numel(), generator=g)])
        _ENC["perm"] = perm
    return _ENC


def embed(x):
    """x: (n, 91282, 20) float32 -> dict of pooled (n, D) and time (n, 10*D) readouts."""
    import torch
    out = {}
    for name, enc in encoders().items():
        pooled, timer = [], []
        with torch.no_grad():
            for b in range(0, len(x), 4):
                tok = enc(torch.from_numpy(x[b:b + 4]))           # (b, 407*10, D), space-major
                tok = tok.unflatten(1, (407, -1))                    # (b, space, time, D)
                valid = (tok.abs().sum(-1) > 0).float().unsqueeze(-1)
                pooled.append(((tok * valid).sum((1, 2)) / valid.sum((1, 2)).clamp(min=1)).numpy())
                timer.append(((tok * valid).sum(1) / valid.sum(1).clamp(min=1)).flatten(1).numpy())
        out[f"{name}_pooled"] = np.concatenate(pooled).astype(np.float32)
        out[f"{name}_time"] = np.concatenate(timer).astype(np.float16)
    return out


# ---------------------------------------------------------------- data
def fetch(key, size, folder):
    folder.mkdir(parents=True, exist_ok=True)
    dest = folder / Path(key).name
    if not (dest.exists() and dest.stat().st_size == size):
        for attempt in range(4):
            r = subprocess.run(["curl", "-sSf", "-o", str(dest), B + key])
            if r.returncode == 0 and dest.stat().st_size == size:
                break
            time.sleep(2 ** attempt)
        else:
            raise IOError(f"download failed or size mismatch: {key}")
    return dest


def clean(x):
    x = scipy.signal.detrend(x, axis=1, type="linear")
    sd = x.std(1, keepdims=True)
    return np.where(sd > 0, (x - x.mean(1, keepdims=True)) / np.where(sd > 0, sd, 1), 0).astype(np.float32)


def run_matrix(files, st):
    L = np.stack([d.data for d in nib.load(files["L"]).darrays], 1)
    R = np.stack([d.data for d in nib.load(files["R"]).darrays], 1)
    surf = np.concatenate([L, R]).astype(np.float32)                  # (20484, T)
    cortex = np.einsum("vk,vkt->vt", st["fs_w"], surf[st["fs_idx"]])  # (59412, T)
    img = nib.load(files["vol"])
    ijk = np.rint(nib.affines.apply_affine(np.linalg.inv(img.affine), st["sub_mm"])).astype(int)
    for a in range(3):
        ijk[:, a] = np.clip(ijk[:, a], 0, img.shape[a] - 1)
    vol = np.asarray(img.dataobj, dtype=np.float32)
    sub = vol[ijk[:, 0], ijk[:, 1], ijk[:, 2], :]
    del vol
    T = L.shape[1]
    if sub.shape[1] != T or img.shape[3] != T:
        raise ValueError(f"time points differ: gifti {T}, volume {img.shape[3]}")
    return clean(np.concatenate([cortex, sub])), T


def to_1hz(x):
    """np.interp from TR=2 s to 1 Hz on the original duration (UBM's _resample_trs)."""
    T = x.shape[1]
    t_new = np.arange(0, (T - 1) * TR + TR - 1.0, 1.0)
    out = np.empty((x.shape[0], len(t_new)), np.float32)
    out[:, 0::2] = x[:, : len(t_new[0::2])]
    odd = np.arange(1, len(t_new), 2)
    lo = odd // 2
    hi = np.minimum(lo + 1, T - 1)
    out[:, odd] = 0.5 * (x[:, lo] + x[:, hi])
    return out


def windows_for_run(T, events, task):
    dur = T * TR
    wins = []
    for k in range(MAXWIN):
        s = FIRST + STEP * k
        if s + OFFSET + WIN <= dur:
            wins.append(("task", k, float(s)))
    blocks = []
    if task == "emomatching" and events is not None:
        ev = events.sort_values("onset").reset_index(drop=True)
        prev = None
        for _, r in ev.iterrows():
            if r.trial_type != prev:
                if r.onset + OFFSET + WIN <= dur:
                    blocks.append((r.trial_type, len(blocks), float(r.onset)))
                prev = r.trial_type
    return wins, blocks


def subject(ds, sub, files_by_task, st):
    out = FEAT / ds / f"{sub}.npz"
    if out.exists():
        return "cached"
    folder = RAW / ds / sub
    rows, X1hz, hand_mean, hand_sd, region_ts = [], [], [], [], []
    labels = st["labels"]
    region_of_voxel = st["region_of_parcel"][labels - 1]
    P = np.zeros((379, labels.size), np.float32)
    P[labels - 1, np.arange(labels.size)] = 1
    P /= P.sum(1, keepdims=True)
    Rm = np.zeros((20, labels.size), np.float32)
    Rm[region_of_voxel, np.arange(labels.size)] = 1
    Rm /= Rm.sum(1, keepdims=True)
    for task, files in files_by_task.items():
        local = {k: fetch(key, size, folder) for k, (key, size) in files.items()}
        x, T = run_matrix(local, st)
        conf = pd.read_csv(local["conf"], sep="\t")
        if len(conf) != T:
            raise ValueError("confounds rows != time points")
        fd = conf["framewise_displacement"].fillna(0).to_numpy()
        gs = conf["global_signal"].to_numpy()
        events = pd.read_csv(local["events"], sep="\t") if "events" in local else None
        if events is not None and (events.onset.max() > T * TR):
            raise ValueError("events beyond end of run")
        wins, blocks = windows_for_run(T, events, task)
        x1 = to_1hz(x)
        parcel = P @ x                                              # (379, T)
        regions = Rm @ x                                            # (20, T)
        for kind, items in (("task", wins), ("block", blocks)):
            for lab, k, s in items:
                a, b = s + OFFSET, s + OFFSET + WIN                 # seconds
                tr = np.arange(int(np.ceil(a / TR)), int(np.ceil(b / TR)))
                X1hz.append(x1[:, int(a): int(a) + WIN])
                hand_mean.append(parcel[:, tr].mean(1)); hand_sd.append(parcel[:, tr].std(1))
                region_ts.append(regions[:, tr].T)
                rows.append(dict(kind=kind, task=task, label=task if kind == "task" else lab, k=k,
                                 start=s, run_len=T * TR, fd_mean=fd[tr].mean(), fd_max=fd[tr].max(),
                                 gs_mean=gs[tr].mean(), gs_sd=gs[tr].std()))
        for f in local.values():
            f.unlink()
        del x, x1
    emb = embed(np.stack(X1hz))
    out.parent.mkdir(parents=True, exist_ok=True)
    meta = pd.DataFrame(rows)
    np.savez(out, hand_mean=np.stack(hand_mean).astype(np.float32), hand_sd=np.stack(hand_sd).astype(np.float32),
             region_ts=np.stack(region_ts).astype(np.float32), meta=meta.to_json(), **emb)
    shutil.rmtree(folder, ignore_errors=True)
    return f"{len(rows)} windows"


def main(ds, n):
    inv = json.load(open(ROOT / "results" / "inventory.json"))[ds]
    st = static()
    log = ROOT / "results" / f"extract_log_{ds}.tsv"
    done = 0
    for sub in sorted(inv):
        if done >= n:
            break
        t0 = time.time()
        try:
            msg = subject(ds, sub, inv[sub], st)
            done += 1
        except Exception as e:  # integrity failure -> replaced by next eligible (prereg)
            msg = f"EXCLUDED: {type(e).__name__}: {e}"
            shutil.rmtree(RAW / ds / sub, ignore_errors=True)
        with open(log, "a") as fh:
            fh.write(f"{sub}\t{msg}\t{time.time() - t0:.0f}s\n")
        print(ds, sub, msg, f"{time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]))
