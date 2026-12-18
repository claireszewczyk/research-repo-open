# Results: home-turf scorecard

All numbers are pooled out-of-fold scores from subject-wise cross-validation. CIs are 95% subject-cluster bootstraps (2,000 resamples). Δ is always signed so that a positive value means UBM did better (for age, Δ = MAE of best-HAND minus MAE of UBM, in years). Holm correction runs across all 18 confirmatory tests. Raw numbers are in results/*_summary.json, results/all_tests.tsv and results/scorecard.tsv.

## Scorecard

| Task (metric) | People | UBM | PERM | HAND lin | HAND HGB | UBM+HAND | Δ UBM − best-HAND [95% CI], Holm p | Predicted Δ | Δ UBM − PERM [CI], Holm p | Δ UBM+HAND − best-HAND [CI], Holm p | Call |
|---|---|---|---|---|---|---|---|---|---|---|---|
| T1 sleep staging, 5 class (kappa) | 40 | **0.735** | 0.551 | 0.698 | 0.689 | 0.739 | **+0.037** [+0.011, +0.067], 0.020 | −0.04 | +0.185 [+0.159, +0.211], 0.009 | +0.041 [+0.024, +0.060], 0.009 | **UBM win** |
| T2 seizure vs interictal, iEEG (AUC) | 56 | 0.833 | 0.785 | 0.853 | **0.876** | 0.897 | −0.043 [−0.166, +0.045], 1.0 | −0.02 | +0.048 [−0.011, +0.096], 0.48 | +0.021 [−0.009, +0.050], 0.50 | tie |
| T3 eyes open vs closed (AUC) | 60 | 0.974 | 0.880 | **0.975** | 0.971 | 0.988 | −0.002 [−0.026, +0.018], 1.0 | −0.02 | +0.093 [+0.056, +0.128], 0.009 | +0.013 [+0.004, +0.024], 0.013 | tie |
| T4 motor imagery L vs R, cross-subject (AUC) | 105 | 0.641 | 0.613 | **0.683** | 0.676 | 0.702 | **−0.042** [−0.065, −0.019], 0.013 | −0.10 | +0.028 [+0.002, +0.056], 0.15 | +0.019 [+0.009, +0.029], 0.009 | **UBM loss** |
| T5 age from resting EEG (MAE, years) | 300 | 9.53 | 11.10 | **9.05** | 9.53 | 8.88 | −0.47 y [−1.28, +0.40], 1.0 | −1.0 y | +1.57 y [+0.78, +2.29], 0.009 | +0.17 y [−0.27, +0.60], 1.0 | tie |
| T6 auditory P300, target vs standard (AUC) | 13 | 0.732 | 0.729 | 0.811 | **0.829** | 0.808 | **−0.096** [−0.118, −0.071], 0.013 | −0.10 | +0.003 [−0.018, +0.032], 1.0 | −0.020 [−0.040, +0.001], 1.0 | **UBM loss** |

Win/loss needs a Holm-significant Δ with a CI that excludes 0 and a size of at least 0.03 kappa, 0.02 AUC or 0.5 years. Bold scores mark the best single feature set in each row.

Age R² (5-fold, 300 people) was UBM 0.389, HAND-lin 0.360, HAND-HGB 0.395, UBM+HAND 0.386, PERM 0.181. On R² UBM sits between the two HAND models, so the T5 tie holds on either metric.

Shuffled-label null for the UBM probe (100 reps per task) gave p = 0.0099 (the floor) on all six tasks. Null means were 0.01 kappa (T1), AUC 0.50 to 0.54 (T2 to T4, T6) and MAE 13.7 years (T5).

## Exploratory rows (pre-registered as secondary, not in Holm)

| Task | HAND on UBM's robust-scaled input (lin) | UBM with HGB | T4 HAND without ERD baseline |
|---|---|---|---|
| T1 sleep | 0.680 | 0.701 | |
| T2 seizure | 0.810 | 0.805 | |
| T3 EO/EC | 0.971 | 0.957 | |
| T4 MI | 0.692 | 0.511 | 0.685 |
| T5 age (MAE) | 9.90 | 10.35 | |
| T6 P300 | 0.761 | 0.702 | |

HGB on UBM features was worse than the linear probe everywhere, so the linear readout was the right default. Taking absolute amplitude away from HAND (the robust-scaled column) cost it about 0.02 kappa in sleep, 0.04 AUC in seizure, 0.85 years in age and 0.05 AUC in P300. On seizure, age and P300 that loss equals half or more of UBM's deficit, so per-window scaling explains a good part of why UBM trails there. In motor imagery the ERD baseline features added almost nothing (0.685 without vs 0.683 with), so the HAND advantage there comes from per-channel band power and CSP, which keep left/right topography.

## Predictions vs outcome

Five of six predicted directions were right. Sleep was the miss. I predicted −0.04 kappa and got +0.037. P300 (−0.10 predicted, −0.096 observed) and eyes open/closed (−0.02, −0.002) were close. Motor imagery and age were losses or near-losses of about half the predicted size. UBM beat PERM on four tasks as predicted. The two exceptions were seizure (+0.048, not significant after Holm) and P300 (+0.003), where scrambled weights did as well as the trained ones.

## Notes for reading the table

- T1 uses only the six EEG channels and the middle 16 s of each 30-s epoch for every method, with no EOG, EMG or neighbouring-epoch context. A clinical stager using those would score higher, and so might UBM with them.
- T2 differs from W2 #70, which reported UBM 0.93 vs HAND 0.86 on the same dataset. The protocols differ in channel choice, non-seizure windows (here true interictal runs) and the HAND set (here mean/SD/max over 8 channels, coherence and a tuned HGB). The T2 CI is wide (−0.17 to +0.05) because 56 patients carry very different numbers of seizure windows. I can't say which protocol is closer to the truth, only that this one does not reproduce the earlier UBM edge.
- T4's dataset (ds004362) is in UBM's pretraining corpus, which should help UBM, and UBM still lost.
- T6 uses 1-s epochs (2 UBM tokens per channel), much shorter than UBM's 8-s pretraining windows. That likely hurts UBM, but it's the epoch length an ERP lab would use.
- Deviations D1 to D3 are in docs/deviations.md. D1 moved T2 to ds004100, D2 added the average reference that BioSemi data needs, and D3 dropped one seizure run whose label spanned 22 hours. Each was logged before that task had any score.
