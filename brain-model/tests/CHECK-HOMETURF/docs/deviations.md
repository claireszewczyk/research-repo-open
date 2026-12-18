# Deviations log

Each entry is written before the results of the affected task were seen.

## D1 (2026-12-16 16:27 UTC, before any T2 result): T2 seizure dataset ds003029 -> ds004100 (pre-registered fallback)
ds003029 on S3 holds signal files only for task-ictal runs; its 25 task-interictal keys are sidecars (channels/events/json) with no .vhdr/.eeg. So no patient has both classes as pre-registered ("ictal" vs "interictal runs"), and the survey (results/seizure_label_survey.tsv) gives 0 eligible patients. Switched to the pre-registered fallback ds004100 (HUP, iEEG), which has signal for both task-ictal (213 runs) and task-interictal (113 runs) EDFs; 56 patients have both. Everything else in the T2 design is unchanged (8 good ECoG/SEEG channels evenly spaced, ictal = first onset marker to offset marker in events.tsv, interictal up to 30 evenly spaced 8-s windows per run, single-channel embedding at the T7 position, GroupKFold(5) by patient). Note: W2 #70 already reported UBM 0.93 vs HAND 0.86 within ds004100, so this swap moves T2 onto the dataset where UBM was previously seen to do best; it is reported as such.

## D2 (before any results): P300 re-reference
ds003061 is BioSemi CMS/DRL (no reference in the file). Both UBM and HAND inputs are re-referenced to the average of the 64 scalp channels before picking the 19 10-20 channels. Not stated in the pre-registration; it is a required step for BioSemi data, not a choice.

## D3 (2026-12-16 19:10 UTC, after the T2 build, before any T2 model was fit or scored): drop implausible seizure labels
The ds004100 build showed sub-HUP132 ictal run-02 labelled with onset 120 s and offset 80,709 s (a 22-hour "seizure"), which alone produced 10,407 of 13,103 ictal windows. Rule (applied by run, not by patient): ictal runs whose labelled onset-to-offset span exceeds 1,200 s (20 min) are treated as label errors and dropped. This removes only that one run (see the survey list printed when the rule was written); all other runs are unchanged. No T2 score had been computed when this was written.
