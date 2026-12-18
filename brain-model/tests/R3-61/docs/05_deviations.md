# Deviations log (R3-61)

Each entry is timestamped and written before the result it could affect.

## D1-D5 — 2026-12-16T03:29:25Z — after reading BOAS metadata (README, channels.tsv, events.json), before any signal or worm data was read

- **D1 (forced by data, pre-registered fallback):** BOAS PSG has only six EEG electrodes (F3, F4, C3, C4, O1, O2; README "Channel groups"). Per the pre-registered rule, L = [C3, C4, F3, F4, O1, O2], K = 6, and the worm main montage is the top 6 candidates by coverage. The map follows the fixed preference table (AVAL->C3, AVAR->C4, AIBL->F3, AIBR->F4, URYDL->O1, URYDR->O2; any other selected neuron takes the first unused electrode).
- **D2 (consequence of D1):** the exclusion rule "fewer than 6 of 8" (75 %) becomes "fewer than 5 of 6" (keeps a >= 75 % threshold; 6 of 6 would be stricter than pre-registered).
- **D3 (leak fix):** README states the 128 recordings come from 100 participants (pid in participants.tsv). The 80/20 split is done by pid (seed 0), not by recording, so no person is on both sides.
- **D4 (coding):** stage_hum codes 0=W, 1=N1, 2=N2, 3=N3, 4=REM; code 8 (PSG disconnection) is dropped. Channel names are normalised by stripping the "PSG_" prefix.
- **D5:** a recording missing any of the six EEG channels, or whose EDF fails to load, is skipped and listed in results/human_subjects.csv.

## D6 — 2026-12-16T03:33:37Z — before any worm feature or score existed

- **D6 (forced by the processor):** at the 40x sweep value a whole 18-min recording lasts only 27 s of declared time, and the UBM processor's 0.1 Hz high-pass FIR (33 s) refuses it. For any condition whose declared length is under 40 s (only 40x), each scaled trace is reflect-padded by 10 s of declared time on each side before processing; windows are still taken only from the unpadded part (3 windows per worm at 40x). 5x, 10x and 20x are unchanged.
- Note (not a change): Nichols worms included = 40 of 44 (4 have fewer than 5 of 6 montage neurons); Skora 12 of 12. Inventory in results/worm_inventory.csv.

## E1 — 2026-12-16T04:35:05Z — EXPLORATORY, added after the pre-registered results existed

Not pre-registered and cannot change the verdict. The sweep showed UBM AUCs far *below* 0.5 at 5x, 10x and 40x (lethargus scored as less NREM-like). To describe that size honestly I compute, for UBM, PERM and HAND at each speed-up, the reversed-direction AUC (1 - AUC) with its own one-sided within-genotype permutation p (5,000 reps, seed 3) and its within-genotype AUCs, and compare it with the strongest direct summary score. Script: code/exploratory_reversed.py; output: results/exploratory_reversed.csv.

