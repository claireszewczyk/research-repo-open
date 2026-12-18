#!/bin/bash
# One-command rerun of P-B fMRI side (CPU only, ~6-8 h on 4 CPUs / 16 GB).
# Needs network access to s3.amazonaws.com/openneuro.org, huggingface.co, PyPI,
# raw.githubusercontent.com and templateflow.s3.amazonaws.com.
set -euo pipefail
cd "$(dirname "$0")/.."
VENV=${VENV:-DATA_DIR/ubenv}
[ -x "$VENV/bin/python" ] || { python3 -m venv "$VENV"; "$VENV/bin/pip" install -q torch universal-brain nilearn nibabel scikit-learn scipy pandas pyarrow h5py huggingface_hub; }
PY="$VENV/bin/python -I"

# 1. TemplateFlow files at the versions whose SHA-256 the package pins (TemplateFlow
#    republished them on 2026-12-11, which breaks a fresh install; see docs/01_api_notes.md)
D=$($PY -c "import torch;print(torch.hub.get_dir())")/templateflow/tpl-fsLR; mkdir -p "$D"
TF=https://templateflow.s3.amazonaws.com/tpl-fsLR
while read -r name vid; do
  [ -f "$D/$name" ] || curl -sSf -o "$D/$name" "$TF/$name${vid:+?versionId=$vid}"
done <<'EOF'
tpl-fsLR_hemi-L_den-32k_sphere.surf.gii
tpl-fsLR_hemi-L_den-32k_desc-nomedialwall_dparc.label.gii sZ3YftqvkwVjn_sMHKVyDyy0_zKs00h3
tpl-fsLR_hemi-R_den-32k_desc-nomedialwall_dparc.label.gii FDRQ316fB3MRrQEq86K318TJ_axiGe9n
tpl-fsLR_den-32k_hemi-L_midthickness.surf.gii RZZZ5xpP4cOAU1do5w8ysCp9mtM32Cl4
tpl-fsLR_den-32k_hemi-R_midthickness.surf.gii 4H7mRNIp5ZfxhVJWNFXfrepwL6vfp67s
EOF
mkdir -p assets results cache
for h in L R; do f=tpl-fsLR_hemi-${h}_space-fsaverage_den-32k_sphere.surf.gii; [ -f assets/$f ] || curl -sSf -o assets/$f $TF/$f; done
sha256sum -c assets/sphere_hashes.txt --quiet --status 2>/dev/null || (cd assets && sha256sum -c sphere_hashes.txt) || echo "WARNING: fsLR-on-fsaverage sphere differs from the one used"

# 2. Inventory (S3 listings), 3. extraction (resumable), 4. analysis
[ -f results/inventory.json ] || $PY code/inventory.py
$PY code/pipeline.py ds002790 36
$PY code/pipeline.py ds002785 36
$PY code/analysis.py ds002790 ds002785
$PY code/analysis_k6.py ds002790
$PY code/analysis_k6.py ds002785
$PY code/analysis.py cross
$PY code/report.py
