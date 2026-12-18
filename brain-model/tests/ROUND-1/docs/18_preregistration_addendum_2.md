# Pre-registration addendum 2: a real human movement-artifact probe (K13, K14)

**Written 2026-12-12, before any AMBER EEG was downloaded.** This addendum is committed to git and its SHA-256 is recorded in `docs/18_preregistration_addendum_2.sha256` before the data is downloaded or the analysis code is run.

## Why

K7 tested the electrode-pop idea with synthetic pops added to newborn EEG. I designed those pops after seeing step-and-recovery shapes in the ivy data, so K7 isn't independent of the plants. TUAR, which has expert-labelled electrode pops, needs a registration Claire hasn't done. AMBER is an open dataset where people made movement artifacts on cue, with timed blocks. Movement pulls on electrodes and cables. These artifacts weren't shaped by anything I saw in the ivy data, though they aren't electrode pops specifically.

## What I had looked at before writing this

- **AMBER metadata only.** Zenodo record 14750413 (CC BY 4.0, Awais et al.), the file list of `Data A _ Raw EEG.zip` read from the zip's index without downloading the data, and the data paper (Frontiers in Neuroergonomics 2023, PMC10790919).
- **From the paper.**
  - 10 participants (P1 to P10), 4 sessions each.
  - ANT-Neuro eego sports, 32-channel 10-20 cap, CPz reference, 1,000 Hz, EDF.
  - Approved by the Dublin City University Research Ethics Committee (DCUREC/2021/175), with written informed consent.
  - Each session has 11 blocks. B1 is eyes open at rest (60 s), B0 is eye movements (10 s) and B2 is eyes closed (60 s). X1 and X2 are an image-search (RSVP) task sitting still. X3 is body movement, X5 is talking and X7 is head movement, all with no task. X4, X6 and X8 combine the task with body movement, talking and head movement. X blocks are 90 s.
- **No AMBER EEG signal, embedding or probe output** has been computed. The ivy results through K12 are known (`docs/15_kill_results.md`).
- **Video files won't be downloaded.** They show participants' faces and aren't needed.

## Methods

### AMBER windows

- **Data.** `Data A _ Raw EEG.zip` (raw EDF), channels C3 and C4, as recorded (CPz reference), loaded with MNE. If a recording lacks C3 or C4 it's dropped and the count is reported.
- **Windows.** Each block goes through the official UBM processor with 8-s windows (1,600 samples at 200 Hz), the same as K7. Starts are at 5, 13, 21 s and so on, while the window ends at least 5 s before the end of the block, so the first and last 5 s are skipped. That gives 10 windows per 90-s block and 6 per 60-s block.
- **Labels, matched for task.**
  - **Movement (1).** X3 and X7 (no task), X4 and X8 (task).
  - **Still (0).** B1 (no task), X1 and X2 (task).
  - B0, B2, X5 and X6 aren't in the primary probe.
- **Split.** The probe is trained on P1 to P7 and checked on P8 to P10.
- **Sanity check S3.** UBM movement-probe AUC on P8 to P10 must be ≥ 0.80, or K13 and K14 are declared uninterpretable. The S3 AUC is reported for every encoder.

### Probe and transfer

- Encoders are UBM-small, PERM seeds 0, 1 and 2, and HAND, the same as K7. Each gets its own probe (`make_probe`, C tuned by inner CV), trained identically on the P1 to P7 windows.
- Each probe is applied **zero-shot** to the ivy T2 rain and dry windows, using the cached ivy embeddings. Nothing is refit on ivy.

### Tests (new Holm family, K13 and K14, α = 0.05)

- **K13.** UBM movement-probe AUC for ivy rain vs dry > best PERM movement-probe AUC. The best PERM seed is chosen on the ivy AUC (conservative). Cluster bootstrap over plant × 12-hour file, 2,000 resamples, one-sided.
- **K14.** UBM movement-probe AUC for ivy rain vs dry > 0.5. Cluster bootstrap on AUC − 0.5, same clusters.
- Holm runs over K13 and K14 only. K1 to K12 keep their earlier correction and aren't recomputed.

### Reported, outside the family

- AUCs for every encoder, including HAND, and a label-permutation p for UBM (2,000 permutations).
- Spearman correlation between the UBM movement-probe score and the ivy pop count (the K4 detector).
- A secondary talking probe (X5 and X6 vs B1, X1 and X2), trained and applied the same way. Talking mostly adds muscle activity, so it's a contrast to movement.
- The direction of the transfer. The probe's movement score is read as a rain score, with higher meaning rain. An AUC well below 0.5 would mean rain looks *less* like movement than dry periods do, and that's reported as it comes.

## Interpretation, fixed now

- **K14 significant, K13 null.** Ivy rain windows look like human movement artifacts to every encoder. That fits the electrode-disturbance explanation and says nothing brain-specific.
- **K13 and K14 significant.** The brain model's features carry a movement-artifact pattern that transfers to ivy rain better than scrambled weights do. That would suggest the UBM edge at the ivy site comes from what it learned about recording artifacts in human EEG.
- **K14 null.** Human movement artifacts, at their real time scale, don't resemble the ivy rain signature. That doesn't rule out electrode pops, because pops and movement differ, and the time scales differ (ivy at 1 Hz declared as 200 Hz).
- **S3 fails.** Nothing is concluded about transfer.

None of these outcomes changes the verdict in `docs/10_preregistration_addendum.md`, which was WEAKER. They change the explanation only.

## Limits stated in advance

- Instructed movement is a different thing from an electrode pop. AMBER labels mark when people were told to move, not where an expert saw an artifact.
- The task-matched labels balance the image task between classes only roughly (two task blocks and two no-task blocks for movement, two task blocks and one no-task block for still).
- Ten participants, one lab and one EEG system.
