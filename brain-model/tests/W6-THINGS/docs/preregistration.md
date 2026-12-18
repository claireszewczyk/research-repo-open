# W6 seen-image matching (THINGS-EEG): pre-registration

Written 2026-12-17, before any model was fitted to labels. Its SHA-256 is in `docs/00_hashes.txt`.

## Question

People watched pictures of 1,854 everyday object concepts flash at 10 per second (THINGS-EEG, OpenNeuro ds003825, CC0, Grootswagers et al. 2022). Can a linear map from frozen UBM embeddings of the brain response pick out which concept was on screen? Every test concept is held out of training, so the match is zero-shot. The comparison is the standard linear EEG decoder (HAND). This matches a perceived external picture in de-identified public data. There's no identity, no private content, no diagnosis and no thought-reading.

## What was done before hashing (and what wasn't)

- I listed the S3 bucket and read `participants.tsv`, `dataset_description.json` and every subject's `events.tsv`. None of that is brain data.
- I loaded the sub-02 derivative to check its format: 250 Hz, 64 channels, onsets in `events.tsv` match the EEG markers to 1 ms, and onsets sit on an exact 100-ms grid within each sequence. I ran UBM on 16 windows of it to time the encoder and to check bf16 against fp32.
- I ran a synthetic dry run (planted signal recovered; noise and shuffled null at chance; impulses land exactly on the planned UBM patch boundaries).
- Label-free feature extraction (HAND features and UBM/PERM embeddings for every stimulus) started before hashing. No fit, no label-dependent number and no retrieval score was computed on real data before the hash.

## Data and pre-flight

- ds003825 derivative `derivatives/eeglab/sub-XX_task-rsvp_continuous.set/.fdt` (250 Hz, 63 EEG channels + flat Cz reference).
- Labels: `events.tsv` gives the image file for every presentation. The concept is the folder name in `stim`. 22,248 main images (1,854 concepts x 12 images, each shown once) and 200 test images (one per concept, from 200 concepts, each shown 12 times in separate test sequences). Test images aren't in the main set, but their concepts are, so training drops every main trial of the 200 test concepts (2,400 trials). That leaves 19,848 training trials from 1,654 concepts per subject. The 200 test concepts are never seen in training.
- Subjects: 46 not flagged `exclude=1` (excluded: 01, 06, 18, 23). For compute, the first 20 non-excluded subjects are used, split by rank:
  - Half A (selection + replication 1): 02, 04, 07, 09, 11, 13, 15, 17, 20, 22
  - Half B (replication 2): 03, 05, 08, 10, 12, 14, 16, 19, 21, 24
- The stimulus images are **not** in the dataset. THINGS images carry their own restricted licence and are distributed through osf.io (blocked here), and the Hugging Face copies I found have no licence or are third-party mirrors. So, as the brief allows, the target is the **CLIP text embedding of the concept name** (`openai/clip-vit-base-patch32`, MIT licence; text tower only; prompt "a photo of a {name}", digits and underscores stripped from THINGS ids).
- Second dataset: THINGS-MEG (ds004212, CC0) is reachable on S3 but has 4 MEG subjects. That's too few for a group test and too heavy for this CPU budget. THINGS-EEG2 (Gifford et al.) lives on osf.io (blocked), and HF mirrors of it are third-party. So the replication is **two independent subject halves of ds003825**, as the brief allows.

## Design decisions that differ from the brief (all made before hashing)

1. **No image targets, so no low-level image twin.** Luminance, contrast, colour, spatial-frequency and pixel-PCA targets need the images. They can't be computed, so low-level image confounds are **not ruled out** by this test. That limitation goes in the headline of any positive result. As a weaker substitute I run a nonsense-target twin (below).
2. **Continuous-stream, phase-aligned windows instead of zero-padded epochs.** Padding each 1-s epoch to 8 s would mean 7 s of artificial signal per window (out of distribution for UBM). The processor also needs at least 33 s of continuous signal, and the cost would be about 1.2 M windows. Instead, the whole recording goes through the official processor once. 8-s windows are cut per RSVP sequence, starting at o_0 + 0.1p − 1.0 + 6k s for phase p = 0..4. Stimulus j = p + 5m then begins exactly on a 0.5-s patch boundary, at patch q = 2 + m − 12k (q is between 2 and 13). Its features come from patches q and q+1 (0–1 s after onset). Windows carry real neighbouring signal, exactly as HAND epochs do. PERM goes through identical windows. (About 2,500 windows per subject.)
3. **32 non-frontal channels** (central, centro-parietal/temporal, parietal, occipital; Cz excluded as the flat reference) for UBM and for the primary HAND. This saves compute (UBM cost grows with channel count) and guards against eye artefacts by design. HAND on all 63 channels is a secondary arm.
4. **bf16 autocast** for all encoders, real and PERM alike (token cosine with fp32 ≥ 0.9997 on sub-02).
5. **20 of 46 subjects** (10 per half), for compute.
6. **HANDz and UBMz.** Within one subject, z-scoring features with whole-recording, label-free statistics is an affine transform that the ridge pipeline's own standardisation already does. So HANDz = HAND and UBMz = UBM in the within-subject analyses. They differ only in the cross-subject secondary, where each subject is z-scored on all of their own trials (label-free).
7. **Tuned GBM.** The readout here is a 512-d regression for retrieval, not a classifier. A LightGBM readout on the top 8 target PCs (with ridge in the same 8-PC space for comparison) runs as a secondary only if time allows. It doesn't enter the verdict.

## Brain arms (per stimulus)

- **HAND32** (primary baseline): the standard time-resolved ERP decoder features. Mean amplitude in 16 bins of 50 ms (0–800 ms) on 32 channels, after a 0.1–40 Hz band-pass and resampling to 200 Hz, plus log band power (theta, alpha, beta, 30–45 Hz) per channel over 0–1 s (0.1–100 Hz data). That's 640 features.
- **HAND63**: the same on all 63 recorded channels (secondary).
- **UBM-{small, base}-real** and **UBM-{small, base}-perm** (PERM: every weight tensor permuted within itself, seed 7). Tokens are reduced to 4 regional channel means x 2 patches x D. Three views:
  - `tm` (token mean): channel-weighted mean over the 2 post-onset patches → D
  - `pt` (per-time): channel mean per patch → 2D
  - `reg` (per-time regional): 4 regions x 2 patches → 8D
- **CAT[UBM\*]+HAND32** (UBM+HAND, secondary).
- **HAND32eog** and **UBM-base-real-eog** (kill test): vEOG = (Fp1+Fp2)/2, hEOG = F7−F8 and AF7−AF8 regressed out of the 32 channels over the whole recording before feature extraction.

## Task and readout

- Within subject. Ridge from standardised features to the standardised 512-d CLIP text target. Training uses the 19,848 trials of the 1,654 training concepts.
- α is picked from (n x 10^−3 … n x 10^3, 13 values) by the mean row correlation on an inner validation set: 20% of training concepts, seed 0, concept-grouped. Test data never touches α or arm choice.
- Test: 200 test concepts as candidates.
  - **avg**: predictions averaged over the 12 repeats of each test image (averaging happens only inside the test set).
  - **st**: single trial (2,400 queries).
  - Similarity is Pearson correlation. I report top-1 and top-5 at N = 200 and N = 50 (49 random distractors from the 200, 50 draws, seed 0).
- Chance: top-5 is 0.025 at N = 200 and 0.10 at N = 50.

## UBM arm selection (frozen before test)

On half A only, the arm among the 6 UBM-real arms ({small, base} x {tm, pt, reg}) with the highest mean (over half-A subjects) **inner-validation** concept-averaged top-5 among 200 validation concepts becomes **UBM\***. Ties within 0.002 go to base, then to fewer features. Its PERM twin (same size and view) is **PERM\***. That choice is then frozen and used for both halves' test sets.

## Hypotheses and primary test

Primary metric: **avg_top5_N200**, zero-shot top-5 accuracy, 12-repeat averaged, 200 candidates.

In each half (n = 10 subjects), with one-sided tests:
- **P1** UBM\* > HAND32: paired t-test on per-subject differences. The margin also has to hold: mean Δ ≥ **+0.02** (2 percentage points).
- **P2** UBM\* > PERM\*: paired t-test.
- **P3** UBM\* > the training-label-shuffle null: within each subject, the concept → target mapping is permuted among training concepts and the readout refitted (same α), **200 reps**. Group mean of the null per rep → 200 null group means. p = (1 + #null ≥ observed)/201. The same null runs for HAND32 and PERM\*.
- **P4** UBM\* > chance (0.025): one-sample t-test.

Holm correction over the 8 p-values (4 tests x 2 halves), family-wise α = 0.05.

## Kill tests (applied only to a result that would otherwise pass)

- **K1 PERM matches UBM**: mean (UBM\* − PERM\*) < 0.01 in either half → KILLED.
- **K2 nonsense-target twin** (substitute for the low-level image twin, which can't run): UBM\* and HAND32 refitted with a 64-d character-trigram (spelling-only) embedding of the concept name as target. If UBM\*'s spelling-target top-5 above chance is ≥ half its CLIP top-5 above chance, while HAND32's isn't → KILLED, because the pipeline would be finding structure that can't come from seeing an image. I'll say plainly that a real low-level image twin was not possible.
- **K3 eye movements and blinks**: frontal channels are already excluded. EOG-regression rerun: if the base-view gain (UBM-base\* − HAND32, using UBM\*'s view) shrinks by more than 50% under EOG regression (UBM-base-eog − HAND32eog) → KILLED.
- **K4 a few subjects**: drop the 2 subjects with the largest Δ in each half. If the mean Δ ≤ 0 in either half → KILLED.
- **K5 temporal adjacency**: label each test trial with its stream neighbour (±1 trial, 100 ms apart). If UBM\*'s neighbour-labelled avg top-5 is ≥ its true-label avg top-5 → KILLED (features locked to the wrong stimulus). Single-trial neighbour scores are reported for every arm.

## Verdict rules

- **STRONG**: all 8 Holm-corrected tests pass, the margin holds in both halves, and no kill fires.
- **WEAK**: P2–P4 pass in both halves and P1 passes (Holm and margin) in one half, or P1 passes in both halves without the margin. No kill fires.
- **NULL**: anything else short of a kill. The size and direction of the UBM vs HAND difference will be reported.
- **KILLED**: the result would be STRONG or WEAK, but a kill test fires.
- **BLOCKED**: the data can't be processed.

## Secondary analyses (descriptive, no verdict weight)

- All arms on all metrics (single-trial, N = 50, top-1).
- HAND63 vs HAND32 vs UBM\*.
- UBM+HAND vs HAND32.
- Cross-subject: leave-one-subject-out within each half, training on the other 9 subjects. HANDz vs UBMz (UBM\*'s size, `pt` view if UBM\* is `reg`, for memory) vs PERMz, each z-scored per subject on all of that subject's trials.
- Hubness: how often each candidate appears in the top-5, per arm.
- LightGBM on 8 target PCs vs ridge on 8 target PCs (only if time).

## Power

Per subject, avg_top5_N200 is a proportion over 200 test items. At a true accuracy of about 0.08 its binomial SD is about 0.019 per arm, and the paired difference between correlated arms has an SD of about 0.02. If the SD of Δ across subjects is 0.020–0.025, then with n = 10 the SE of mean Δ is 0.006–0.008. A one-sided t-test at α = 0.05 (before Holm) then has about 0.75–0.9 power for a true Δ = 0.02 in one half, and about 0.55–0.8 for passing in both halves. The test is adequately powered for a 2-point gain and underpowered for a 1-point gain.

## Predictions (written before any fit)

- HAND32 avg_top5_N200 ≈ 0.07 (plausible range 0.04–0.12). HAND63 ≈ 0.08.
- UBM\* ≈ 0.05; PERM\* ≈ 0.04; Δ(UBM\* − HAND32) ≈ −0.02.
- Single-trial top-5 ≈ 0.03 for every arm.
- Neighbour-shifted averaged scores at chance.
- My verdict prediction: NULL 70%, WEAK 20%, STRONG 10%. Lessons v3 say UBM loses where the answer depends on timing within a second and on scalp location, and this task is exactly that. On the other hand, Meta's own work shows deep models do well on image retrieval, though those were trained end to end, not frozen.
