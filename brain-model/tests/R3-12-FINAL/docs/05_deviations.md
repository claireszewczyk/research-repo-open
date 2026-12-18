# Deviations from docs/04_preregistration.md

Pre-registration SHA-256 9b70d76d...9176e8 (docs/00_hashes.txt), hashed 16:10:28 UTC together with every code file, and uploaded to Drive (docs/04_preregistration.md and docs/00_hashes_prereg_snapshot_1610UTC.txt) at 16:10 UTC, before the first waveform download began (16:10 UTC). Each entry is written before the results it could affect are read.

## D0 (16:15 UTC): header timestamp, figure script

- The header time was corrected from "about 16:20" to "about 16:10" before hashing and before upload; the hashed, uploaded text is the corrected one. Nothing else changed.
- `code/figures_final.py` was written after the hash (16:12-16:15 UTC), before any real data, and tested only on synthetic random features. It implements the pre-registered figure plan; it does not touch the analysis. It replaces the retest's figures.py for this run (the retest script is kept in code/ unchanged). Checked at 16:12: R3-12's per-trace prediction file on Drive (main_z_pred_NC.csv.gz) has no SNR-refit columns, so R3-12 appears in the figure as unmatched magnitude bins, as the pre-registration allows.

## D1 (16:34 UTC): dry run

- Synthetic-feature check (16:08, before the hash): every code path ran.
- Scrambled-label dry run on NC 2013 windows only (11,334 traces after selection), magnitudes permuted (seed 99), a fake "SC" copy of the same file, 3 null reps, 50 bootstraps, `--quick`. All within-network deltas, including the PRIMARY, lay within +-0.005, as expected for scrambled labels; the verdict function ran and returned CLOSED (as it must with 3 null reps). The NC -> SC M >= 3 transfer showed -0.028 to -0.039 because the fake SC copy carries the wrong type indicator for NC's L/W rows; this is a dry-run artefact. Dry-run outputs deleted. No analysis choice changed.
- Label-free numbers seen: NC 2013 kept 11,355 HH traces (metadata 11,421) and 443 M >= 3 traces after selection; NC 2020 kept 12,538 (metadata 12,579).
- Log noise only: the encoder library prints a deprecation WARNING that run_all.sh's grep filter (which matches "Warn"/"warn", not "WARN") lets through into results/run_all.log.

## D2 (17:31 UTC): extraction yields; contingency not triggered

- All five pre-registered year files were downloaded (53.78 GB, 16:10-17:19 UTC) and each was deleted after windowing. None was blocked. Hugging Face printed its anonymous-download quota warning once (after NC 2020) but did not throttle.
- HH traces kept after rule 6 (metadata count in brackets): NC 2013 11,355 (11,421); NC 2020 12,538 (12,579); SC 2010 65,688 (66,349); NC 2012 10,558 (10,631); NC 2015 8,680 (8,698).
- After all selection rules: NC 42,814 traces (D 40,421, L 1,657, W 736), 1,632 with M >= 3 (retest 1,614): NC contingency (add 2019) NOT triggered. SC 59,880 after the 60,000 cap (65,688 before), 6,677 with M >= 3 (retest 3,910): SC contingency NOT triggered. Counts only; no model had been fit.

## D3 (17:52 UTC): after results

- The real analysis ran once (17:31-17:50 UTC). No analysis choice, bar or rule was changed after results were read. The verdict was computed by `verdict()` in code/analysis.py, unchanged since the 16:10 hash.
- SC hit the 60,000-trace CPU cap (65,688 before it). The label-blind crc32 event hash kept 59,880, as pre-registered.
- The per-trace prediction CSVs (21 MB gzipped) are left out of Drive because of the connector's upload limit (see README).
