# Skeptic's demands, boring twins, premortem (written before any labelled analysis)

## What a skeptic will demand
1. **A strong MEG baseline**, not a straw man: per-channel evoked amplitudes in the M100/M170/P300-type windows, band power per sensor region, and a Riemannian tangent-space covariance model with an evoked prototype (the standard strong MEG decoder). Both a regularised linear model and a tuned GBM.
2. **Per-subject normalisation on the baseline** (HANDz), computed label-free. Lessons_v3 §5b showed this alone beat UBM several times.
3. **Hold out subjects**, and score within-subject discrimination (mean per-subject AUC) so subject offsets can't inflate scores.
4. **PERM control** under identical preprocessing and readout.
5. **No label leakage** through normalisation (z-scoring uses all of a subject's selected trials, never label-balanced subsets chosen by label at test time; selection is balanced by design for all arms equally).
6. **Artefact control:** eye blinks and saccades (EOG), cardiac activity (ECG), head position.
7. **Run fingerprints:** a gain that only appears when train and test runs share session state.
8. **Not a few subjects:** count the subjects where the gain is positive, and drop the top 3.
9. **Pretraining overlap disclosed:** both datasets were in UBM's self-supervised MEG pretraining set (see 01_api_notes.md).

## Boring twins (the dull explanation that would produce a "UBM adds" result)
| twin | how it would fake a gain | how it's ruled out |
|---|---|---|
| Evoked amplitude in one window that HAND discretised badly | UBM tokens average 0.5 s, so a smooth M170 shift is easy for UBM | HAND already has 5 windows × 306 ch + time-resolved check S2 |
| Broadband power / SNR differences between classes | scrambled faces and outlier shapes differ in low-level luminance/contrast | HAND has band power per region; S1 compares |
| Eye movements (EOG) | faces vs scrambled can drive different saccades/blinks; outliers may cause blinks | K3: EOG/ECG-only AUC; residualise both feature sets on EOG/ECG |
| Cardiac field | ECG phase locked by chance | K3 |
| Head position | sensor coordinates feed UBM directly | K2: labels are interleaved within runs, so run-constant head position can't carry the label; add head-position covariates to HAND anyway; report class balance per run |
| Run/session fingerprint | if classes were unbalanced per run, run identity carries label (ds004330 rejected for exactly this) | per-run class balance; K5 hold out runs |
| Normalisation asymmetry | UBM's RobustScaler normalises per recording while raw HAND doesn't | HANDz arm; best-of HAND/HANDz is the comparator |
| Wider feature set at fixed sample size | more dims = more fitting (or more overfitting) | PERM+HAND has the same width as UBM+HAND |

## Premortem: "the test came out positive and it was wrong because…"
- …the gain came from the EOG: faces evoke saccade patterns. **Kill K3.**
- …the gain came from 2 subjects with noisy HAND features. **Kill K4.**
- …PERM+HAND gained the same, so width (not pretraining) helped. **Kill K1.**
- …HAND was tuned less than UBM+HAND. Both get the same classifier family and inner-CV grid; the comparator is the best HAND configuration.
- …UBM has seen these exact recordings in pretraining. This can't be killed here, only disclosed. A positive would need a dataset outside the pretraining list to confirm.
- …the per-subject AUC was dominated by subjects with few trials. All subjects contribute ~300 balanced trials.

## Premortem: "the test came out null and it was wrong because…"
- …1.5 s epochs (3 time tokens) are far shorter than the 8 s pretraining windows, so UBM works out of distribution. Disclosed. The window is forced by the trial rate (1 s SOA in ds006012).
- …token mean throws away the spatial pattern. The per-time-token readout is a secondary arm. A spatial-token readout was not pre-registered.
- …underpowered. The power note in the preregistration gives a detectable effect of about +0.015 AUC per dataset.
