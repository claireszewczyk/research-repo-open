#!/bin/bash
# F2 one-command rerun (CPU only; ~8-10 h on 4 CPUs / 16 GB).
# Needs: openneuro-derivatives.s3.amazonaws.com, s3.amazonaws.com/openneuro.org, huggingface.co, PyPI,
# raw.githubusercontent.com (UBM's pinned HCP files) and templateflow.s3.amazonaws.com.
set -euo pipefail
cd "$(dirname "$0")/.."
VENV=${VENV:-DATA_DIR/ubenv}
[ -x "$VENV/bin/python" ] || { python3 -m venv "$VENV"; "$VENV/bin/pip" install -q torch universal-brain nibabel nilearn mne scikit-learn scipy pandas pyarrow h5py huggingface_hub lightgbm; }
PY="$VENV/bin/python -I"
# 1. TemplateFlow fsLR files at the S3 versions matching universal-brain 0.1.1's pinned SHA-256s
#    (TemplateFlow republished them on 2026-12-11; fix copied from P-B fMRI side)
D=$($PY -c "import torch;print(torch.hub.get_dir())")/templateflow/tpl-fsLR; mkdir -p "$D" assets results cache
TF=https://templateflow.s3.amazonaws.com/tpl-fsLR
while read -r name vid; do
  [ -f "$D/$name" ] || curl -sSf -o "$D/$name" "$TF/$name${vid:+?versionId=$vid}"
done <<'EOT'
tpl-fsLR_hemi-L_den-32k_sphere.surf.gii
tpl-fsLR_hemi-L_den-32k_desc-nomedialwall_dparc.label.gii sZ3YftqvkwVjn_sMHKVyDyy0_zKs00h3
tpl-fsLR_hemi-R_den-32k_desc-nomedialwall_dparc.label.gii FDRQ316fB3MRrQEq86K318TJ_axiGe9n
tpl-fsLR_den-32k_hemi-L_midthickness.surf.gii RZZZ5xpP4cOAU1do5w8ysCp9mtM32Cl4
tpl-fsLR_den-32k_hemi-R_midthickness.surf.gii 4H7mRNIp5ZfxhVJWNFXfrepwL6vfp67s
EOT
for h in L R; do f=tpl-fsLR_hemi-${h}_space-fsaverage_den-32k_sphere.surf.gii; [ -f assets/$f ] || curl -sSf -o assets/$f $TF/$f; done
# 2. inventory (S3 listings), 3. extraction (one process per subject, resumable)
[ -f results/inventory.json ] || $PY code/inventory.py
code/extract_all.sh
DATASETS=ds000009 MODE=base code/extract_all.sh   # S7 UBM-base (secondary)
# 4. analysis, 5. report
for ds in ds000009 ds001748 ds001242; do $PY code/analysis.py $ds; done
$PY code/analysis.py site
$PY code/analysis.py base ds000009
$PY code/report.py
