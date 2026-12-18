"""Sanity checks of the raw->91k projection on one subject (geometry + signal)."""
import sys, time, numpy as np, nibabel as nib
sys.path.insert(0, "code")
from proj import *; from static import static
d = sys.argv[1]; s = sys.argv[2]; task = sys.argv[3]
st = static(); HUB = Path.home()/".cache/torch/hub"
t0 = time.time()
cx = np.concatenate([cortex_points_T1w(f"{d}/{s}_hemi-{h}_midthickness.surf.gii", f"{d}/{s}_hemi-{h}_space-fsLR_desc-reg_sphere.surf.gii",
     "assets/tpl-fsLR_hemi-%s_den-32k_sphere.surf.gii" % h, st["v"+h]) for h in "LR"])
sc = subcortex_points_T1w(f"{d}/{s}_from-T1w_to-MNI152NLin6Asym_mode-image_xfm.h5", st["sub_mm"])
print("geometry", time.time()-t0, "s")
def lab(img, pts):
    im = nib.load(img); ijk = np.rint(nib.affines.apply_affine(np.linalg.inv(im.affine), pts)).astype(int)
    return np.asarray(im.dataobj)[ijk[:,0], ijk[:,1], ijk[:,2]]
rib = lab(f"{d}/{s}_desc-ribbon_mask.nii.gz", cx); print("cortex pts in ribbon:", (rib>0).mean())
ds = lab(f"{d}/{s}_dseg.nii.gz", sc); print("subcortex dseg counts (0 bg,1 GM,2 WM,3 CSF):", np.bincount(ds.astype(int), minlength=4)/len(ds))
dsc = lab(f"{d}/{s}_dseg.nii.gz", cx); print("cortex dseg counts:", np.bincount(dsc.astype(int), minlength=4)/len(dsc))
# negative control: identity (no warp) for subcortex
ds0 = lab(f"{d}/{s}_dseg.nii.gz", st["sub_mm"]); print("subcortex WITHOUT warp:", np.bincount(ds0.astype(int), minlength=4)/len(ds0))
pts = np.concatenate([cx, sc])
t0 = time.time()
x, gs, hmc = project(f"{d}/{s}_task-{task}_bold.nii.gz", f"{d}/{s}_task-{task}_from-orig_to-boldref_mode-image_desc-hmc_xfm.txt",
                     f"{d}/{s}_task-{task}_from-boldref_to-T1w_mode-image_desc-coreg_xfm.txt", pts)
print("project", x.shape, time.time()-t0, "s")
fd = framewise_displacement(hmc); print("FD mean/max", fd.mean(), fd.max())
m = x.mean(1); print("mean signal cortex/subcortex", m[:59412].mean(), m[59412:].mean(), "zero frac", (m==0).mean())
tsnr = m / (x.std(1)+1e-6); print("tSNR median cortex/sub", np.median(tsnr[:59412]), np.median(tsnr[59412:]))
# coreg check: compare boldref sampled at cortex vs. at points shifted 5 mm outward is complex; instead
# check the projected mean image correlates with the T1w-space GM probability... skip; report tSNR
np.save("cache/test_x.npy", x[:, :]); np.save("cache/test_pts.npy", pts)
