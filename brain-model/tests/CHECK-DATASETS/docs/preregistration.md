# Pre-registration: CHECK dataset pre-flight list

Written 2026-12-16 before any spot-check data file (EDF/BDF/SET/FIF/VHDR/parquet/zarr payload) was downloaded. Already done at this point, and declared here: the S3 key listing of all 2,586 OpenNeuro datasets, plus small metadata reads (dataset_description.json, README, participants.tsv, the first events.tsv and one *_eeg/meg/ieeg.json sidecar per ephys dataset), and Hugging Face API cards. The corpus-level flag counts below were computed from those reads, so they are descriptive and not predictions.

## Question
Are the datasets reachable from this environment what their titles say, do they open, and do their labels parse? Which test families are feasible here?

## What this check is not
It is not a model test. UBM is only used to confirm that its processor accepts each file (resample, notch, scale). No claim is made about UBM vs HAND. No medical or diagnostic claims are made. Clinical datasets are only checked for file integrity and label parsing.

## Spot-check set (31 datasets, chosen from metadata only, before any payload download)
Selection rule: cover every test family seen in past runs and the families likely next (sleep, motor imagery, oddball/ERP, eyes open/closed rest, SSVEP, seizure/iEEG, MEG, meditation, phantom, mental arithmetic, non-brain time series). Prefer datasets that have events.tsv labels, more subjects, and a matched-task partner. Include a few known-risky ones on purpose.

| # | id | family | label source (planned) | classes for label sanity |
|---|---|---|---|---|
| 1 | ds005555 BOAS | sleep | events.tsv `stage_ai` (and any human stage column) | wake vs N3 (or the two most common stages) |
| 2 | ds006366 MSSV mouse | sleep (animal) | events.tsv `stage` | 1 vs 2 |
| 3 | ds007181 PSG | sleep | events.tsv `stage` | W vs N3/N2 |
| 4 | HF dronefreak/HMC-Sleep-Staging | sleep | parquet label column | wake vs deep |
| 5 | HF braindecode/isruc-sleep | sleep | zarr/metadata target | two most common |
| 6 | ds007221 | motor imagery | events.tsv `trial_type` | left_hand vs right_hand |
| 7 | ds008446 | finger motor imagery | events.tsv `trial_type` | two most common |
| 8 | HF braindecode/bcic2a | motor imagery | metadata target | left vs right |
| 9 | HF dronefreak/EEG-Motor-Movement-Imagery | motor imagery/exec | parquet label | two most common |
| 10 | ds007056 | visual P300 oddball | events.tsv `value` codes | target vs standard |
| 11 | ds007069 | auditory MMN | events.tsv `value` codes | deviant vs standard |
| 12 | ds003061 | auditory P300 | events.tsv `value` | oddball vs standard |
| 13 | ds004148 | eyes closed vs open (separate files) | file task name | eyesclosed vs eyesopen |
| 14 | ds005305 | eyes closed vs open blocks | events `RS_EC`/`RS_EO` | EC vs EO |
| 15 | ds003478 | eyes open/closed blocks | events trial_type | EC vs EO |
| 16 | ds007823 | eyes closed/open | events trial_type | EC vs EO |
| 17 | ds008081 | SSVEP | events trial_type/frequency | two frequencies |
| 18 | ds004745 | SSVEP | events value | two codes |
| 19 | HF Twu31/ssvep-jfpm-12target | SSVEP | npz/json | two targets |
| 20 | ds004100 HUP | iEEG seizure | events sz onset/offset | in-seizure vs before |
| 21 | ds003876 | iEEG interictal sleep/awake | file task name | asleep vs awake (2 files) |
| 22 | ds005873 SeizeIT2 | wearable EEG seizure | events eventType | event vs background |
| 23 | HF dronefreak/Siena-Scalp-EEG | scalp seizure | parquet label | seizure vs not |
| 24 | ds000117 | MEG faces | events trial_type | faces vs scrambled |
| 25 | ds003392 | MEG visual motion | events trial_type | coherent vs incoherent |
| 26 | ds007870 | MEG audiobook | events onset/offset | speech vs silence |
| 27 | ds001787 | meditation probes | events | (label parse only) |
| 28 | ds004784 | phantom | file task name | Brain vs Eyes (2 files) |
| 29 | HF braindecode/arithmetic_zyma2019 | mental arithmetic | metadata target | rest vs task |
| 30 | HF dronefreak/BIDMC-PPG-Respiration | non-brain PPG/resp | parquet | (parse only) |
| 31 | HF dronefreak/Sleep-Accel | non-brain accel + sleep | parquet stage | wake vs sleep |

## Procedure for each spot check (fresh process per dataset)
1. Pick one data file. For OpenNeuro, take the file whose size is closest to the dataset median, up to 800 MB. If that file is larger, take the largest file below 800 MB, and log it. Download it with its sidecars (.vhdr/.vmrk/.eeg, .set/.fdt, events.tsv, channels.tsv).
2. Size check: compare downloaded bytes with the S3 listing size and with a HEAD Content-Length.
3. Open with MNE (or pyarrow, zarr, numpy or h5py for HF). Record n channels, sampling rate, duration, and the fraction of flat channels.
4. Parse the labels. Record the label column, class counts, and whether onsets fall inside the recording.
5. UBM-ready: run `universal_brain.load_processor("small", device="eeg")` on one 2-channel window. Record pass or fail.
6. Label sanity (only where two classes each have at least 15 epochs in the file): log-band-power features (delta, theta, alpha, beta, gamma per channel, up to 16 channels), logistic regression, and 5-fold contiguous-block CV (no shuffling, to limit leakage between neighbouring epochs). Balanced accuracy, with a 200-permutation shuffled-label null (labels permuted, folds fixed). Bootstrap 95% CI over test epochs. Holm correction across all datasets that get this test.
   This is a within-file check, so it is not subject-wise. Its only purpose is to show that the labels carry signal. It is not a generalisation claim.

## Pass definitions
- FULL PASS: download OK, sizes match, file opens, labels parse with at least 2 classes, and UBM processor OK.
- PARTIAL: opens, but labels are missing, odd or undocumented, or the processor fails.
- FAIL: cannot download, size mismatch, cannot open, or no labels at all.

## Predictions (numbers committed now)
- P1: FULL PASS in 22 of 31 (71%). Pass if at least 18 of 31.
- P2: size mismatches between the downloaded file and the S3 listing: 0 of the OpenNeuro picks. Truncation in past runs was a property of specific files, not random.
- P3: UBM processor accepts at least 28 of the datasets that open.
- P4: label sanity beats the shuffled null after Holm in at least 70% of eligible datasets. Expected to pass: eyes open/closed, sleep, SSVEP, seizure. Expected to fail or be weak: single-file ERP oddball with band power (P300 and MMN are time-domain effects, so band power is the wrong feature; a fail there does not mean bad labels).
- P5: at least 3 of the 31 will show a "true task differs from the title or label column" surprise. Already suspected from metadata: BOAS labels come from `stage_ai` (an AI scorer, not a human), and ds003876's labels are only file-level "clip" markers.

## Corpus-level descriptive counts (already computed, not predictions)
Out of 771 OpenNeuro EEG/MEG/iEEG datasets: 130 have no events.tsv, 171 have no README, 17 have zero-byte data files, 100 have at least one data file under 5% of its format's median size, and 10 have a .vhdr with no matching .eeg.

## Holm family
The label-sanity tests across all eligible spot-check datasets, alpha 0.05.
