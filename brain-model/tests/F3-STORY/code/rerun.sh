#!/bin/bash
# One-command rerun of F3 (CPU only, ~6-8 h on 4 CPUs / 16 GB; ~15 GB disk for cached projections).
# Needs: s3.amazonaws.com/openneuro.org, openneuro-derivatives.s3.amazonaws.com, huggingface.co,
# PyPI, raw.githubusercontent.com (UBM pinned files) and templateflow.s3.amazonaws.com.
set -euo pipefail
cd "$(dirname "$0")/.."
VENV=${VENV:-DATA_DIR/ubenv}
[ -x "$VENV/bin/python" ] || { python3 -m venv "$VENV"; "$VENV/bin/pip" install -q torch universal-brain nibabel nilearn scikit-learn scipy pandas pyarrow h5py huggingface_hub nitransforms; }
PY="$VENV/bin/python -I"
# 1. TemplateFlow fsLR files at the versions whose SHA-256 UBM pins (republished 2026-12-11; fix from P-B)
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
for h in L R; do f=tpl-fsLR_hemi-${h}_den-32k_sphere.surf.gii; [ -f assets/$f ] || curl -sSf -o assets/$f $TF/$f; done
(cd assets && sha256sum -c ../results/sphere_hashes.txt) || echo "WARNING: fsLR sphere differs from the one used"
# 2. S3 listings
[ -f cache/raw_keys.tsv ] || $PY code/list_s3.py https://s3.amazonaws.com/openneuro.org ds002345/sub- cache/raw_keys.tsv
[ -f cache/deriv_keys.tsv ] || $PY code/list_s3.py https://openneuro-derivatives.s3.amazonaws.com fmriprep/ds002345-fmriprep/sub- cache/deriv_keys.tsv
# 3. projection (resumable), 4. features, 5. analysis
for s in prettymouth merlin; do $PY code/extract.py $s; done; $PY code/extract.py pieman 40
$PY code/embed.py prettymouth --noaud; $PY code/embed.py merlin; $PY code/embed.py pieman
$PY code/analysis.py --selftest
$PY code/analysis.py prettymouth merlin            # the pre-registered verdict run (results/results.json)
# 6. conditional K3 (results.json said K3 triggered; deviations D3)
$PY code/embed_k3.py prettymouth; $PY code/analysis_k3.py prettymouth merlin   # results/k3_regressed.json
# 7. exploratory (deviations D4), not in the verdict
$PY code/explore_weighted.py prettymouth merlin   # results/explore_weighted.json
# 8. secondary story (deviations D5), not in the verdict
cp results/results.json results/results_verdict_2story.json
$PY code/analysis.py prettymouth merlin pieman && mv results/results.json results/results_with_pieman.json && cp results/results_verdict_2story.json results/results.json
$PY code/explore_weighted_pieman.py   # results/explore_weighted_pieman.json
