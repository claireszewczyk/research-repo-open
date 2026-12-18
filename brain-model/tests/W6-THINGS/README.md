# W6 seen-image matching (THINGS-EEG)

Wave 6, new direction 3 ("tasks where handcrafted baselines are weak"). This is the visual counterpart of the heard-speech test.

**Verdict: NULL** (see `verdict.md`). Frozen UBM embeddings identify which of 200 never-trained object concepts a person saw at about 3x chance. The standard linear ERP decoder on the same channels does clearly better, in both pre-registered subject halves, and UBM adds nothing on top of it.

**Another round?** No, not as framed. Here the handcrafted baseline was strong, not weak, and UBM's best readout trailed it by 3–4 points.

## Files

- `docs/preregistration.md` (hashed in `docs/00_hashes.txt` before any fit), `docs/premortem.md`, `docs/deviations.md` (D1–D5), `docs/results.md`
- `verdict.md`, `dinner_version.md`
- `results/`
  - `tables.md`: every arm and metric, per half
  - `secondary.md`: nulls, kill tests, UBM+HAND, EOG, cross-subject
  - `summary.json`, `secondary.json`, `xsub.json`
  - `per_subject/`: every number per subject, including all 200 null values
- `code/`: the full pipeline. `RERUN.sh` reruns everything from the OpenNeuro S3 bucket.

## Setup in one paragraph

The data is OpenNeuro ds003825 (Grootswagers et al. 2022, CC0), downloaded from the S3 bucket. It's the preprocessed 250 Hz EEGLAB derivative, subjects 02–24 minus the flagged exclusions (01, 06, 18, 23). Images flashed at 10 Hz. Training used 19,848 single presentations of 1,654 concepts. The test was 200 held-out concepts, one image each, shown 12 times.

The target is the CLIP ViT-B/32 text embedding of each concept name (MIT licence). The images aren't in the dataset; their THINGS licence is restricted and they're hosted on osf.io, which is blocked here.

Brain features came from 32 non-frontal channels.
- **HAND:** 16 x 50-ms amplitude bins plus band power
- **UBM-small and UBM-base:** frozen, bf16, with each image's onset aligned exactly to a 0.5-s patch boundary inside continuous 8-s windows
- **PERM:** the same network with weights permuted, seed 7

A ridge map to the target was fitted within each subject. Arm and α were chosen on inner validation concepts, and the UBM arm was frozen on half A before either test set was scored. Everything ran on CPU at $0 GPU cost, using the CC BY-NC encoder-only weights for non-commercial research.

## Left out of Drive

The cached embeddings (about 18 GB) and the raw EEG (about 5 GB) are too big for the Drive connector's text-only, ~7 MB limit. `code/RERUN.sh` rebuilds them.
