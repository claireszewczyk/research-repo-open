# F3: story-moment matching across people (UBM-fMRI vs handcrafted parcels)

**Verdict: WEAK** (see verdict.md). Plain words: dinner_version.md. Full numbers: docs/results.md.

The question is whether, with no training, a 20-s fMRI window from one person find the same story moment among other people's windows, and whether frozen UBM-fMRI embeddings do this better than handcrafted parcel features.
- Data: Narratives (ds002345). prettymouth (40 people) is the primary story and merlin (36) is the replication.
- Narratives was **not** in UBM's pretraining (docs/pretraining_overlap.md).

## Headline
- **Pairwise (one person against one other):** UBM wins on both stories. Top-5 gap +0.126 and +0.103, every person positive. It survives shuffled weights, auditory removal, motion/global-signal regression, edge trimming and leave-one-out.
- **ISC-average (one person against everyone else's mean):** UBM does not win (−0.014, −0.019).
- **Exploratory stronger twin:** parcels weighted by inter-subject correlation from the other story close most of the pairwise gap on story 1 and win the ISC-average setup clearly. UBM mainly denoises and weights areas. It doesn't add story content.
- **Pieman (secondary, after the verdict):** pairwise +0.230 and ISC-average +0.081 against plain HAND. Against the weighted twin the pairwise lead holds (+0.15 to +0.18) and the ISC-average win disappears (−0.006 to +0.010). The verdict stays WEAK.

## Files
- verdict.md, dinner_version.md
- docs/preregistration.md and docs/premortem.md, both hashed before any real retrieval in docs/00_hashes.txt (2026-12-18 02:47Z); docs/deviations.md (D1 to D5); docs/results.md; docs/pretraining_overlap.md
- results/:
  - results.json is the pre-registered verdict run.
  - k3_regressed.json is the K3 motion/global-signal re-check.
  - explore_weighted.json is the exploratory weighted-HAND twin.
  - results_with_pieman.json is the 3-story secondary run, and explore_weighted_pieman.json is the weighted twin on pieman. results_verdict_2story.json is a copy of results.json.
  - interim_story1.json is an early story-1 look, superseded.
  - Plus the extraction/embedding logs and sphere hashes.
- code/: rerun.sh is the one-command rerun. Also proj.py, extract.py, embed.py, analysis.py, embed_k3.py, analysis_k3.py, explore_weighted.py, explore_weighted_pieman.py, static.py, list_s3.py, make_synthetic.py, validate_proj.py.

**Left out of Drive** (the Drive connector takes text up to ~7 MB only): the cached grayordinate time series and features (cache/, several GB of .npz), and the UBM weights. rerun.sh rebuilds everything from public S3 in about 8 hours on a 4-CPU machine.

## Another round? Yes, a narrow one
The win is real but small, and a better simple baseline explains much of it. Another round is worth it only if it attacks that explanation head-on.

## Next 3 tests (pre-register each first)
1. **F3b, a fair twin on fresh stories.** Make ISC-weighted HAND (weights from other stories) the pre-registered comparator, and test on Narratives stories not used here. Pieman is now used up. Slumlordreach has transforms. Check which other stories do before pre-registering. Pass only if UBM still beats it pairwise by ≥ +0.03 on both new stories.
2. **F3c, the official preprocessing.** Repeat on a dataset that ships native 91k CIFTI (e.g. ds003521, or Narratives people whose full fMRIPrep CIFTI exists). This checks whether UBM's edge comes from cleaning up my home-made, noisier projection.
3. **F3d, UBM as a denoiser, tested directly.** Compare UBM against standard per-person denoisers (PCA/ICA cleanup, or shared-response modelling fitted on other stories) in the same pairwise task. If a cheap denoiser matches UBM, the "denoiser" reading is confirmed and the direction is closed.

## By-hand list for the project owner
Nothing is needed. All data came from public S3 without registration, and no host was blocked.

## Rules followed
- Public, de-identified data only.
- Retrieval targets are story moments only; there is no person matching or fingerprinting.
- Encoder-only CC BY-NC weights on CPU, $0 GPU.
- Nothing was posted, and nothing was pushed to GitHub.
