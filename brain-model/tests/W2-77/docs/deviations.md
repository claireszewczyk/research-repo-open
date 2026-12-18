# Deviations log

Every entry here was written **before any macaque or human AUC, effect size or embedding comparison was computed**, unless it is marked "post-results".

## Logged in the pre-registration itself (before hashing)

These are section 0 of docs/preregistration.md:
- No accelerometer exists in ds006890; EMG-band (150-300 Hz) gates replace it.
- The human training sets are ds004473 (OHSU sEEG keypresses) and ds004770 (WSU ECoG finger taps).
- No human reach or press labels exist, so K7 is exploratory only.
- WSU markers have 1-s resolution.
- Encoder throughput is lower than round 2 reported.

## After hashing, before results

1. **Channel-name matching (implementation detail).** ds004473 writes "LTP 1" in channels.tsv and the EDF but "LTP1" in electrodes.tsv. Names are now matched with spaces removed, case-insensitively. No design change.
2. **Human contact distances (the rule applied as written, flagged).** OHSU sEEG contacts nearest the hand-knob targets are 8-53 mm away. sub-11 is about 52 mm, sub-6 about 42-49 mm, and sub-10 about 38-46 mm, so several OHSU subjects have no contact near hand cortex. WSU ECoG contacts are 4-35 mm away. This was not changed (the rule is pre-registered), but it makes OHSU the weaker training centre. It's premortem risk #4.
3. **Macaque units with few movements.** monkeyb day203 pressing has 9 movement windows and day24 pressing has 21. Kept per the rule (no minimum was pre-registered).
4. **EXT01 is flat in every downloaded macaque file** (1 unique value in all rest and task runs). Confirms deviation 0.1.
5. **Details the pre-registration left open, fixed now:**
   - C for every probe is chosen by pooled leave-one-subject-out AUC over the human pool (18 subjects; within a centre for the second-dataset test).
   - The K7 exploratory reach-vs-press leave-one-day-out decoder uses a fixed C = 1.
   - The T1 null fits use the UBM probe's chosen C.
6. **Dry run.** analysis.py has a SYNTH=1 mode that swaps every feature for Gaussian noise with labels kept. It was run with NNULL = 3 before the real run, to check for leakage (every AUC should be about 0.5).
7. **Processor band.** The UBM processor band-passes 0.1-75 Hz (seen in an error message while caching the slot positions). So UBM sees nothing above 75 Hz, while HAND's HG (65-115 Hz) and HG2 (125-175 Hz) features see far beyond it. This was expected in the pre-registration ("HAND deliberately sees up to 175 Hz"). It's a fact, not a design change. The slot-position cache now uses a 60-s dummy recording because the processor's FIR filter needs at least 33 s.
8. **The interpolation exclusion (pre-registered, > 1% interpolated samples) removes 693 of 4,173 macaque windows (17%)** (counted from the masks, before any results).
   - monkeyc day05 pressing loses every window.
   - monkeyc day295 pressing loses all 16 movement windows.
   - monkeyc day82 keeps 9 of 41 rest windows; day369 keeps 17 of 60.
   - Kept as pre-registered. Units with a class missing drop out of per-unit AUCs and the K2 gate automatically. The code bug that crashed the dry run on such a unit is fixed.
9. **The dry run showed two real numbers (logged before the real run).**
   - The SYNTH mode does not replace the EMG variable or the scan times. So it printed the real macaque EMG-band-alone primary AUC (0.71) and the real share of days with the rest run recorded before the task run (93%).
   - Both are kill-test inputs, not outcomes, and no design choice was changed after seeing them.
   - They do say the run-order and EMG twins are live: rest-before-task is near-universal, so K1 (within-run) is the decisive control for B2.
