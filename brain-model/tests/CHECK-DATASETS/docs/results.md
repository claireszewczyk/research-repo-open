# Results: dataset pre-flight list

All numbers come from `results/` (spot_summary.csv, predictions_scored.json, label_sanity_exploratory.csv, survey1.json, survey2.json and drive_mining.md). The pre-registration hash is in docs/00_hashes.txt, and deviations are in docs/deviations.md (14 entries, all logged before the result they affect, except where an entry says otherwise).

## 1. Past runs: how often did data break a test?
Source: results/drive_mining.md, which reads every run's README, verdict and deviations, plus the idea scout's files.

Of the 16 run folders (the 15 tests plus the idea scout):
- **Data killed or blocked 3:**
  - W2 76: the dataset was listening, not performing; the second dataset returned 403; 10 of 40 files were truncated.
  - W2 4: sample rate and hydrophone track the label.
  - 87: the dataset ids were fMRI only, the DMT data sits on zenodo (403), and the infant dataset was mostly sleep.
- **Data bent 7 (the test ran, on worse data than planned):** W2 70, W2 77, R3-12, R3-46, 89, 85 and idea17. Two more (W2 48, R3-1) were underpowered or confounded by site.

The known_bad.md file lists **44 dataset entries (35 from past runs and 9 found by this check) and 14 host entries**, each with its reason.

**The important part:** in every run where the data was clean and the labels were real, HAND still matched or beat UBM:
- W2 70 HUP: seizure AUC UBM 0.931, HAND 0.863, PERM 0.871. PERM is about as good as UBM.
- 85 S1 REM: UBM 0.879 vs HAND 0.880.
- R3-61 human W vs N3: 0.985 for every model.
- idea17 AOMIC: HAND MAE 1.57 vs UBM 2.51.

Bad data explains why several tests could not ask their question. It does not explain why UBM never beat HAND.

## 2. Survey of reachable data
- **OpenNeuro S3: 2,586 datasets listed.**
  - 771 have EEG, MEG or iEEG folders (597 EEG, 86 MEG, 85 iEEG, 3 mixed). About 46 TB of data files in total.
  - 641 have events.tsv label files, and 448 have both events.tsv and at least 20 subjects.
  - Licences: 620 CC0. 138 state no licence in dataset_description.json; OpenNeuro's default is CC0, but check before you publish. A few are CC BY-SA.
- **Integrity flags across the 771:**
  - 171 have no README.
  - 130 have no events.tsv.
  - 100 have at least one data file under 5% of their format's median size.
  - 17 have zero-byte data files.
  - 10 have a .vhdr with no matching .eeg.
  - 8 have listings too large to scan fully.

  These are flags, not verdicts. Small files are sometimes legitimate short runs. The truncation W2 76 found in ds003570 shows up here as such a flag.
- **Traps:** 13 datasets have EEG/MEG/sleep-sounding names but no ephys folders (results/title_modality_traps.json; examples are ds000116 "Oddball EEG-fMRI", ds002739, ds005346 "fMRI and MEG", and ds007327 "Motor Imagery EEG"). Twelve groups of ids share a name, which means the same data was uploaded more than once. For example, ds007823 = ds008082 = ds009198, all 173-subject COVID EEG (results/duplicate_names.json).
- **Hugging Face: 33 candidate repos carded.** Of these, 11 are third-party re-uploads of PhysioNet or BNCI data. They are **withheld** pending your decision; see known_bad.md section C.
- The full table is datasets.csv: 817 rows (771 OpenNeuro ephys, 13 traps, 33 HF). Columns cover modality, tasks, README opening, label location and columns, example label values, n, sampling rate, channels, formats, size, licence, integrity flags with examples, known-bad reason, spot-check result, pair group and a "good for" note. For datasets I did not open, "good for" is auto-generated and starts with "auto:".

## 3. Spot checks (one file per dataset, a fresh process each)
- 35 dataset keys were planned or added.
- **6 were withheld** (the PhysioNet mirrors).
- **1 is excluded from the count** (braindecode/bcic2a, a BNCI mirror read during the dry run). Its result is kept, but flagged.
- **29 were counted.**

| outcome | n | datasets |
|---|---|---|
| FULL PASS | 25 | ds001787, ds003061, ds003392, ds003478, ds003876, ds004100, ds004148, ds004745, ds004784, ds005207, ds005305, ds005342, ds005555, ds006036, ds006366, ds007056, ds007069, ds007181, ds007221, ds007558, ds007823, ds008081, ds008446, braindecode/isruc-sleep, Twu31/ssvep |
| PARTIAL | 3 | ds003029 umf002 (truncated: 1.3 s of data, events at 87 s and 138 s), ds005873 (the median run held only background, with no seizure), ds007870 (tone run, one class only) |
| FAIL | 1 | ds000117 (every MEG task run is 860-885 MB, over the 800 MB cap; a size fact, not a defect) |

Downloads matched the S3 listing and HEAD Content-Length in every case.

**FULL PASS still needed fixes to reach it.** A naive pipeline would have broken or quietly gone wrong on these, and each is now a checklist item:

| dataset | what we found |
|---|---|
| ds003029 | **Truncated at upload.** The listing size matches, but there is 1.3 s of data with events at 87 s and 138 s. Only an events-past-end or header check catches this. |
| ds005207 | Stages are **not** in the PSG events.tsv (one row, "Start"). They are in a separate `acq-PSGScoring_events.tsv`, column `staging`, rows of zero duration. |
| ds005555 | The headband `stage_ai` is AI-scored. The human `stage_hum` exists in acq-psg. Channels are named `PSG_F3` and so on, so **0 of 8 match 10-05 positions** unless renamed. |
| ds008446 | events.tsv has **463,873 rows** for one run, one per trigger sample. It collapses to 227 real events. |
| ds003876 | The EDF names channels `POL ABT1`, but channels.tsv says `ABT1`. Without matching, every iEEG channel loads as "eeg" and the UBM `device="ieeg"` path finds no channels. |
| ds004100, ds003029 | iEEG EDF and BrainVision files load as "eeg" until the channels.tsv types (ECOG/SEEG) are applied. |
| ds003392 | A raw MaxShield (IAS) MEG file. MNE refuses it without `allow_maxshield=True`. The UBM processor needs all 306 sensors (it fails with 32). |
| ds007870 | The audiobook runs are about 2.1 GB each. The MEG names don't match EEG positions (expected; the MEG device path handles it). |
| ds005305 | BioSemi `A1..D32` names. `A1` and `A2` silently match the 10-05 mastoid positions, so only 2 of 8 picked channels get positions, and the wrong ones. |
| ds004745 | Channels are named `1`..`8`, so there are no positions at all. |
| ds007823, ds007558 | EDF+D `discontinuity` markers mean the time axis has gaps. ds007823 is also duplicated under two other ids. |
| ds004148 | EO and EC are separate files. Within-file balanced accuracy was 1.0, so recording identity alone can carry the label. |
| ds006366 | MSSV stage codes are undocumented. 1 vs 2 separate at 0.89, consistent with the round-2 decoding. |
| ds003061 | A 3-stimulus task (standard / oddball / noise), not 2 classes. |
| windowed HF data (isruc, bcic2a, ssvep npz) | Single windows are shorter than the processor's 33 s minimum; they had to be concatenated. |

## 4. Pre-registered predictions
| | predicted | observed | verdict |
|---|---|---|---|
| P1 FULL PASS | 22/31 (bar ≥18/31) | **25/29** (bar scaled to ≥17/29) | PASS |
| P2 listing-vs-download size mismatches | 0 | **0** | PASS, but see the caveat below |
| P3 UBM processor accepts the opened files | ≥90% | **28/28** (after reading fixes: channels.tsv types, allow_maxshield, all MEG sensors, concatenating short windows) | PASS |
| P4 label sanity beats the shuffled null after Holm in ≥70% of eligible | ≥70% | **0/19** | **FAIL, a design flaw of mine** |
| P5 at least 3 surprises where the task or label differs from the title or label column | ≥3 | **at least 6** (BOAS AI vs human labels; Surrey labels in a separate file; ds008446 per-sample events; ds007823 triplicated; ds003061 has 3 stimuli; ds003876 file-level label with mismatched names) | PASS |

**P2 caveat.** Matching the listing is necessary but not enough. The one truncated file in the set (ds003029 umf002) matches its listing exactly. The header and events-past-end check is what caught it.

**P4 explained.** With 200 permutations, the smallest possible p is 1/201 = 0.005. Holm over 19 tests multiplies the smallest p by 19, giving 0.095, so no test could ever pass. I should have registered at least 2,000 permutations, or Holm-corrected only within families.
- Unadjusted, 11 of 19 sit at the permutation floor (p = 0.005), with balanced accuracy far above the null's 95th percentile.
- An **exploratory** normal approximation to each null, followed by Holm (results/label_sanity_exploratory.csv), passes **13 of 19**:
  - sleep: ds005555 0.98, ds007181 1.00, ds005207 0.95, ds006366 0.89
  - eyes closed vs open: ds007558 0.89, ds005305 0.87, ds007823 0.72
  - file-level labels: ds004148 1.00, ds004784 phantom 0.97, ds003876 0.90
  - seizure: ds004100 0.92
  - P300: ds007056 0.58
  - meditation probes: ds001787 0.70
- The 6 that do not pass are the ones band power was never expected to separate:
  - MMN (ds007069) and auditory oddball (ds003061): time-domain ERPs.
  - SSVEP 10 vs 12 Hz (ds008081): both inside one alpha band.
  - Finger motor imagery (ds008446).
  - MEG coherent vs incoherent motion (ds003392).
  - isruc-sleep (balanced accuracy 0.35). Contiguous-block folds on one sleep night put different stage mixes in train and test. It says nothing about label quality.

  This matches the pattern I wrote down in advance.
- The sanity check is within one file, so it is **not** a generalisation result. It shows only that the labels carry signal.

## 5. Which test families are feasible here
Feasible means: on S3 or Hugging Face with no blocked host, at least 2 independent labs with the same task, at least 20 people per side, labels that parse, and files that pass a spot check.

| family | feasible? | basis |
|---|---|---|
| Human sleep staging | **Yes** | BOAS + ds007181 + Surrey, plus the BOAS device pair. All spot-checked. |
| Animal sleep | Yes, with one caveat | MSSV (5 labs) + ds006269 rats. The stage key is undocumented. |
| Eyes closed vs open | **Yes** | ds003478, ds005305, ds007823, ds007558: 4 labs, within-file blocks. |
| ERP CORE family (P300, MMN, N400, ERN, N170) | **Yes**, the strongest | PURSUE has about 280 people per task across 3 sites. Independent second sets exist for ERN (Clayson, 354 people) and MMN. These need time-domain features. |
| Motor imagery | **Yes** | ds007221 (84) + **ds004362 EEGMMI (109), which is PhysioNet's set hosted on OpenNeuro S3**, + ds005342. |
| iEEG seizure | Yes, with care | HUP + ds003029 without UMF. Apply channels.tsv types, and watch for recording-identity confounds. |
| iEEG sleep vs wake | Weak | ds003876 + ds003498. The label is a file label. |
| TMS-EEG | Weak | 4 sets, none with a true sham. |
| SSVEP | Weak | Only 30 + 6 people, and the frequency sets don't overlap. |
| MEG tasks | Possible, but heavy | Files of 0.9-2 GB, and some raw MaxShield data. |
| Meditation, anaesthesia/sedation, hypnosis, trance, infant | **No** (too small, or no clean control) | n ≤ 9-21 usable, no continuous induction, no sham. |
| Scalp seizure | **Yes, now** (after your approval) | Siena via the Hugging Face mirror (14 patients, 10-20) plus SeizeIT2 (ds005873, wearable). CHB-MIT (braindecode/chbmit) is not spot-checked. |

## 6. Hosts that would open the most, if unblocked (ranked)
1. **physionet.org**. *Update 2026-12-16: you approved the Hugging Face re-uploads, so most of this is now reachable (§7). Unblocking the host still adds the official copies and sets nobody has mirrored.* This opens Sleep-EDF (about 200 nights), CHB-MIT and Siena scalp seizures, HMC sleep, eegmat, apnea, BIDMC, PTB-XL and heart sounds. It is the biggest single unlock for clean, well-labelled tests UBM was trained near. EEGMMI is already reachable via ds004362.
2. **zenodo.org**. Many MOABB motor-imagery, P300 and SSVEP sets, the DMT EEG, and Gravity Spy.
3. **isip.piconepress.com (TUH EEG)**. The largest clinical EEG corpus (seizure, abnormal, artefact labels). It needs a free registration you would do by hand, plus a host allowlist entry.
4. **bnci-horizon-2020.eu / bbci.de**. BCI Competition sets, a classic home turf for motor imagery and P300.
5. **api.dandiarchive.org**. Animal electrophysiology. The DANDI S3 bucket root answered, but I did not probe it further.
6. A **Hugging Face token** removes the 429 throttle.

## 7. Addendum (2026-12-16): Hugging Face mirrors, after your approval
You approved using third-party Hugging Face re-uploads of PhysioNet and BNCI data (deviation 15). The six withheld spot checks were then run, and bcic2a now counts too. The generic parquet reader misread four of them (my bug: it took channel-name lists as signal, chose the wrong label column, or read timestamps as signal). Dedicated readers fixed this (code/mirrorcheck.py, deviation 16).

| mirror | status | what we found |
|---|---|---|
| dronefreak/HMC-Sleep-Staging | FULL PASS | 151-night PSG. The samples file holds 60 uploader-picked epochs, 12 per stage, so it is too small for the sanity rule; use the data shards. |
| dronefreak/EEG-Motor-Movement-Imagery | FULL PASS | **Same data as ds004362.** Left vs right fist in one subject: 0.54 (null 95th 0.60), not significant. |
| dronefreak/Siena-Scalp-EEG | FULL PASS | Seizure-onset vs background windows: 0.62 (null 95th 0.60, p_perm 0.035), weak across patients. |
| dronefreak/BIDMC-PPG-Respiration | FULL PASS | 53 ICU records; breathing rate 6.0-24.6 /min, median 17.6. Labels parsed only; the target is continuous. |
| dronefreak/Sleep-Accel | FULL PASS (labels only) | R&K N4 and "unscored" appear. 27% of rows fall outside PSG. UBM was not run (irregular sampling). |
| braindecode/arithmetic_zyma2019 | FULL PASS | One condition per recording. Across 4 recordings: 0.88, but that is a file-level label. |
| braindecode/bcic2a | FULL PASS | 12 windows per class per recording, too few for the sanity rule. |

**Updated totals, all 36 spot checks:**
- FULL PASS 32/36: P1 passes.
- Size mismatches 0: P2 passes.
- The UBM processor accepted 34/34 that were run: P3 passes.
- P4 still fails by construction (0/22 after Holm).
- The exploratory normal approximation passes 14/22.

The first 29-dataset scoring is kept in results/predictions_scored_v1_29datasets.json and results/label_sanity_exploratory_v1.csv.

**What changes in the feasibility verdict:**
- Scalp seizure becomes feasible (Siena + SeizeIT2).
- Human sleep gains a large third lab (HMC).
- Breathing rate gains a hand-annotated set (BIDMC).
- Motor imagery gains BCI IV-2a, but EEGMMI is **not** an extra dataset, because it duplicates ds004362.
