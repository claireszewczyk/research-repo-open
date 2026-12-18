# Preregistration: P-B fMRI side

Question: does frozen UBM's fMRI encoder decode task state from BOLD in held-out subjects better than, or in addition to, standard fMRI features?

Written and hashed (SHA-256 in docs/00_hashes.txt) before any task BOLD or events were downloaded. So far only S3 file listings, dataset_description.json, participants.tsv and the sub-0001 events of each task (to check the designs) have been read. No decoding has been run on any data.

## Data

- **D1 = ds002790 (AOMIC-PIOP2)**, CC0. 4 classes, each one run per subject, all `acq-seq`, TR = 2 s: `restingstate`, `workingmemory`, `stopsignal`, `emomatching`.
- **D2 = ds002785 (AOMIC-PIOP1)**, CC0. 4 classes, all `acq-seq`, TR = 2 s: `anticipation`, `emomatching`, `gstroop`, `workingmemory`. PIOP1's `restingstate` and `faces` are `acq-mb3` (TR 0.75 s) and are excluded, so that acquisition can't carry the label.
- Subjects: the first **36** subjects (sorted by id) per dataset among those with all 4 runs' fMRIPrep files (fsaverage5 L/R GIFTI, MNI152NLin2009cAsym preproc BOLD, confounds TSV) and events. A subject failing an integrity check (size differs from the listing, unreadable, TR count ≠ GIFTI time points ≠ volume time points, or events past the end of the run) is replaced by the next eligible subject, and the replacement is logged. No other exclusions.
- Files used: fMRIPrep derivatives inside the openneuro.org S3 bucket only.

## Input and preprocessing (identical for HAND, UBM and PERM)

Per run: cortex fsaverage5 → fsLR 32k (3-nearest-neighbour inverse-distance weighting on the fsaverage sphere), keeping the 91k CIFTI cortical vertices. Subcortex: MNI volume sampled at the 91k template's 31,870 subcortical voxel coordinates. Then linear detrend and z-score per grayordinate over the run (as UBM's extractor does).

**Windows**: non-overlapping, 20 s long, the k-th starting at 10 + 20k s after run start, read with UBM's +5 s offset (data from 15 + 20k to 35 + 20k s). Windows must end inside the run. At most **8 windows per run** (the first 8). The label is the run's task.

## Arms (features per window)

- **HAND**: for each of 379 parcels (360 Glasser areas from the pinned hcp_utils 91k labels + 19 CIFTI subcortical structures), the mean and the SD over the window's TRs (original TR, no interpolation) → 758. Plus connectivity among 20 regions (k-means, k = 20, seed 0, on the 379 parcel centroids): correlation (upper triangle, 190) and tangent-space (nilearn ConnectivityMeasure "tangent", Ledoit-Wolf, fit on training windows only, 210).
- **HANDz**: HAND with every feature z-scored per subject over all that subject's windows (label-free).
- **UBM**: frozen `small` fMRI encoder (eval, no gradients) on the window's 1 Hz 91k matrix (20 samples). Readout **pooled** = mean over all valid tokens (384). Secondary readout **time** = mean over spatial patches for each of the 10 time tokens, flattened (3,840; logistic only).
- **UBMz**: UBM pooled, z-scored per subject (label-free).
- **PERM**: the same encoder with every parameter tensor's elements permuted (torch.randperm, generator seed 7, applied to tensors in `named_parameters()` order). Same input, same readouts. PERMz likewise.
- **UBM+HAND**, **PERM+HAND**: concatenation. Normalisation follows the best HAND variant: if HANDz is the best HAND, the combinations are UBMz⊕HANDz and PERMz⊕HANDz; otherwise UBM⊕HAND and PERM⊕HAND.

## Classifiers and cross-validation

- **LR**: StandardScaler + multinomial LogisticRegression; C ∈ {0.001, 0.01, 0.1, 1} chosen by inner 3-fold GroupKFold on training subjects.
- **GBM**: HistGradientBoostingClassifier (max_iter 300, early stopping on 10% of training windows); learning_rate ∈ {0.05, 0.1} × max_leaf_nodes ∈ {15, 31} chosen by inner 3-fold GroupKFold.
- **Outer**: 6-fold GroupKFold by subject (6 test subjects per fold), subjects shuffled with seed 0. Same folds for every arm.
- Score: multi-class **balanced accuracy per held-out subject**, then averaged over subjects.
- **Best HAND** = whichever of {HAND, HANDz} × {LR, GBM} has the highest mean balanced accuracy in that dataset. The primary uses that classifier and normalisation for UBM+HAND and PERM+HAND as well.

## Primary test (per dataset; both datasets must pass)

Δ = BA(UBM+HAND) − BA(best HAND), per held-out subject. A dataset **passes** only if all of these hold:
1. One-sided paired **sign-flip permutation test** over subjects (10,000 flips, seed 0) gives p < 0.05 **after Holm correction across the 2 datasets**.
2. **Shuffled-label null**: 200 reps, each shuffling labels across windows within each subject (seed = rep), recomputing Δ with the same pipeline (classifier hyperparameters fixed to those chosen on real labels, to make 200 reps affordable). Need (count(null Δ ≥ observed Δ) + 1)/201 < 0.05.
3. **UBM above PERM**: mean BA(UBM+HAND) − BA(PERM+HAND) > 0 with one-sided sign-flip p < 0.05.
4. **Ceiling guard**: if best HAND ≥ 0.98, that dataset is "uninformative" and can't pass.

## Kill tests (applied to any dataset that passes; any one fires → KILLED)

- **K1 PERM**: condition 3 fails, i.e. PERM+HAND matches or beats UBM+HAND.
- **K2 Motion**: (a) FD-only decoder (window mean and max FD) is reported. (b) Gate: rerun the primary on windows with mean FD ≤ 0.2 mm only. If Δ ≤ 0 there, or it drops to less than half its full-data value, K2 fires. (c) HAND+FD as the baseline: if Δ vs HAND+FD ≤ 0 or one-sided sign-flip p ≥ 0.05, K2 fires.
- **K3 Global signal**: GS-only decoder (window mean and SD of fMRIPrep `global_signal`) reported. Δ vs HAND+GS must stay > 0 with p < 0.05.
- **K4 Position**: position-only decoder (window index, start time, run length) reported. Δ vs HAND+position must stay > 0 with p < 0.05.
- **K-all**: Δ vs HAND+FD+GS+position must stay > 0 with p < 0.05.
- **K5 Few subjects**: drop the 10% of subjects (4 of 36) with the largest Δ. If the mean Δ of the rest is ≤ 0, K5 fires. The fraction of subjects with Δ > 0 is also reported.

## Secondary tests (reported, not part of the verdict call unless stated)

- **S1** UBM alone vs best HAND alone (best of z/raw × LR/GBM for each), two-sided sign-flip.
- **S2** Few labelled subjects: train on N = 2, 4, 8 randomly drawn training subjects (20 draws per outer fold, seed 0), test on that fold's held-out subjects. Arms: HANDz, UBMz, UBMz+HANDz, PERMz+HANDz; LR with C = 0.1 fixed.
- **S3** Cross-dataset transfer on the shared classes `workingmemory` vs `emomatching` (binary): train on all D1 subjects, test on D2, and the reverse. Same arms as S2, LR with C = 0.1. Also reported: how well each feature set tells D1 from D2 on these shared windows (dataset fingerprint, 6-fold grouped CV, LR). Rest vs any task can't be transferred because PIOP1's rest is mb3 (excluded).
- **S4** Within-run blocks, no run confound: emomatching `emotion` vs `control` blocks (contiguous same-type trials form a block). One 20-s window per block from block onset (+5 s offset). Binary, same arms and classifiers, held-out subjects, sign-flip test for UBM+HAND vs best HAND.
- UBM **time** readout: UBM-time+HANDz vs HANDz (LR).

## Verdict rules

- **STRONG**: both datasets pass the primary and no kill test fires.
- **WEAK**: exactly one dataset passes with no kill test firing; or both have Δ > 0 point estimates but fail the significance conditions, with UBM > PERM in both.
- **NULL**: neither dataset passes and the WEAK conditions don't hold.
- **KILLED**: a dataset passes the primary but a kill test fires (stated even if the other dataset is NULL).
- **BLOCKED**: the pipeline can't produce valid UBM features (not the case: Step 0 succeeded).

## Encoder size

**small** rather than base: base costs about 2.4× the CPU time (5.8 vs 2.4 s per 30-s window). For ~2 × 36 subjects × ~40 windows × 2 (UBM + PERM) that is about 4 h vs about 2 h of encoding. lessons_v3 rates base as a "real but small" improvement. Fixed now, not changed after results.

## Power note

With 36 subjects, a one-sided paired test at α = 0.025 (Holm worst case) has about 80% power for a mean Δ of 0.02 if the per-subject SD of Δ is about 0.04, and about 45% if it's 0.06. A NULL here doesn't rule out a gain below about 0.02–0.03.
