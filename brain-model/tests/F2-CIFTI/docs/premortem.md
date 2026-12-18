# F2: skeptic's demands, boring twins, premortem

Written 2026-12-18, before any task BOLD was decoded. Up to this point, the only data read are S3 listings, dataset_description/README/participants files, one subject's events per dataset, and the headers of three probe CIFTI files and two confound files, used to check the TR and duration. Probe files are in cache/raw/probe and are not used for any analysis.

## 1. What a skeptical fMRI-decoding reviewer would insist on (and where it is folded in)

1. **A real MVPA baseline, not summary statistics.** Task decoding from 20 s of BOLD is usually done with the parcel-by-time pattern itself. So the comparator has to include a **full parcel time-resolved baseline**: all 379 parcels × 10 two-second bins, PCA fitted on training folds, then logistic regression or GBM. Its per-subject z-scored version counts too, as do HAND+PTS concatenations. "Best HAND" is the best of all of these. → Primary test.
2. **Other labs, scanners and preprocessing.** → Three non-AOMIC datasets from three labs and three countries, preprocessed by OpenNeuroDerivatives' fMRIPrep rather than by AOMIC.
3. **The input UBM was trained on.** → Native fMRIPrep fsLR-91k CIFTI (MNI152NLin6Asym subcortex), the format named in UBM's release config. One dataset is also run on P-B-style resampled fsaverage5 input to see whether the format matters.
4. **Subject-held-out CV, with identical folds across arms.** Tuning happens only on training subjects (nested).
5. **Same input for every arm.** HAND, PTS, UBM and PERM all read the same cleaned grayordinate matrix (detrend + z per run).
6. **PERM for every UBM arm**, with matched width.
7. **Nulls that are not stuck at the floor**: 1,000 shuffled-label reps where the primary classifier is logistic regression.
8. **Window position can't carry the label.** Window starts are randomly jittered inside each run by a label-free rule. A position-only decoder is reported, and position is added to the baseline as a kill test.
9. **Run-level confounds.** Each task is still its own run (it has to be, for task identity). So I add (a) a within-run condition test (T2) and (b) a same-task, different-run diagnostic: can each feature set tell run 1 from run 2 of the same task, which is pure run-level information?
10. **Pretraining overlap disclosed.** Was any dataset in UBM's fMRI pretraining set? Checked from the package config (see the preregistration).
11. **Report both classifiers.** Logistic regression and a tuned GBM are both reported. The primary uses whichever wins for the baseline, so UBM can't win by classifier choice alone.

## 2. Boring twins (the dullest explanation of a UBM+HAND gain) and how each is ruled out

| Twin | Why it could fake a gain | How it is ruled out |
|---|---|---|
| **Weak baseline**: UBM simply reads the time course that HAND threw away | P-B's HAND had means/SDs/connectivity and, at most, 20-region time series | The full 379-parcel × 10-bin PTS baseline (PCA + LR/GBM) is inside best-HAND; kill test K6 requires UBM to add to HAND+PTS |
| Event timing locked to run start | Evoked responses at fixed run positions give each task a time-course fingerprint | Window starts are jittered randomly per run; position-only decoder; HAND+position baseline. PTS also reads the time course directly |
| Head motion differs by task | Motion has spatial signatures that a nonlinear encoder could pick up | FD-only decoder; HAND+FD baseline; low-FD gate |
| Global signal / arousal | Task-locked global amplitude | GS-only decoder; HAND+GS baseline |
| Run identity (shim, drift, slice timing) carries the label | Each class is its own run | T2 within-run test (ds001242 place / object / scrambled blocks); same-task run-1-vs-run-2 diagnostic comparing UBM, HAND and PERM |
| Lab / scanner fingerprint | UBM fingerprints recording batches (EEG lesson) | Every dataset is analysed separately, with subjects held out. Site-ID decoding (UBM vs HAND vs PERM) across the three datasets is reported as a diagnostic, not as a target |
| Feature width | 384 extra dimensions change regularisation | PERM+HAND has identical width |
| Classifier flip | UBM helps under LR but not GBM (or the reverse) | Both are reported. The primary uses the classifier that is best for the baseline; the combination with the other classifier is reported too |
| Label leakage via normalisation | Class-aware scaling | All normalisation is per run (signal) or per subject over all windows (features), never label-aware |
| Group differences (age, ADHD-free cohorts) | Older vs younger adults (ds001242), children vs adults (ds001748) | Never used as targets; subjects are held out whole, and every subject has every class |
| Few subjects drive it | Heavy tail | Drop the 10% of subjects with the largest gain; report the fraction of subjects improved |

## 3. Premortem: if F2 fails or misleads, the most likely reasons

1. **PTS absorbs the gain** (my single most likely outcome). P-B's own K6 used only 20 regions. A 379-parcel time-resolved PCA+LR may already read what UBM reads. That would be a kill of the "UBM adds information" claim, and I will headline it if it happens.
2. **Ceiling.** Distinct tasks (BART vs stop-signal vs discounting vs emotion regulation) may be near-perfectly decodable from parcel patterns, leaving no room. Ceiling guard: best-HAND ≥ 0.98 makes that dataset uninformative. ds001748 (three memory-retrieval instructions with identical timing) was chosen to be hard.
3. **Run artefacts help UBM more than HAND.** If UBM's gain sits on run identity, T2 shows no gain and the run-1-vs-run-2 diagnostic favours UBM. I'll report this plainly.
4. **int16 quantisation in the openneuro-derivatives CIFTIs.** It affects all arms equally. Scaling is applied by nibabel.
5. **Power.** ds000009 has only 24 subjects. If the true Δ is +0.03, power there is low. Mitigated by the 2-of-3 rule, with two larger datasets (49 and 62 subjects).
6. **TR = 3 s in ds001748.** It is interpolated to 1 Hz for UBM (as UBM's extractor does). HAND uses the original TRs (7 per window), and PTS uses 2-s bins from the 1 Hz series. If UBM struggles there, that is informative, not a bug.
7. **Container restarts / disk.** Per-subject checkpoint .npz, atomic writes, raw files deleted after each subject, and a fresh process per subject.
8. **Pretraining overlap.** None of the three datasets is in the release config's fMRI pretraining list (ds000030, which is in it, was deliberately not used), so this can't explain a gain.

## 4. Kill tests (thresholds in the preregistration)

K1 PERM matches UBM · K2 motion (FD decoder, FD gate, HAND+FD) · K3 global signal · K4 window position · K-all · K5 a few subjects drive it · **K6 the full parcel time-resolved baseline explains the gain** · K7 the gain appears in only one dataset (built into the 2-of-3 rule).
