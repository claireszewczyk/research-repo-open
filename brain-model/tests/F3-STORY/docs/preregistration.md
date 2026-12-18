# F3 pre-registration: fMRI story-moment matching across people (label-free retrieval)

Written 2026-12-18 ~03:00 UTC. Hashed into docs/00_hashes.txt (with the analysis code) **before any retrieval metric on real data**. At hashing time, feature extraction (projection + UBM embedding) was running; no similarity, rank or accuracy had been computed on real data. The only real-data look was a pipeline sanity check (auditory-cortex inter-subject correlation, 3 people, on *slumlordreach*, a story not used in any test).

## Question
When many people hear the same story, does a frozen UBM-fMRI embedding of one person's 20-s BOLD window find the *same story moment* in OTHER people's data more often than handcrafted parcel features, with no training at all?

## Data (pre-flight done)
- **Narratives, OpenNeuro ds002345 (CC0)**, raw BOLD from `s3.amazonaws.com/openneuro.org`, plus `openneuro-derivatives.s3.amazonaws.com/fmriprep/ds002345-fmriprep`.
- Pre-flight finding: **no preprocessed BOLD in any space** (fsaverage6, MNI, CIFTI) is on S3. The ds002345 `derivatives/` prefix is empty, and the OpenNeuroDerivatives fMRIPrep run is "minimal" (transforms, surfaces, anatomicals; no resampled BOLD, no confounds) and covers sub-001..sub-200 only.
- Therefore (closest correct path): raw BOLD is projected to the 91,282 fsLR grayordinates using fMRIPrep's own per-volume head-motion affines, BOLD→T1w coregistration, T1w↔MNI152NLin6Asym nonlinear warp (subcortex), and the subject's midthickness + fsLR-registered sphere (cortex). One interpolation (trilinear) from raw. Not applied: susceptibility-distortion correction, slice-timing correction (TR 1.5 s). Geometry validated (cortex points 99% in ribbon; warp: subcortex outside brain 53% → 0.3%).
- Stories (chosen by pre-flight counts of people with BOTH raw BOLD and fMRIPrep transforms, single consistent stimulus):
  - **Story 1 (primary): prettymouth**: 40 people, 676 s story, onset from events.tsv (21 s for 38, 15 and 13.5 s for 2). Both context conditions hear identical audio; condition labels are never read.
  - **Story 2 (replication): merlin**: 36 people, 886 s, onset 33.5 s. **Zero overlap** with story-1 people.
  - **Story 3 (if CPU allows, secondary): pieman** (single-run version, first 40 people by id).
  - Not used: notthefallintact, bronx, black, forgot (no fMRIPrep transforms on S3); milkyway (three different audio versions); merlin/sherlock share people, so sherlock not used.

## Input to UBM
Per run: linear detrend + z-score per grayordinate over the **whole run** (label-free). Window k covers story time τ_k = 20 + 10k … τ_k + 20 s (first 20 s of story dropped; 10-s stride; last window ends by story end). It reads BOLD at scan time onset + τ_k + 5 + j, j = 0..19 (UBM's +5 s offset, 1 Hz, linear interpolation of the TR series). W = 64 windows (prettymouth), 85 (merlin), 39 (pieman). A person whose run does not cover every window is excluded.

## Exclusions (mechanical)
Projection/download failure, run too short, or mean FD over the run > 0.5 mm.

## Arms (no labels anywhere)
All arms use the same windows. Every arm's vectors are **centred per person** (subtract that person's mean vector over all their windows in that story; label-free), then compared by cosine.
- HAND-ts: 379 parcels (Glasser 360 + 19 subcortical) × 20 samples, flattened (7,580-d).
- HAND-ts-PCA: HAND-ts projected on 100 PCs fitted on the OTHER stories' HAND-ts windows.
- HAND-mean: 379 parcel means.
- UBM-small (`load_encoder("small", device="fmri")`), two readouts: **pooled** (mean of valid tokens, 384-d) and **time** (mean over space per 2-s time patch, 10 × 384).
- PERM: same network with every weight tensor shuffled (seed 7), same readouts.
- UBM-base: only if CPU remains after stories 1–2 (secondary; not in the verdict).
- Two setups for every arm: **pairwise** (query vs each other person separately: rank of the correct window among that person's W windows, averaged over all other people) and **ISC-average** (query vs the mean of all other people's normalised vectors at each candidate moment).

## Metrics
Per query window: rank of the correct moment (1 = best) → top-1, top-5, MRR, averaged over windows then over people. ±1-window tolerance (top-1 within ±1) is secondary. Chance top-5 = 5/W.

## Primary test
1. **Selection (frozen):** UBM readout = the one with higher pairwise top-5 on story 1. Used unchanged for story 2 and both setups.
2. **HAND comparator:** the best of the three HAND arms *in that story and setup* (oracle choice, favours HAND).
3. For each story (1, 2) × setup (pairwise, ISC-average): gap = mean over people of (UBM − HAND) top-5. Ceiling rule: if best-HAND top-5 ≥ 0.90 in that cell, the cell uses top-1 instead.
4. A cell **passes** if gap ≥ **+0.03 absolute** (the "or ≥ 10% relative" alternative is not used, because at the expected accuracies it is the stricter of the two only above 0.30 and I fix one bar in advance), **and** Holm-adjusted one-sided bootstrap p < 0.05 (10,000 resamples of people; Holm over the 4 cells), **and** time-shift null p < 0.05 (1,000 reps; each rep circularly shifts every query person's window labels by a random 3..W−3 windows; statistic = UBM − HAND gap).

## Kill tests
- **K1 PERM:** selected UBM readout − PERM same readout, pairwise top-5; fires if gap ≤ 0 or bootstrap p ≥ 0.05 on either story.
- **K2 acoustic twin:** report HAND-ts restricted to the 26 auditory parcels (A1, LBelt, MBelt, PBelt, RI, A4, A5, STSdp, STSda, STSvp, STSva, STGa, TA2; both hemispheres). Then remove those parcels from both sides: UBM input zeroed at their grayordinates and their spatial patches dropped from the readout; HAND arms without them. Fires if UBM-noaud − best HAND-noaud (pairwise top-5) ≤ 0. Run on story 1 (story 2 if CPU allows).
- **K3 motion / global signal:** FD and global-signal time courses (20 samples per window) used as retrieval arms. If either beats its time-shift null (p < 0.05), the primary is re-run on story 1 after regressing FD, its temporal derivative and GS out of every grayordinate (re-embedding); K3 fires if the pairwise gap then falls below +0.03.
- **K4 onset/drift:** drop windows with τ < 30 s or ending within the last 30 s; fires if the pairwise gap falls below +0.015.
- **K5 few people:** fires if the per-person pairwise gap is positive in < 60% of people, or removing any one person (as query and candidate) flips the sign.
- (Story-level: requiring both stories covers "one story drives it".)

## Verdict rule
- **STRONG:** all 4 cells pass, K1 passes on both stories, no kill fires.
- **WEAK:** pairwise cells pass on both stories (or all criteria on story 1 and story 2's pairwise gap ≥ +0.015), K1 passes, no kill fires.
- **KILLED:** STRONG/WEAK by the mechanics but K2, K3, K4 or K5 fires (a boring twin explains the gain; lessons_v4 §10).
- **NULL:** otherwise. **BLOCKED:** data or CPU prevented both stories.

## Secondary (not in the verdict)
±1 tolerance; uncentred cosine; pieman (cross-story generalisation of the gap); few-shot ridge from 10 people's windows to story time (median absolute error, s), tested on the remaining people; UBM-base if CPU allows.

## Power
n = 40 / 36 people. If the per-person SD of the top-5 gap is ~0.06 (typical for 60–85 windows × 35–39 other people), the bootstrap SE is ~0.010, so a true gap of +0.05 is detected with power > 0.9 after Holm, and a true +0.03 with power ~0.5. This test can find a real advantage of the size we care about but will often call a +0.03 effect NULL.

## Predicted numbers (written before looking)
Chance top-5: 0.078 (prettymouth), 0.059 (merlin). Pairwise top-5: HAND-ts ≈ 0.25–0.40, UBM-time ≈ 0.20–0.35, UBM-pooled ≈ 0.12–0.20, PERM ≈ 0.08–0.15. ISC-average top-5: HAND-ts ≈ 0.75–0.95 (ceiling risk), UBM-time ≈ 0.6–0.9. Most likely call: NULL (60%).

## Lessons applied
Labs/batches: all candidates come from one lab and scanner, so a lab fingerprint can't pick the right moment, but per-person fingerprints could matter. Per-person centring is applied to every arm. Timing leakage: features contain brain data only, and story time comes from events.tsv. Normalisation uses whole-run statistics, never anything label-aware.
