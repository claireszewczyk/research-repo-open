# X1 EEG-to-fMRI: skeptic, boring twins, premortem

Written 2026-12-18, before any model was fit.

## 1. What a skeptical EEG-fMRI reviewer would insist on (and how each is folded in)

| Reviewer demand | Folded in as |
|---|---|
| EEG cleaning must be standard and documented; residual gradient/BCG artifact correlates with motion and pulsatility, which also drive BOLD | Primary dataset uses the lab's own corrected EEG (Rennes, BrainVision AAS + BCG). Replication uses my own standard AAS (21-volume sliding template on scanner-synced volume triggers) + BCG AAS (21-beat template on ECG R-peaks). Kill tests: cardiac-only predictor, gradient-residual predictor, motion/FD prediction, GS-regressed targets. |
| BOLD must be properly preprocessed and motion-cleaned | fMRIPrep derivatives (fsLR-91k CIFTI, confounds) from the OpenNeuro derivatives bucket. 24 motion parameters + cosine high-pass + linear trend regressed per run; stricter cleaning (aCompCor + FD spikes) as a sensitivity check. |
| Timing must be right (EEG-fMRI alignment, HRF lag) | Volume triggers (R128) give EEG time of each volume. A fixed alignment rule from marker metadata only (no outcome look). Lagged FIR (4 lags) lets the model learn the lag; canonical HRF version as secondary. |
| Hold out people, not time points (autocorrelation leaks) | 5-fold leave-people-out, alpha by inner leave-people-out CV. Within-person is secondary only. |
| Task designs make EEG and BOLD co-vary trivially | Rennes is block-design motor imagery. Kill/sensitivity: add HRF-convolved task-block regressors to both models. |
| Arousal/vigilance is the single biggest EEG-BOLD link (alpha-thalamus, global signal) | Single slow vigilance factor (posterior alpha / frontocentral theta ratio) as its own model; UBM gain re-tested on top of it; UBM-PC1 test. |
| Eye movements / muscle | Frontal + temporal channels removed from HAND and UBM (UBM re-embedded on the reduced montage). |
| A strong baseline, not a straw man | HAND = 5 bands × per-channel log absolute AND log relative power, with the same lags, PCA and ridge as UBM. Baseline for the primary test is the better (on held-out data) of HAND (log powers) and HANDz (run-z-scored), which favours HAND. |
| A random-weights control | PERM = same architecture, weights permuted within each tensor (seed 7). |
| Time-locking, not generic fit | Circular-shift null (shift > 60 s, 1,000 reps). |

## 2. Boring twins (ways to get a "UBM beats HAND" result without rich EEG structure) and how each is ruled out

1. **Bigger feature set wins by capacity.** UBM has 2,304 raw dims vs 630 for HAND. Ruled out: every family is reduced to the same 128 PCs (fit on training people) before lagging; PERM has identical dimensionality.
2. **Global/arousal signal only.** UBM tracks a single slow vigilance axis better than band powers. Check: GS as a separate target, GS-regressed network targets, VIG model, UBM-PC1 model.
3. **Residual BCG / pulse artifact.** UBM picks up residual pulse artifact which tracks cardiac-driven BOLD. Check: CARD (heart rate, RR variability) added to both models; prediction of GS.
4. **Residual gradient artifact or motion.** Head motion modulates residual gradient artifact; motion also drives BOLD artifacts. Check: GRAD predictor (power at slice frequency harmonics) added to both models; UBM vs HAND at predicting FD; stricter motion cleaning of targets.
5. **Eye/muscle.** Check: no-frontal/temporal montage for both.
6. **Task state decoding.** In Rennes, UBM may just decode rest vs motor-imagery blocks. Check: task-block regressors added to both.
7. **Cohort/scanner fingerprinting.** Rennes pools two cohorts (same lab). Per-run z-scoring of features and targets and within-run correlation remove offsets; folds are stratified by cohort; Penn State is a separate dataset analysed on its own.
8. **A few people.** Check: leave-top-3 out, share of people with Δ > 0.
9. **Alignment luck.** Alignment rule fixed from marker metadata before fits; the same alignment is used by all models, so it can't favour one.
10. **One modelling choice.** Report linear ridge only; secondary HRF-convolved version and no-PCA HAND variant; say plainly if the gain depends on one of them.

## 3. Premortem: "It's six months later and X1 turned out to be wrong. Why?"

- (Most likely) UBM's gain was vigilance: UBM embeddings encode drowsiness more cleanly than a 5-band summary, and drowsiness drives global/thalamic/visual BOLD. -> K4 + GS checks.
- My own BCG correction in Penn State left pulse artifact that UBM read. -> K2 cardiac.
- The Rennes alignment was off by a volume in some runs. This hurts all models equally and lowers power, but can't create a UBM-specific gain. Sanity check: task-block fit vs shift (reported).
- The baseline was weak because of PCA to 128 dims. -> Secondary HAND without PCA (full 630 dims).
- PERM did nearly as well (architecture prior, not learned weights). -> K1.
- Results driven by Penn State sleep runs only. -> Report rest vs sleep runs separately (secondary).

## 4. Kill tests (thresholds are in the preregistration)

K1 PERM matching UBM. K2 artifact (cardiac, gradient residual, motion/FD, global). K3 eye/muscle (no frontal/temporal). K4 single slow vigilance factor. K5 a few people. K6 task-block (Rennes).
