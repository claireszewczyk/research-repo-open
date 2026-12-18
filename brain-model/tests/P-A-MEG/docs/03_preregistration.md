# P-A MEG side: preregistration (frozen before any labelled analysis)

**Question.** Does the frozen UBM MEG encoder add to strong handcrafted MEG features on standard stimulus-category MEG decoding, holding out subjects within a dataset?

## Datasets (OpenNeuro S3, CC0, pre-flighted 2026-12-17)
| id | task / contrast | subjects | runs used | system | class layout |
|---|---|---|---|---|---|
| D1 ds000117 (Wakeman & Henson) | faces (Famous + Unfamiliar, all Ini/Imm/Del repeats) vs scrambled faces | sub-01..16 | run-01..03 of 6 | Elekta 306 | interleaved within every run |
| D2 ds006012 (Sablé-Meyer et al.) | geometric-shape oddball: outlier vs reference | sub-01..20 | run-01..04 of 8 | Elekta 306 | interleaved within every run (~13% outliers) |

Rejected in pre-flight: ds004215 (MEG files absent on S3, only channels.tsv), ds004330 (each run contains a single class, so run identity equals the label), ds002712 (trigger codes inconsistent across subjects and runs, e.g. sub-02 has only codes 56 and 60).
Both chosen datasets appear in UBM's self-supervised MEG pretraining list. This is disclosed, not avoidable: nearly every OpenNeuro MEG set is on the list.

**Trial selection** (code/plan.py, seed 0, labels used only to balance): per subject, up to 150 trials per class drawn at random from the runs used, with equal numbers per class. Trials whose window falls outside the file are dropped.

## Epochs and windows
- Epoch [-0.5, +1.0) s around stimulus onset (onset from events.tsv): 1.5 s, which is exactly 3 UBM time tokens (T0 = [-0.5, 0), T1 = [0, 0.5), T2 = [0.5, 1.0)).
- HAND pipeline (independent MNE path): MEG + EOG + ECG, FIR 0.1–40 Hz, resample to 200 Hz, baseline −0.2–0 s for evoked features.

## Arms
- **HAND** = H1 + H2 + H3.
  - H1, evoked: mean amplitude per channel (306) in 50–120, 120–200, 200–300, 300–500 and 500–800 ms (1530 features).
  - H2, band power: log multitaper power in theta (4–8), alpha (8–13), beta (13–30) and gamma (30–40) Hz, averaged within 8 Vectorview regions × {mag, grad}, post-stimulus 0–0.8 s and post-minus-pre log ratio (128).
  - H3, Riemannian: 24 magnetometers (fixed k-means spread), band-passed 1–30 Hz, 0–0.8 s, super-trial with the subject's label-free mean evoked as prototype, giving a 48×48 OAS covariance. This is recentred per subject on its Riemannian mean (label-free) and mapped to tangent space at the identity (1176 features).
- **HANDz**: HAND z-scored per subject over all of that subject's selected trials (label-free).
- **UBM**: base encoder, frozen, MEG processor defaults. Token mean over channels × time (768), z-scored per subject. Secondary readout UBMtime: mean over channels per time token (3 × 768).
- **PERM**: the same base network with every parameter tensor's entries permuted (torch.randperm, generator seed 7, applied in named_parameters order). Same processor and readouts.
- **UBM+HAND\*** and **PERM+HAND\***: concatenation, where HAND\* is the HAND variant chosen below.
- Secondary arms: RIEM (H3 alone), UBMtime, PERMtime, UBMtime+HAND\*.

## Classifiers (every arm gets both)
- **LR**: StandardScaler, then L2 LogisticRegression. C in {1e-4, 1e-3, 1e-2, 1e-1}, chosen by inner GroupKFold(3) over subjects on AUC.
- **GBM**: HistGradientBoostingClassifier (max_iter 300, early stopping on 15%, patience 20, l2 1.0, max_features 0.3). Grid: learning_rate in {0.05, 0.1} × max_leaf_nodes in {15, 31}, chosen by inner GroupKFold(2) over subjects.
- **Outer CV**: GroupKFold(8) over subjects. **Metric**: mean over test subjects of the within-subject AUC. Pooled AUC is reported too.
- **HAND\*** is the HAND or HANDz variant × LR or GBM combination with the highest mean per-subject AUC for HAND alone. This selection favours the baseline. UBM+HAND\* uses the same normalisation and classifier.

## Primary test (per dataset)
Δ = mean over subjects of [AUC(UBM+HAND\*) − AUC(HAND\*)].
- p1: one-sided sign-flip permutation over subjects (10,000 flips). **Holm** correction over the 2 datasets, α = 0.05.
- Shuffled-label null: 200 reps, labels permuted within subject, hyperparameters fixed to the ones chosen per fold in the observed run, null distribution of Δ. p_null = (1 + #{Δnull ≥ Δobs}) / 201.
- **A dataset passes** if all of these hold: Holm-adjusted p1 < 0.05; Δ ≥ +0.010; p_null < 0.05; UBM alone > PERM alone (sign-flip p < 0.05); and Δ(UBM+HAND\*) > Δ(PERM+HAND\*).

**Verdict rule**
- **STRONG**: both datasets pass and no kill test fires.
- **WEAK**: one dataset passes (kills survive), or both have Δ > 0 with unadjusted p1 < 0.05 but miss another criterion.
- **NULL**: otherwise.
- **KILLED**: a pass is removed by a kill test.

## Kill tests
- **K1 PERM**: PERM alone ≥ UBM alone, or PERM+HAND gains as much as UBM+HAND.
- **K2 head position**: per-run class balance (labels interleaved). Add 6 dev_head_t covariates (translation plus rotation angles) to HAND and recompute Δ. Report how well time-in-run predicts the label (AUC).
- **K3 EOG/ECG**: per-trial EOG (2 ch: mean |x| and peak-to-peak in 5 windows) and ECG (peak-to-peak and log power) features. Report the EOG/ECG-only AUC. Residualise HAND and UBM features on them per subject (OLS, label-free) and recompute Δ. Fires if Δ drops below half its value.
- **K4 few subjects**: number of subjects with Δ_s > 0, leave-one-subject-out range of Δ, and Δ after dropping the 3 subjects with the largest Δ_s. Fires if that last Δ is ≤ 0.
- **K5 run fingerprints**: train on the training subjects' other runs and test on the held-out subjects' held-out run, rotating over runs. Fires if Δ ≤ 0.

## Secondary tests
- **S1**: UBM alone vs HAND\* alone, and vs RIEM alone.
- **S2**: time-resolved curve. AUC per 0.5 s token for UBM and PERM (LR), vs HAND channel means in the matching 0.5 s bins and a 50 ms-bin sliding HAND curve.
- **S3**: few labelled subjects. Train on n in {2, 4, 8} subjects (5 random draws per fold, LR), test on the held-out fold, and report Δ.

## Predicted numbers (written before results)
| | HAND\* | RIEM | UBM | PERM | Δ(UBM+HAND\*) |
|---|---|---|---|---|---|
| D1 faces vs scrambled | 0.80 | 0.75 | 0.70 | 0.62 | +0.005 (CI −0.01, +0.02) |
| D2 outlier vs reference | 0.70 | 0.66 | 0.62 | 0.57 | +0.003 |

Predicted verdict: NULL 70%, WEAK 25%, STRONG 5%.

**Power note.** Assuming a per-subject SD of Δ of about 0.02, a one-sided sign-flip test at α = 0.025 (the Holm worst case) has power of about 0.85 for a true Δ of 0.015 with 16 to 20 subjects, and about 0.55 for 0.010. The test can detect a gain of about 0.015 AUC, not smaller.

## Compute and resumability
CPU only, 4 threads. One fresh process per MEG file. Each feature file is written atomically (tmp then rename), and the raw file is deleted after extraction. A downloader runs up to 2 files ahead. The run restarts by skipping completed feature files.

## Rules
Public CC0 data only, de-identified, stimulus-category decoding only. No diagnosis and no individual identification. UBM weights are CC BY-NC 4.0, so this is non-commercial research. Weights are not re-uploaded.
