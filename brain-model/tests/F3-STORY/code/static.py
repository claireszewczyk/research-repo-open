"""Static 91k geometry: CIFTI cortical vertex ids, subcortical MNI6 mm coords, Glasser+subcortex
labels (1..379), auditory / non-auditory parcel sets.  Data-free."""
from pathlib import Path
import numpy as np, nibabel as nib
ROOT = Path(__file__).resolve().parents[1]
HUB = Path.home() / ".cache/torch/hub"
def static():
    out = ROOT / "cache" / "static.npz"
    if out.exists():
        return dict(np.load(out, allow_pickle=True))
    bm = nib.load(HUB / "hcp" / "91282_Greyordinates.dscalar.nii").header.get_axis(1)
    verts = {h: [m for n, s, m in bm.iter_structures() if n == f"CIFTI_STRUCTURE_CORTEX_{hemi}"][0].vertex
             for h, hemi in (("L", "LEFT"), ("R", "RIGHT"))}
    sub_ijk = np.concatenate([m.voxel for n, s, m in bm.iter_structures() if "CORTEX" not in n])
    sub_mm = nib.affines.apply_affine(bm.affine, sub_ijk)
    labels = np.load(HUB / "hcp_utils" / "mmp_1.0.npz")["map_all"]
    st = dict(vL=verts["L"], vR=verts["R"], sub_mm=sub_mm, labels=labels)
    np.savez(out, **st)
    return st
if __name__ == "__main__":
    st = static(); print({k: v.shape for k, v in st.items()}, st["labels"].min(), st["labels"].max())
