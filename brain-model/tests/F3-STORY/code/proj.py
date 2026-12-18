"""Project raw Narratives BOLD onto the 91,282 fsLR grayordinates using fMRIPrep's own
(minimal-level) transforms and surfaces.  No preprocessed BOLD exists on S3 for ds002345,
so this is the closest correct path we could build on CPU:

  91k point (cortex: fsLR-32k vertex -> subject midthickness via the subject's
             fsLR-registered sphere; subcortex: MNI152NLin6Asym 2 mm voxel -> T1w via the
             subject's nonlinear T1w<->MNI6 warp)
    -> T1w world  -> boldref (inverse of fMRIPrep's coreg)  -> each raw volume (fMRIPrep's
       per-volume head-motion affine)  -> trilinear sample of the raw BOLD.

Not done (deviations, see docs/deviations.md): susceptibility-distortion correction and
slice-timing correction.  One interpolation step only (raw -> grayordinate), as fMRIPrep does.
"""
import re
from pathlib import Path
import numpy as np, nibabel as nib
from scipy.spatial import cKDTree
from scipy.ndimage import map_coordinates

LPS = np.diag([-1.0, -1.0, 1.0])


def read_itk_affines(path):
    """List of 4x4 matrices (LPS, ITK 'fixed->moving' point maps) from an ITK .txt file."""
    txt = Path(path).read_text()
    out = []
    for block in re.split(r"#Transform \d+", txt)[1:]:
        p = np.array(re.search(r"Parameters: ([^\n]*)", block).group(1).split(), float)
        c = np.array(re.search(r"FixedParameters: ([^\n]*)", block).group(1).split(), float)
        A, t = p[:9].reshape(3, 3), p[9:12]
        M = np.eye(4); M[:3, :3] = A; M[:3, 3] = t + c - A @ c
        out.append(M)
    return out


def ras_map(M_lps):
    """Convert an LPS point map into the equivalent RAS point map."""
    F = np.eye(4); F[:3, :3] = LPS
    return F @ M_lps @ F


def cortex_points_T1w(mid_gii, sphere_gii, tpl_sphere_gii, verts):
    """T1w RAS coordinates of fsLR-32k vertices `verts` on the subject's midthickness.
    Barycentric-ish: inverse-distance weighting of the 3 nearest subject vertices on the
    fsLR-registered sphere (same scheme P-B used for fsaverage5 -> fsLR)."""
    mid = nib.load(mid_gii).darrays[0].data.astype(np.float64)
    sph = nib.load(sphere_gii).darrays[0].data.astype(np.float64)
    tpl = nib.load(tpl_sphere_gii).darrays[0].data.astype(np.float64)[verts]
    sph /= np.linalg.norm(sph, axis=1, keepdims=True)
    tpl /= np.linalg.norm(tpl, axis=1, keepdims=True)
    d, i = cKDTree(sph).query(tpl, k=3)
    w = 1.0 / np.maximum(d, 1e-9); w /= w.sum(1, keepdims=True)
    return np.einsum("nk,nkd->nd", w, mid[i])


def subcortex_points_T1w(h5, sub_mm):
    """Map MNI152NLin6Asym world points (RAS) to T1w world (RAS) with the subject's
    'from-T1w_to-MNI152NLin6Asym' composite (which maps MNI points to T1w points)."""
    import nitransforms as nt
    xf = nt.manip.load(str(h5), fmt="itk")
    return np.asarray(xf.map(sub_mm), float)


def project(bold_nii, hmc_txt, coreg_txt, pts_T1w):
    """Sample raw BOLD at T1w points through coreg^-1 and per-volume HMC. -> (n_pts, T) float32."""
    img = nib.load(bold_nii)
    data = np.asarray(img.dataobj, dtype=np.float32)
    T = data.shape[3]
    hmc = [ras_map(M) for M in read_itk_affines(hmc_txt)]
    if len(hmc) != T:
        raise ValueError(f"HMC transforms {len(hmc)} != volumes {T}")
    coreg = ras_map(read_itk_affines(coreg_txt)[0])     # T1w point -> boldref point
    P = np.c_[pts_T1w, np.ones(len(pts_T1w))].T          # 4 x n
    Pb = coreg @ P                                       # boldref world
    inv_aff = np.linalg.inv(img.affine)
    out = np.empty((len(pts_T1w), T), np.float32)
    for t in range(T):
        vox = (inv_aff @ hmc[t] @ Pb)[:3]
        out[:, t] = map_coordinates(data[..., t], vox, order=1, mode="nearest")
    # raw-space global signal (mean over in-brain voxels, crude mask) for the nuisance twin
    m = data.mean(3); mask = m > np.percentile(m, 60)
    gs = data[mask].mean(0)
    return out, gs, hmc


def framewise_displacement(hmc, radius=50.0):
    """Power FD from the per-volume rigid matrices (rotation via small-angle of R - I)."""
    params = []
    for M in hmc:
        R, t = M[:3, :3], M[:3, 3]
        rx = np.arctan2(R[2, 1], R[2, 2]); ry = np.arcsin(-np.clip(R[2, 0], -1, 1)); rz = np.arctan2(R[1, 0], R[0, 0])
        params.append(np.r_[t, radius * np.array([rx, ry, rz])])
    p = np.array(params)
    fd = np.r_[0, np.abs(np.diff(p, axis=0)).sum(1)]
    return fd
