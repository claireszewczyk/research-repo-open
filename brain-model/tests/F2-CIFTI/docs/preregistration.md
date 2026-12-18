# Preregistration: F2, P-B's fMRI result replicated in other labs (caveats 3, 4, 5)

Written and SHA-256-hashed (docs/00_hashes.txt) on 2026-12-18 before any decoding and before any task BOLD beyond three header probes. So far I have read the S3 listings, the dataset descriptions, one subject's events per dataset, and the headers and dimensions of three probe CIFTIs. Owner: this session. The sister session "UBM F1" owns caveats 1, 2 and 5 on AOMIC; I don't touch AOMIC data.

## Question

Does frozen UBM's fMRI encoder add task information beyond the best handcrafted fMRI features, including a full 379-parcel time-resolved baseline, in held-out people from labs other than AOMIC, on native fMRIPrep CIFTI input?

## Data (all non-AOMIC, open licence, fMRIPrep derivatives from s3://openneuro-derivatives; events from the openneuro.org bucket)

| ID | Dataset | Lab / site | Licence | Eligible subjects | TR | T1 classes (runs) |
|---|---|---|---|---|---|---|
| D3 | ds000009 "The generality of self-control" | Cohen & Poldrack, UCLA | PDDL 1.0 | 24 | 2 s | balloonanalogrisktask (1), discounting (1), emotionalregulation (2), stopsignal (2) |
| D4 | ds001242 "Arousal ... younger and older adults" | Mather lab, USC | PDDL 1.0 | 49 | 2 s | fearlearning (1), ppalocalizer (1), spatialdetection (5) |
| D5 | ds001748 "LTM retrieval in children and adolescents" | Burianová lab, Univ. of Queensland | CC BY-SA 4.0 (fine for non-commercial research; no data redistributed) | 62 | 3 s | autobio (1), episodic (1), semantic (1) |

Eligible means fMRIPrep `space-fsLR_den-91k_bold.dtseries.nii` and confounds exist for every listed run (and, for D4, ppalocalizer events). Inventory: results/inventory.json. **All eligible subjects are used** (24 / 49 / 62). A subject failing an integrity check (download size ≠ listing size, unreadable file, CIFTI time points ≠ confound rows, window plan impossible) is dropped and logged. There is no replacement pool because all eligible subjects are already used. Group variables (age group, child/adolescent/adult) are never used as targets.

**Pretraining overlap** (checked from universal-brain 0.1.1 `configs/fmri.yaml`; the model card says this checkpoint used "a subset of the pretraining studies"). The fMRI pretraining list includes ds000030 (UCLA CNP), ds000113, ds005237 and 46 OpenNeuro accessions (ds000003, ds000140, ds000158, ds000201, ds002766, ds002843, ...). **D3, D4 and D5 are not in it, and neither are the AOMIC datasets (ds002785, ds002790, ds003097).** UCLA CNP was a suggested candidate. I excluded it because it is in pretraining, and its openneuro.org copy has no derivatives anyway.

Datasets considered and rejected: MSC ds000224 and ds000114 (10 subjects); ds000115 (patient cohort, n-back loads only); ds000002 (17 subjects); IBC ds002685 and ds000030 (no fMRIPrep derivatives on the reachable buckets); Narratives (one task type per subject).

## Input (identical for every arm)

Per run, the native CIFTI 91k matrix (nibabel scaling applied). Linear detrend + z-score per grayordinate over the run (UBM's extractor). Then np.interp to 1 Hz for UBM (TR 2 s: P-B's to_1hz; TR 3 s: the same linear interpolation). +5 s offset: a window "starting" at s reads [s+5, s+25).

**T1 windows (jittered).** 8 windows of 20 s per class per subject. They are assigned round-robin to that class's runs in run order (e.g. emotionalregulation 4 + 4; spatialdetection 2,2,2,1,1). Within a run with n windows, the valid start range is [10, dur − 25] s, of length L. It is cut into n equal segments of width w = L/n, and window i starts at 10 + i·w + U(0, w − 20), so windows don't overlap. If w < 20 the run takes floor(L/20)+1 evenly spaced windows instead, and the shortfall is logged. The RNG is seeded with a hash of (dataset, subject, run name). The rule is the same for every run and ignores labels and data.

**T2 windows (D4 only, within-run).** ppalocalizer blocks of `object`, `place` and `scrambled_object` (~14.5 s blocks, 6 of each per run). One window per block, starting at block onset and lasting **14 s** (reads onset+5 to onset+19). 3 classes; every class is in the same run.

## Arms (features per window)

- **HAND** (P-B): 379 parcels (360 Glasser + 19 subcortical, pinned hcp_utils labels), mean and SD over the window's original-TR samples (758). Plus 20-region (k-means of parcel centroids, seed 0) correlation (190) and tangent-space connectivity (210, Ledoit-Wolf, fit on training windows only).
- **PTS** (new, the strong comparator): the 379-parcel time series in 2-s bins from the 1 Hz signal (379 × 10 = 3,790 for T1; 379 × 7 = 2,653 for T2), flattened. PCA fitted on the training fold only, then the classifier. For LR the PCA size is tuned in the inner loop over {64, 256} together with C. For GBM it is fixed at 64.
- **HAND+PTS**: HAND concatenated with the PTS PCA components.
- **z variants** (HANDz, PTSz, HANDz+PTSz, UBMz, PERMz): every raw feature z-scored per subject over all of that subject's windows (label-free), before any PCA.
- **UBM**: frozen `small` encoder, mean over valid tokens (384). Secondary readout **UBMt**: mean over space per time token (10 × 384; LR only, C = 0.1).
- **PERM**: the same encoder with every parameter tensor's elements permuted (torch.randperm, generator seed 7, `named_parameters()` order), as in P-B.
- **Combinations**: UBM ⊕ B and PERM ⊕ B for whichever baseline family B is best, using that baseline's normalisation (z or raw).
- **Secondary**: UBM-base (D3 first, then D5 if time allows); UBM-small on **resampled** input (D3: cortex from fMRIPrep fsaverage5 → fsLR by P-B's 3-NN inverse-distance method, subcortex from the native CIFTI, so only the cortical format differs), with HAND and PTS recomputed on that input too.

## Classifiers and CV

- **LR**: StandardScaler + multinomial LogisticRegression. C ∈ {0.001, 0.01, 0.1, 1} (× PCA size for PTS) by inner 3-fold GroupKFold.
- **GBM**: HistGradientBoostingClassifier (max_iter 300, early stopping on 10%). learning_rate ∈ {0.05, 0.1} × max_leaf_nodes ∈ {15, 31}, inner 3-fold GroupKFold.
- **Outer**: 6-fold subject-grouped CV (subjects shuffled, seed 0). The same folds for every arm within a dataset.
- Score: balanced accuracy per held-out subject, then averaged.
- **Best-HAND** = argmax over {HAND, HANDz, PTS, PTSz, HAND+PTS, HANDz+PTSz} × {LR, GBM} of mean BA. The primary combination uses that family, normalisation and classifier.

## Primary test (T1, per dataset)

Δ = BA(UBM ⊕ best-HAND) − BA(best-HAND), per held-out subject. A dataset **passes** only if all of these hold:
1. Paired one-sided sign-flip test over subjects (10,000 flips, seed 0) gives **p < 0.05 after Holm correction across the 3 datasets**.
2. **Mean Δ ≥ +0.03** (pre-registered margin).
3. **Shuffled-label null**: labels shuffled across windows within each subject, with the per-fold hyperparameters from the real-label fits held fixed and the label-free fold transforms (tangent, PCA) reused. **1,000 reps** if the primary classifier is LR, 200 if it is GBM (CPU). Need (count(null Δ ≥ observed) + 1)/(reps + 1) < 0.05.
4. **UBM above PERM**: BA(UBM⊕B) − BA(PERM⊕B) > 0, sign-flip p < 0.05.
5. **Ceiling guard**: best-HAND ≥ 0.98 makes the dataset uninformative (it can't pass).

**The P-B result SURVIVES** if ≥ 2 of the 3 datasets pass and no kill test fires in any passing dataset.

**Power.** P-B's per-subject SD of Δ was 0.11–0.12 against a weaker baseline; I assume 0.08–0.12. At one-sided α = 0.0167 (Holm worst case), the power to reach significance for a true Δ = 0.06 is about 0.63–0.94 with n = 24, about 0.91–>0.99 with n = 49, and > 0.96 with n = 62. For a true Δ = 0.03 (the margin), power is low by construction (about 0.2–0.6). Detection is reliable only for gains about twice the margin, in the larger datasets.

## Kill tests (applied to each passing dataset; any one firing → KILLED for that dataset)

- **K1 PERM**: condition 4 fails.
- **K2 Motion**: the FD-only decoder (window mean and max FD; LR and GBM) is reported. (a) Δ vs best-HAND+FD ≤ 0 or p ≥ 0.05 → fires. (b) Gate on windows with mean FD ≤ 0.2 mm (if under 50% of windows survive, the gate is the dataset median of window mean FD): if Δ ≤ 0 or < ½ of the full-data Δ → fires.
- **K3 GS**: GS-only decoder (window mean and SD of fMRIPrep `global_signal`) reported; Δ vs best-HAND+GS ≤ 0 or p ≥ 0.05 → fires.
- **K4 Position**: position-only decoder (window start time, window index in run; *not* run length, which is a label proxy, as in P-B's D1) reported; Δ vs best-HAND+position ≤ 0 or p ≥ 0.05 → fires.
- **K-all**: Δ vs best-HAND+FD+GS+position ≤ 0 or p ≥ 0.05 → fires.
- **K5 Few subjects**: drop the 10% of subjects with the largest Δ; rest mean Δ ≤ 0 → fires.
- **K6 Parcel time-resolved baseline**: Δ6 = BA(UBM ⊕ HAND+PTS) − BA(HAND+PTS), using the better normalisation/classifier of the HAND+PTS family. Δ6 < +0.03 or one-sided p ≥ 0.05 → fires. (This is on top of PTS already being eligible as best-HAND.)
- **K7 Only one dataset**: built into the 2-of-3 rule.

(K2–K5 all use best-HAND's classifier and normalisation on both sides, with nuisance columns added to both, as in P-B's D4.)

## Secondary (reported; Holm within each family across datasets where a p is given)

- **T2 within-run** (D4 ppalocalizer place / object / scrambled): the same arms and best-HAND selection, Δ and PERM comparison, sign-flip p. Ceiling guard 0.98.
- **S1** UBM alone vs best-HAND alone (two-sided).
- **S2 Few labels**: N = 2, 4, 8 training subjects (20 draws per outer fold, seed 0), LR C = 0.1. Arms: HANDz, PTSz (PCA 64), UBMz, UBMz⊕best-z-family, PERMz⊕best-z-family.
- **S3 Native vs resampled input (D3)**: primary Δ, UBM-alone BA and PERM gap under both inputs. Paired sign-flip on per-subject UBM-alone BA (native − resampled), two-sided.
- **S4 Site-ID diagnostic**: decode dataset identity (D3/D4/D5) from UBM, PERM, HAND and PTS features. Subject-grouped 6-fold, LR C = 0.1, balanced over datasets by subsampling to the smallest dataset's windows per class. This is the site-fingerprint score only, not identification of any person.
- **S5 Run-identity diagnostic**: within the same task in the same people, decode run A vs run B (D3: emotionalregulation run-1 vs run-2 and stopsignal run-1 vs run-2; D4: spatialdetection run-01 vs run-05), subjects held out, LR C = 0.1, for HANDz, PTSz, UBMz and PERMz. A run-1-vs-run-2 difference is pure run-level information (time in session, drift, shim). If UBM scores far above HAND/PTS here, a UBM T1 gain may partly reflect run artefacts.
- **S6 Cross-site task transfer**: not possible. D3, D4 and D5 share no task labels. AOMIC is out of lane. Stated, not run.
- **S7 UBM-base** (D3, then D5 if time allows): primary Δ with base in place of small.
- **UBMt** (time tokens) ⊕ best-z-family vs best-z-family (LR, C = 0.1).

## Predictions (written before any result)

- Best-HAND will be a PTS-containing arm in ≥ 2 datasets.
- Best-HAND BA: D3 ≈ 0.85, D4 ≈ 0.85, D5 ≈ 0.50.
- Δ (UBM ⊕ best-HAND − best-HAND): D3 +0.02, D4 +0.02, D5 +0.03. UBM alone ≈ HAND alone or slightly below PTS.
- P(primary SURVIVES) ≈ 0.3. Most likely failure: K6 / PTS absorbs the gain, or Δ is positive but under the +0.03 margin.
- T2: best-HAND ≈ 0.75, Δ ≈ +0.01.
- Native vs resampled: UBM alone slightly better on native (+0.01 to +0.03).
- Site-ID: UBM ≥ HAND, both near 1.0.

## Verdict rules

- **STRONG**: ≥ 2 datasets pass, no kill test fires in any passing dataset. The P-B result SURVIVES.
- **WEAK**: exactly 1 dataset passes with no kill; or ≥ 2 have Δ > 0 and UBM > PERM but miss significance or the margin. The P-B result is NOT confirmed.
- **NULL**: no dataset passes, and the WEAK conditions don't hold.
- **KILLED**: a dataset passes the primary but a kill test fires there, or K6 fires in ≥ 2 datasets (the gain is explained by the parcel time-resolved baseline). The P-B result does NOT survive.
- **BLOCKED**: valid UBM features can't be produced.

## Execution notes

One process per subject; per-subject .npz checkpoints written atomically; raw files deleted after each subject. All code is in code/. Deviations go in docs/deviations.md before looking at any affected result.
