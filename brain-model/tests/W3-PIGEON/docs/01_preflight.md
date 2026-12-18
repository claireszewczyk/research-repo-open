# Pre-flight (done before hashing; labels and metadata only, no BOLD outcome looked at)

Checklist: CHECK dataset pre-flight list / preflight_checklist.md. Script: `code/label_census.py`, raw output `results/label_census.json`.

## 0. Shelf
- ds004465 is in known_bad_v3.md as **ID: "REM bouts are shorter than one TR"** (scout). The brief already drops REM for this reason, so the stated purpose (NREM vs eyes-open wake) is not on the bad list. Host: s3.amazonaws.com/openneuro.org, reachable.
- ds003768 is not on known_bad. Reachable on S3. 313 GB in total, so only a few subjects would be downloaded.

## 1. Identity
- ds004465: pigeon rs-fMRI at 7 T, TR 4 s, 1000-1450 volumes, RARE sequence. 15 pigeons × 2 days (sub-52 has 1 day); sub-712 has a third sleep session; 4 pigeons have an awake auditory ses-03. CC0. Sleep states were **scored by a human from video** (plus eye, iris and bill actimetry): NREM, REM, BEO (both eyes open), LEO and REO (one eye open). Respiration was recorded with a pneumatic pillow (`*_physiological_record.txt`, 3 columns).
- **Important design fact from the README:** the birds fell asleep at once, so the experimenters played **loud sound (about 90 dB) for 8 s every 60 s** (45 trials) to wake them. Eyes-open wake is therefore partly *stimulus-provoked* wake.
- ds003768: Penn State, 33 humans, simultaneous EEG + BOLD, human-scored 30-s stages in `sourcedata/sub-XX-sleep-stage.tsv` (column `30-sec_epoch_sleep_stage`: W, 1, 2, 3, plus "uncertain" and "unscorable" variants). Totals: W 3343, N1 2148, N2 1325, N3 42 epochs. CC0.

## 2. Labels
- ds004465 labels are 3-column text files (onset s, duration s, 1) per state per session in `derivatives/`. Labels vary within each recording (good: no file-level leak).
- **Bout census (all 32 sleep sessions):**
  - NREM is plentiful: 13,813 four-second windows; median bout length per session 7-44 s, max up to 605 s.
  - **Eyes-open wake (BEO) is the bottleneck, not NREM.** Median BEO bout is 2-10 s. **Five pigeons (712, 721, 735, 736 and nearly 69) have no BEO bout of 4 s or more**, and BEO totals under 50 s in most sessions.
  - Usable BEO windows (wholly inside a bout after a +4 s haemodynamic lag) by scan span L:

| L (s of scan) | BEO windows | BEO bouts | pigeons with ≥5 BEO and ≥5 NREM windows |
|---|---|---|---|
| 8 (2 volumes) | 159 | 67 | 4 (29, 34, 35, 38) |
| **12 (3 volumes, primary)** | **79** | **31** | **4 (29, 34, 35, 38)** |
| 16 | 50 | 19 | 3 |
| 20 | 37 | 13 | 2 |

  Pooling the one-eye-open states (LEO, REO) with BEO raises this to 8 pigeons at L = 12. That pooling isn't the brief's question, though: in birds one eye open often goes with unihemispheric slow-wave sleep.
- **Label anomalies found:**
  1. `sub-52_ses-01` NREM and REM files are **byte-identical** to `sub-712_ses-03` (md5 d358dec1…). Its BEO/LEO/REO files differ. Either a copy error or one pigeon's labels on another's scan.
  2. `sub-38_ses-01` REM file has rows that parse to NaN durations.
  3. `sub-38_ses-02` has an unnamed state file (`events-.txt`, 8 bouts of 2-4 s).
  4. `sub-35_ses_01` REO has an underscore in place of a hyphen; `sub-69_ses-03` uses the task name `autiroy`.
- **BEO is phase-locked to the 60-s sound schedule** in 3 of 14 sessions with ≥5 BEO bouts (Rayleigh test on onset mod 60 s: sub-38 ses-01 R = 0.83, sub-84 ses-01 R = 0.99, sub-84 ses-02 R = 0.96, all p < 1e-5). NREM onsets are locked in 0 of 30 sessions. So in some birds "eyes open" literally means "the speaker just played".

## 3. Files
- The sub-29 ses-01 BOLD file (76,352,980 bytes, matching the listing) loads: 64×64×11×1000 volumes. The physiological record is reachable; its first rows are `0  2.1776  2.1776`. The sampling rate is not documented in the README and would need deriving from the row count versus scan length.

## 4. UBM compatibility
- The UBM fMRI route needs fsLR CIFTI (a human cortical surface), which cannot exist for a pigeon, so the EEG route is the only route. This is as the brief intended.
- A whole session at speed-up 6 is about 667 s of "EEG", well over the 33 s high-pass minimum. One session = one processor call.

## 5. Design
- **Fails the ≥20 independent held-out units rule.** There are 15 pigeons in total, and only 4 have enough eyes-open wake at any window long enough to hold a waveform.
- The boring twins can be computed on these files (respiration, motion, global signal, ALFF; see preregistration).

## 6. Dry run (no labels)
- `code/build_session.py` on sub-29 ses-01 at S = 6 gave x = (332, 8, 400) and tokens mean-pooled to (332, 384). All values were finite. Between-window SD was 0.138 for UBM and 0.111 for PERM. The top 8 PCs explained 16.9% of voxel variance. Output: `results/dryrun_sub-29_ses-01_S6.json`.
