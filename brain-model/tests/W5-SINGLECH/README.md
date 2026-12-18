# W5 single-channel sleep

A round-2 parallel session of the UBM discovery project.

**Question.** Does frozen UBM add the most to expert sleep features when the expert's best channels are missing? That means one frontal EEG channel, no EOG and no EMG, the way a sleep headband records.

**Why ask it.** In "W4 UBMz sleep confirmation", UBM's small sleep gain was absorbed by EOG/EMG features. If UBM is mostly rediscovering eye and muscle information, it should help most when that information is absent.

**Answer: NULL, and the mechanism runs the wrong way** (see `verdict.md`; details in `docs/results.md`). On F4-M1 alone, UBMz-base+HANDz vs HANDz was:
- **ds007181** (59 nights): **−0.031 kappa** (CI −0.048 to −0.014).
- **Surrey** (19 nights): **+0.001** (CI −0.028 to +0.030; shuffled null p = 0.45).

The gain was smaller with one channel than with the full montage plus EOG/EMG, by −0.042 and −0.055 (both CIs below 0). On a real BOAS headband channel (AF7, 60 people) it was +0.002. UBM's learned weights do beat scrambled weights everywhere, so UBM carries sleep information, but on one channel it adds nothing the expert features lack.

## Design in one paragraph

- **Data:** two adult PSG datasets with expert 5-stage AASM labels, both OpenNeuro CC0: ds007181 (Chongqing, 59 nights, 3-scorer majority) and ds005207 Surrey (19 nights). Each is analysed on its own with 5-fold night-held-out CV and never pooled.
- **Conditions:**
  - A: F4-M1 only (primary). A-central: C4-M1 only (kill test). A-Fp2: Fp2-M1 only (ds007181, descriptive).
  - B: F4 + C4.
  - C: F3 F4 C3 C4 O1 O2 + 2 EOG + chin EMG (reference).
- **Arms in each condition:** HAND, HANDz, UBM-base, UBMz-base, PERM-base, PERMz-base (weights permuted within each tensor, seed 7), and UBM-small (single-channel conditions only). Each is run alone and with HANDz.
- **Features:**
  - HAND per channel = the W4 per-channel block plus 18 sleep features (spindle and slow-wave density, K-complex count, band ratios, SEF50/95, permutation entropy and more) on the full 30-s epoch. In C it adds coherence and the EOG/EMG block.
  - "z" = per-night z-scoring with label-free statistics (100 evenly spaced epochs over the whole night).
  - **Context, fixed in advance:** every block in every arm is the concatenation of epochs t−2 … t+2.
- **Probe:** W4's, unchanged (standardised L2 logistic regression, C = 0.1, balanced classes).
- **Tests:**
  - **Primary:** Δκ(UBMz-b+HANDz − HANDz) in A, Holm over the 2 datasets. Both must pass, plus a shuffled-label null.
  - **Secondary** (Holm over 8): A-gain > C-gain (the mechanism claim), N1 and REM F1, UBMz vs PERMz.
  - **Kills:** PERMz, one or two subjects, C4-only (eye-movement leakage), time of night.
  - **Bonus:** the BOAS (ds005555) wearable headband, AF7 alone, scored against the human consensus labels from the simultaneous PSG.

## Layout

- `verdict.md`: one paragraph starting NULL, plus the one-line call on another round.
- `dinner_version.md`: plain-language version.
- `docs/`
  - `preregistration.md`: hashed at 09:47:57 UTC and uploaded to Drive at 09:48, before any fit. SHA-256 in `docs/00_hashes_at_preregistration.txt`; the final hashes of every file are in `docs/00_hashes.txt`.
  - `01_premortem.md`: skeptic's demands, boring twins, premortem and kill tests.
  - `deviations.md`, D0–D7. Before any result: D0 (the build started 9 minutes before the hash), D1 (compute trims to arms and epochs) and D2 (BOAS reduced to AF7 alone). Operational: D3 (fit order), D5 (an out-of-memory restart). **D4: the ds007181 null was has 11 of 200 reps (compute), stopped after its primary came out negative.**
  - `results.md`: the full write-up.
- `results/`
  - `summary.json`: family, null, secondary, kills, F1, descriptive contrasts, mechanical verdict.
  - `all_contrasts.json`: every contrast with CI and p.
  - `scores.csv`: every dataset × condition × arm, with kappa, CI, balanced accuracy and per-stage F1.
  - `per_night_kappa.csv`.
  - `null_reps.csv`: Surrey 200 reps, ds007181 11 reps.
  - `tables.md`: everything in readable tables.
  - `boas/`: the headband bonus (`boas_summary.json`, `scores_boas.csv`).
  - `fits/`: every held-out prediction, in the zip.
- `code/`
  - `rerun_all.sh`: the one rerun script.
  - `s3list.py`: S3 listing.
  - `lib.py`: W4 HAND, encoders and PERM unchanged, plus the new sleep features.
  - `build.py` + `run_build.sh`: one fresh process per night, atomic and resumable; downloads are deleted after each night.
  - `analyze.py`: fits and null; `--dry` runs on synthetic data.
  - `boot.py`: bootstrap, Holm, kills and the verdict.
  - `make_tables.py`, `boas_report.py`.
  - `pipeline*.sh`: the orchestration actually used.
- `W5_single_channel_sleep.zip`: all of the above.
  - Cached features (about 1.5 GB in `DATA_DIR/data/work_w5sc`) are left out because of the upload cap.
  - `rerun_all.sh` rebuilds them in about 6 h on 4 CPUs. The ds007181 probe fits take about 3 h more, mostly the raw-embedding arms.

## Rules followed

- Public, consented, de-identified CC0 OpenNeuro data only, read from `s3.amazonaws.com/openneuro.org`. HMC on Hugging Face was not needed.
- No blocked host was used or worked around, and no registration was needed.
- CPU only, $0 GPU. UBM weights are CC BY-NC 4.0, so this is non-commercial research.
- No re-identification and no diagnosis claims; ds007181's patient group was never used.
- Nothing was emailed, submitted or posted.

## By-hand items

None. Every file was reachable on S3.
