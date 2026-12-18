# Step 0: how universal_brain takes fMRI (API notes)

Checked 2026-12-17 on universal-brain 0.1.1 (PyPI), torch 2.16.0 (CPU), nilearn 0.14.1. Read from the installed package source (`universal_brain/`, `neuraltrain/pretrain/`, `neuralset/extractors/`).

## Verdict: a usable fMRI path exists on CPU (not BLOCKED)

- `universal_brain.load_encoder(size, device="fmri")` works for every released size (`xtiny`, `tiny`, `small`, `base`). Each release config (`facebook/universal-brain-<size>` on Hugging Face) has an `fmri` tokenizer.
- It returns `OnDeviceFmriEncoder`. Call it as `enc(x)`, where `x` is a float tensor of shape **(windows, 91282, samples)**. Optionally pass `sample_times`. With no `sample_times`, the samples are assumed to be at the feature rate of **1.0 Hz**. No channel positions are needed: the surface tokenizer reads none.
- Output: tokens of shape (windows, n_spatial_patches × n_time_patches, D). For a whole 91k axis there are **407 spatial patches**: 360 Glasser cortical areas (`grid="glasser"`, both hemispheres) plus 47 compact subcortical patches. Time patches are **2 samples (2 s)** each and do not overlap. D = 128 / 192 / 384 / 768 for xtiny / tiny / small / base.
- Subcortical patches that read only zeros are marked invalid (missing), "e.g. fsaverage data resampled to fs_LR". So pretraining also covered cortex-only inputs.

## Expected input (from the release's tokenizer config `tokenizers.fmri.extractor`)

| Item | Value |
|---|---|
| Space | CIFTI **fsLR 91k grayordinates** (`space == 'fsLR'`): 29,696 L cortex + 29,716 R cortex + 31,870 subcortical voxels, HCP standard order (`CiftiProjector(selected_rois=[cortex, subcortical], standard_order=True)`) |
| Typical source | fMRIPrep/HCP `space-fsLR_den-91k_bold.dtseries.nii` |
| Sampling | resampled to **1 Hz** with `np.interp` (any TR; read from the dtseries header) |
| Temporal offset | **+5 s** (a window starting at t reads data from t+5 s, about the HRF lag) |
| Cleaning | per run: linear **detrend** + **z-score** per grayordinate (`zscore_sample`); no confound regression, no filtering, no smoothing |
| Atlas | Glasser HCP-MMP1.0 (via the pinned hcp_utils labels) for cortical patches; HCP 91282_Greyordinates template for the subcortical voxel order |
| Storage | float16 |

`universal_brain.load_processor(size, device="fmri")` builds this from a `.dtseries.nii`, but it needs `hcp_utils` (not installed; it isn't a dependency). I reimplemented the same steps in numpy (code/pipeline.py) instead.

## Template files: a reproducibility problem found and fixed

Building the fMRI tokenizer downloads 5 fsLR template files from TemplateFlow's S3 bucket (`templateflow.s3.amazonaws.com`) and checks each against a SHA-256 pinned in `neuraltrain/models/sit.py`. **TemplateFlow republished these files on 11 Dec 2026, so a fresh install fails with "invalid hash value".** The bucket is versioned, so I fetched earlier object versions from the same host and kept only those whose SHA-256 matches the pin exactly. All 5 matched the 1 Dec 2026 versions (version ids in `results/templateflow_versions.txt`). Without this step the fMRI encoder can't be built at all. Upstream should pin by version id. This is worth reporting to the UBM maintainers (not done: it needs your yes).

Two other pinned files (HCP `91282_Greyordinates.dscalar.nii` and hcp_utils Glasser labels, both on GitHub at pinned commits) downloaded and verified without trouble.

## CPU cost (4 CPU threads, no gradients, 4 windows × 30 s × 91,282 grayordinates)

| size | params | output dim | time per 30-s window | peak RSS |
|---|---|---|---|---|
| xtiny | 45.3M | 128 | 0.45 s | 2.7 GB |
| tiny | 49.1M | 192 | 1.1 s | 3.4 GB |
| small | 65.0M | 384 | 2.4 s | 5.1 GB |
| base | 128.7M | 768 | 5.8 s | 8.2 GB |

All sizes fit in 16 GB. I use **small** (see the preregistration for why, not base).

## How our data reaches that input (the chosen datasets have no CIFTI outputs)

AOMIC's fMRIPrep derivatives on OpenNeuro provide MNI152NLin2009cAsym volumes, T1w volumes and **fsaverage5** surface time series (sampled from each subject's own surfaces), but no fsLR/CIFTI. I build the 91k input like this:

- **Cortex**: fsaverage5 (10,242 vertices per hemisphere) → fsLR 32k, by inverse-distance weighting of the 3 nearest fsaverage5 vertices on the fsaverage sphere. Uses nilearn's bundled fsaverage5 sphere and TemplateFlow `tpl-fsLR_hemi-{L,R}_space-fsaverage_den-32k_sphere.surf.gii` (current version, SHA-256 in `assets/sphere_hashes.txt`). I then keep the CIFTI cortical vertices (medial wall dropped) in the 91k template's order. HCP's own pipeline uses adaptive barycentric resampling, so this is an approximation.
- **Subcortex**: the MNI152NLin2009cAsym preprocessed BOLD, sampled (nearest voxel) at the world coordinates of the 31,870 subcortical voxels of the 91k template (which is MNI152NLin6Asym, 2 mm). The two MNI templates differ by a few mm, so this is approximate too.
