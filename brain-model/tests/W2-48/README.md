# W2 #48: does deep meditation change how the brain answers each heartbeat? (UBM discovery, wave 2)

One of five wave 2 parallel sessions. It owns idea scout #48 only: in Vipassana EEG, windows the meditator rates as deepest should have heartbeat-locked UBM embeddings (2-s windows aligned to ECG R-peaks) that differ from shallow ones, beyond heart rate, HRV and the classic heartbeat-evoked potential.

**Verdict: NULL.** See `verdict.md` (one paragraph), then `docs/results.md`.

## Where to start
1. `verdict.md`: the call and the "another round?" line (no).
2. `dinner_version.md`: the version for a friend.
3. `docs/results.md`: every number, the Holm tables, kill tests, exploratory checks, and the weird things ranked by danger.
4. `docs/preregistration.md`. Its SHA-256 (`4ec4c61355563c9659a6958dc12f1b088353977407c470d99348d3765c0439b4`) is in `docs/00_hashes.txt`, hashed at 13:26 UTC, before the bulk primary-data download and before any outcome.
5. `docs/premortem.md`: what a transfer skeptic and an artifact hunter would demand, the 8 boring twins and how each is ruled out, and the five ranked failure reasons with kill tests.
6. `docs/deviations.md`: D0-D7. None changed the estimator after any outcome was seen.
7. `results/`: `primary_ds008836.json` and `second_ds001787.json` (every number: per-person AUCs, nulls, bootstrap CIs, kill tests), `exploratory_*.json` (post hoc), `summary_tables.md`, and the analysis logs.
8. `code/run_all.sh`: one script that reruns everything (range-fetched download → windows, HAND and embeddings → analysis → tables) in about 1.5-2 h on 4 CPUs / 16 GB.

## Code
- `common.py`: round 1's machinery, unchanged (encoder/processor loading, the **PERM** scrambled-weight control `permuted(enc, seed=0)`, and Holm).
- `lib48.py`: R-peaks (neurokit2), HRV, ECG regression, the 62-feature **HAND**, and the time-resolved embedding (tokens are channel-major, averaged over 8 channels within each 0.5-s slot, giving 4×384 features).
- `build36.py` / `run36.sh`: ds008836, one fresh process per session. Only the rating segments are fetched from S3 with HTTP Range requests (the EEGLAB .fdt is sample-major float32), about 270 MB per session instead of 930 MB.
- `build1787.py` / `run1787.sh`: ds001787, with the ECG found automatically among EXG1-8 and depth taken from the experiment's own log files.
- `analysis.py`: the frozen confirmatory analysis. `exploratory.py` is post hoc. `report.py` renders the tables.

## Data (public, CC0, consented, de-identified; from the OpenNeuro S3 bucket)
- **Primary: ds008836.** 39 experienced Vipassana meditators × 2 sessions (Reggente et al. 2024 lab). 64-channel EEG plus ECG, neck EMG, respiration and GSR; 1-5 depth ratings inside two 35-min eyes-closed meditation blocks. All 78 sessions were processed; 34 people had enough deep and shallow ratings.
- **Second: ds001787.** 24 meditators (Delorme/Brandmeyer lab), BioSemi 64 + EXG; 0-3 depth ratings from the experiment logs shipped in `code/`. Only 9 people were usable, so it's underpowered.
- No dataset swap was needed: both had a cardiac channel and depth ratings, checked before hashing.
- Raw EEG wasn't kept, and the per-session caches (about 1 GB) aren't in the zip. `run_all.sh` rebuilds them.


## Ground rules followed
Public, consented, de-identified data only. Ratings were used only as labels. No re-identification, no diagnosis, no lie detection, no reading of private thoughts. UBM weights are CC BY-NC 4.0, so this is non-commercial research only. Frozen encoder, CPU only, $0 GPU.
