# W6 label-starved sleep with UBMz — preregistration

Written 2026-12-17, after pre-flight checks (dataset reachability, label files, signal state) and before
any feature extraction or model fit. SHA-256 of this file goes in docs/00_hashes.txt before the first build.

## 0. Context from earlier verdicts (Drive)
- W4 label efficiency: NULL; post hoc, UBMz helped sleep at every N (+0.049 at N<=4) on BOAS, but with
  label-balanced z statistics, which leak a little.
- W4 UBMz confirmation: NULL (ds007181 -0.007; Surrey +0.035, null p = 0.060). With N = 4: +0.008 and +0.036.
- W5 within-lab meta-analysis: UBMz -0.013 on top of HAND+HANDz with context; a tuned GBM on HAND gave +0.064.
- W5 single-channel: UBMz+HANDz vs HANDz -0.031 / +0.001.
My prior is therefore pessimistic.

## 1. Labs (design changed before hashing, as the parent session asked)
The parent asked for at least two labs not used in W4 or W5, plus at most one anchor. A full survey of
OpenNeuro S3 (2,588 dataset_description.json; results/preflight/openneuro_sleep_candidates.tsv) found
33 sleep-related datasets. Fresh labs with expert 30-s stage scoring and at least 14 usable people:
- **ds003768** (Penn State; CC0): 33 healthy adults, EEG-fMRI sleep. 32-channel BrainAmp at 5 kHz,
  **raw (gradient artefact not removed)**. Runs: two 10-min rest runs and several 15-min sleep runs per
  person. Staging: sourcedata/sub-XX-sleep-stage.tsv, 30-s epochs per run, W/1/2/3. N3 is rare: 42 sure
  epochs across all 33 people. No REM.
- **ds003574** (Geneva; CC0): 18 adults, 1-2 h sleep in the scanner. 64-channel EEG at 500 Hz,
  gradient and BCG artefact already removed (eeg.json). Stage given per fMRI volume (TR = 2.1 s) in
  derivatives/*hypnogram-powerspectrum.tsv: 0 = W, 1 = N1, 2 = N2, 3 = N3. No REM.
  Alignment rule fixed in pre-flight: a person is used only if hypnogram rows = MRI triggers - 1, so the
  rows map one-to-one onto volumes. 14 people pass. Excluded: sub-01 (+93 rows), sub-03 (-576), sub-04
  (+1069), sub-07 (+12). (results/preflight/ds3574_align.txt)
- **Anchor: HMC** (Haaglanden; HF mirror dronefreak/HMC-Sleep-Staging; card CC BY 4.0; the original
  LICENSE.txt is shipped in the repo; approved in known_bad_v3 section C). Used in W5 only, never at small N.
Rejected: ds005530 (overnight PSG but no stage scoring released); ds004348 / ds005178 (EESM17/23, same
Aarhus ear-EEG lab as W5's EESM19, and EESM17 has n = 9); ds006576, ds007761, ds004733, ds005127
(fMRI-only or n <= 16 without EEG staging found); ds006695 (known bad); BOAS, ds007181, Surrey (used).

Both fresh labs are EEG recorded **inside an MRI scanner**. That is a real limitation: residual scanner
and BCG artefact, short naps, no REM. It is the same for every arm within a lab, so within-lab contrasts
stay fair. But a result in these labs says little about clinical overnight PSG. HMC covers that case.

## 2. Preprocessing (per recording, never concatenated)
- **HMC**: recordings with LP = 35 Hz only (the filter trap; 83 of 151). Of those, the first 30 in mirror
  order. Every 3rd epoch (epoch index mod 3 == 0) is used, chosen without looking at labels, for compute.
  Channels F4-M1, C4-M1, O2-M1, C3-M2. EXG = E1-M2, E2-M2, chin EMG. Classes W/N1/N2/N3/REM.
- **ds003768**: unit = run (each EEG file processed on its own); person = all runs of one subject.
  Gradient artefact: average artefact subtraction (AAS) on R128 volume markers, TR = 2.1 s; template =
  mean of the 31 nearest volumes, per channel. Then low-pass 70 Hz and resample to 250 Hz. BCG: R-peaks
  from the ECG channel; AAS over the 21 nearest beats, per channel. Re-reference to mean(TP9, TP10).
  Channels F3 F4 C3 C4 O1 O2. EXG = EOG (one channel; no EMG in this set). Epoch k starts 30k s after
  the first R128 (the stage table spans exactly scan length, 900 s for 429 volumes). Labels: W, 1, 2, 3.
  "uncertain" counts as that stage; "unscorable" and mixed labels are -1 (unscored). Because N3 is so
  rare, N3 is merged into N2. Classes W/N1/N2+.
- **ds003574**: re-reference to mean(TP9, TP10); channels F3 F4 C3 C4 O1 O2; EXG = EOGh, EOGv, EMG.
  Volume v starts at MRI trigger v (events.tsv onsets are in 5 kHz samples); hypnogram row v is volume v.
  The 30-s epochs tile the run from the first trigger. Epoch label = the stage held by at least 80% of the
  volumes starting inside it, otherwise -1. Classes W/N1/N2/N3 (a class with < 2% of a lab's scored
  epochs is merged into its neighbour; this is reported).
- Unscored epochs (-1) are still embedded and count in the per-recording z statistics, but are never
  trained on or scored.
- UBM input: one 8-s window per epoch, centred (onset+11 s to onset+19 s), mean over all tokens. (W4/W5
  averaged two windows; one window halves compute. Same rule for every UBM and PERM arm.)
- HAND = W5 hand_block (per-channel W4 spectral block + sleep_extra), per channel, on the whole 30-s
  epoch, plus mean coherence across channel pairs per band. EXG = W4 per_channel block on EOG/EMG.
- Encoders: UBM-small, UBM-base, PERM-small, PERM-base (each weight tensor's entries permuted, seed 7).

## 3. z-scoring rule (fixed)
Every z (HANDz, UBMz, PERMz, EXGz, RPz, TIMEz) uses the mean and SD of **all built epochs of that
recording**, scored or not, ignoring labels. No class capping, no balancing.

## 4. Arms
HAND, HANDz, UBM-s, UBM-b, UBMz-s, UBMz-b, PERMz-s, PERMz-b,
**UBMz-b+HANDz (primary)**, UBMz-s+HANDz, PERMz-b+HANDz, PERMz-s+HANDz,
RPz+HANDz (Gaussian random projection of HAND to 768 dims, the UBM-b width, seed 11, then z per recording),
TIMEz+HANDz (time twin: elapsed fraction of the recording, minutes since start, its square; z per recording),
montage arms: HANDz+EXGz and UBMz-b+HANDz+EXGz.

## 5. Learning curve and holdout
- Per lab, a fixed test set: 30% of people (rounded up), drawn with seed 0 from the sorted person list.
  Never used for training or for any choice.
- The training pool is the rest. N in {1, 3, 5, 10} people; 50 random draws per N (seed = 1000*N + draw),
  the same draws for every arm (paired). If the pool is smaller than 10 (ds003574: 9 people), N = 10
  becomes N = pool size, which leaves only 1 distinct draw; this is reported.
- A draw is skipped and redrawn (up to 20 tries) if the training set lacks any class. Skips are counted.
- Score: Cohen's kappa over all scored test epochs pooled across test people. Also macro-F1, per-class
  F1, N1 recall.

## 6. Probes (fixed in advance; nothing tuned on test data)
- LR: StandardScaler fitted on the training set, LogisticRegression(C = 0.1, lbfgs, max_iter 2000,
  no class weights). C = 0.1 is the W4 default.
- LGBM: num_leaves 15, n_estimators 200, learning_rate 0.05, min_child_samples 20, subsample 0.8 with
  subsample_freq 1, colsample_bytree 0.5, seed 0.
- **Primary probe** = whichever gives the higher HANDz kappa at N = 3 on HMC (mean over the 50 draws).
  It is then frozen for all labs and all tests. Both probes are reported for everything.

## 7. Primary test (H1)
Per lab, D = mean over N in {1, 3, 5} and the 50 draws of [kappa(UBMz-b+HANDz) - kappa(HANDz)].
A lab **passes** if all four hold:
(a) D >= +0.02;
(b) Holm-adjusted p < 0.05 over the 3 labs, where p is one-sided (H0: D <= 0) from a 2,000-rep
    bootstrap over test people (stored predictions are re-scored on resampled people);
(c) night-shuffle null p < 0.05: 200 reps, training labels permuted within each training recording,
    whole pipeline refitted (10 draws per N per rep, for compute), D recomputed against true test labels;
    p = (1 + #{null D >= observed D}) / 201;
(d) UBMz-b+HANDz beats PERMz-b+HANDz: mean over N 1, 3, 5 > 0 with one-sided bootstrap p < 0.05.
**H1 is supported if at least 2 of the 3 labs pass.**

## 8. Kill tests (on the labs that pass)
- K1 PERM: PERMz-b+HANDz gain over HANDz >= the UBMz-b+HANDz gain - 0.01 -> KILLED (that lab).
- K2 width / normalisation: RPz+HANDz gain >= 0.5 x the UBMz-b gain -> KILLED.
- K3 concentration: only one lab passes -> WEAK at best. Or >= 70% of the summed per-class F1 gain sits
  in one stage -> flagged, and the verdict drops one level.
- K4 time twin: TIMEz+HANDz gain >= 0.5 x the UBMz-b gain -> KILLED.
- K5 EOG/EMG (montage): if UBMz-b+HANDz+EXGz - HANDz+EXGz < +0.01 in a passing lab, report "absorbed by
  EOG/EMG" (verdict drops one level, it does not kill).
- "z-scoring explains it all (HANDz at UBM width)" is K2.

## 9. Verdict rule
STRONG: H1 supported and no kill or flag. WEAK: H1 supported but with a flag/K5, or exactly one lab passes
with clean kills. KILLED: H1 supported but K1, K2 or K4 fires in a way that leaves fewer than 2 clean labs.
NULL: H1 not supported and the one-lab rule doesn't apply. BLOCKED: data could not be built.

## 10. Secondary (Holm within family, descriptive otherwise)
S1 catch-up N: the smallest N where the mean contrast drops below +0.01. S2 N1 recall difference at
N 1, 3, 5. S3 montage (K5 numbers). S4 the same primary with the other probe. S5 UBMz-s+HANDz.
S6 UBMz vs UBM (does z help UBM alone). S7 HANDz vs HAND.

## 11. Power (rough)
W4's null SD of the contrast at full N was 0.016-0.023 with 19-59 nights. Here the test sets are 9-10
(HMC, ds003768) and 5 (ds003574) people, and training is tiny, so per-lab SE is probably 0.010-0.020.
Power for a true +0.03 per lab is roughly 0.6-0.8 in HMC/ds003768 and about 0.4 in ds003574. Power for
"2 of 3 labs" at a true +0.02 is low (~0.3). A NULL here will not exclude a small effect.

## 12. Predictions (logged before any data)
D: HMC +0.010, ds003768 +0.000, ds003574 +0.010. HANDz > HAND by ~+0.05 at N 1-3. UBMz > UBM alone.
PERMz-b+HANDz below HANDz. Verdict: NULL 55%, KILLED 25%, WEAK 15%, STRONG 5%.

## 13. Rules
Public, de-identified data; no re-identification; no diagnosis claims; CPU only; encoder-only weights
(CC BY-NC); results to the owner's Drive. Any deviation is logged in deviations.md before looking at
the affected results.
