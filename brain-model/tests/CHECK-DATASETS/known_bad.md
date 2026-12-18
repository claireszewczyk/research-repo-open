# Known bad: datasets and hosts that broke or bent past tests

Sources:
- Every past run's README, verdict and deviations file in "UBM discovery round 2 parallel", plus the idea scout's feasibility.md and hosts_checklist.md. Full extraction with Drive file ids: results/drive_mining.md.
- This check's own S3 survey and spot checks, marked [this check].

Categories:
- **ID**: the dataset is not what its title or our idea assumed.
- **LAB**: the labels are missing or don't mean what we thought.
- **TRUNC**: files are truncated, missing or broken on S3.
- **LEAK**: a nuisance variable carries the label.
- **HOST**: the host is blocked, returns 403 or needs registration.
- **SMALL**: too few usable subjects.

## A. Datasets: do not use for the stated purpose

| id | category | what is wrong | hit by |
|---|---|---|---|
| ds003570 | ID, TRUNC, LEAK | This is passive chord listening (an oddball task), not performance. "Improvisation" is a group label. 10 of 40 uploads are truncated: .set files fail to load, and the .fdt holds fewer samples than pnts. Group is confounded with sex (sex alone gives AUC about 0.79). | W2 76 |
| ds008427 (gamelan MoBI) | HOST, ID | Objects are listed on S3 but return 403 AccessDenied (only dataset_description.json is readable). It is composed repertoire anyway, with no improvisation label. | W2 76 |
| ds003059, ds006072 | ID | fMRI only. There is no EEG or MEG, and no fsLR CIFTI for UBM's fMRI input. | 87 |
| ds004577 (infant EEG) | ID | Only 1 of 103 first sessions has an eyes_open event. It is mostly eyes-closed or sleep, not infant wake. Eyes-open segments last 24-33 s, which is under the processor's 33 s minimum. | 87 |
| ds006695 (UCSD forehead patch) | ID | Only a 3-electrode forehead patch. The 33-channel PSG is not released. Positions do not exist on a scalp cap, and the patch picks up eye movement. | R3-46, R3-80, 89, 85 |
| ds004040 (trance channeling) | LAB, ID | Rating IDs 101-113 cannot be confirmed to map to sub-001..013. The "rest" blocks are guided imagery. There are no EMG or EOG channels, DC offsets reach about 14 mV, and blocks run longer than stated. | R3-46 |
| ds005620 (Oslo propofol) | ID | There is no continuous induction or emergence, only separate 5-minute files. One file is about 27 s, too short for the processor. | 85 |
| ds004541 (propofol endoscopy) | TRUNC, LAB, SMALL | sub-11's two sessions are byte-identical with no LOC/ROC markers. channels.tsv marks good channels bad and the reverse. No drug concentration is logged. n = 7. | 85 |
| ds003029 (UMF centre) | TRUNC | The UMF ictal .eeg files are truncated on S3: umf002's file is 690,980 bytes, about 1.3 s, while its markers sit at 87 s and 138 s. Only umf001 is intact. A quarter of runs have no seizure-offset marker. | W2 70 |
| ds004100 (HUP) | LEAK | Ictal and interictal recordings are separate files, so per-file scaling and recording identity can carry the label. | W2 70 |
| ds004572 (hypnosis) | TRUNC, LEAK | sub-52 has only trials 1 and 4 on S3. True and sham arms differ in eye state (blinks and alpha). | 89 |
| ds006437 (LIGHT hypnotherapy) | LAB, SMALL | No sham, and the baseline is eyes open. 9 people × 3 visits. | 89, R3-46 |
| ds001787 (meditation) | SMALL, LAB | Depth ratings sit only in logs under code/, with inconsistent names. Only 9 people were usable. One extra marker in sub-001 ses-01. | W2 48 |
| ds006890 (macaque wireless ECoG) | LAB, LEAK | No accelerometer, and EXT01 is flat. About 17% of windows contain wireless interpolation. The rest run comes before the task run on 93% of days. Movement windows are contaminated by reward-eating EMG. | W2 77 |
| ds004473 (OHSU sEEG) | ID | Contacts are 8-53 mm from hand cortex, so every method sits at chance. Channel names disagree between files ("LTP 1" vs "LTP1"). | W2 77 |
| ds004770 (WSU ECoG) | LEAK | Rest is a separate recording, so recording identity carries the label. Annotation times are rounded to 1 s. | W2 77 |
| ds003838, ds006848 | LAB | PPG and ECG are present but there is no breathing channel. Both come from the same lab. | idea17 |
| ds003592 (Ithaca) | TRUNC | Four recordings are about 30 s (1,500 samples). Only site 1 has usable physiology. | idea17 |
| ds002094 (TMS-EEG) | LAB | No sham. Pulse intensity and site are not in the events file. | R3-80, scout |
| ds008037 (Monash TMS) | LAB | The "control" is TMS over the shoulder at lower intensity, not sham. One duplicated pulse event. | R3-80 |
| ds004120 sub-04 ses-01 | TRUNC | All 70 EEG channels are flat (zeros). | scout |
| ds004118 (BCIT) | format | 266 channels named A1..., which needs the biosemi256 montage. Same consortium as ds004120, so it is not an independent second dataset. | scout |
| ds005555 BOAS | LAB, LEAK | The headband `stage_ai` is AI-scored (-2 = unscored); human stages are in the acq-psg events (`stage_hum`). 128 nights come from 100 people, so split by person. Code 8 means PSG disconnected. The PSG has only F3, F4, C3, C4, O1 and O2. Chin EMG does not separate REM. | R3-61, R3-80, 89, scout |
| ds006366 MSSV (mouse) | LAB | The stage key is undocumented. It was decoded from labels only (1 = W, 2 = NREM, 3 = REM, 4 = ?), with 80.3% agreement, against an 80% bar. No spindle labels. | round 2 |
| ds006269 (Syngap rats) | format, LAB | sub-06's file is task-test, not task-rest; this looked like truncation but was a 404. The immobility rule left only 6 of 12 rats. | round 2 |
| ds004784 (phantom) | format | No Fp1 channel. About 5 minutes per condition. | round 2 |
| HF ivangtorre/dclde2027-cuts | LEAK, HOST | 12 sample rates (16-256 kHz) track provider and therefore ecotype, and stay decodable after resampling (AUC 0.95-0.998). No background class. Anonymous downloads hit HTTP 429 after about 6,000 files. | W2 4 |
| HF DORI-SRKW/DORI-Orcasound | LEAK | Resident and background segments mostly come from different hydrophones. Annotation columns hold observers' names. | W2 4 |
| HF bens-bots/marrs reef | LEAK | Within a country, site equals label. The effect tracks date block. Shard files share names across configs and overwrite each other. | R3-1 |
| HF mikulrai/coral-reef-bioacoustics | SMALL | 68 one-minute clips in total. The card's sample rate differs from the brief. | R3-1 |
| HF qsimeon/celegans_neural_data | SMALL, LEAK | One label per worm (n = 40). RIS and ALA neurons leak the label. The "second set" is from the same lab. | R3-61 |
| HF AI4EPS/quakeflow_nc (1993-2003) | LEAK | Only short-period instruments, while SC is broadband, so NC-to-SC "transfer" is an instrument contrast. About 85% of traces are Z-only with zero-filled components. Magnitude types are mixed. UBM features track SNR (R² 0.96). | R3-12 |
| HF bsebench Aalborg / HUST / HNEI | SMALL, LEAK, ID | Aalborg has 3 cells and a label-parser bug. In HUST, duration and cycle count encode state of health. HNEI is a relaxation study with no ageing. | idea30 |
| HF alvgaona/heart-sounds `springer` | LAB | Segmentation only, with no normal/abnormal label. | scout |
| ds004465 (pigeon fMRI) | ID | REM bouts are shorter than one TR. | scout |
| ds008446 (finger MI) [this check] | format | events.tsv has 463,873 rows for one run, one per trigger sample. It collapses to 227 events. A naive parser stalls. | spot check |
| ds005207 (Surrey PSG) [this check] | LAB | The PSG events.tsv holds only "Start". Stages are in a separate `acq-PSGScoring_events.tsv`, column `staging`, with zero durations. | spot check |
| ds003876 [this check] | format, LEAK | The EDF says "POL ABT1" where channels.tsv says "ABT1", so channel types are not applied and iEEG loads as "eeg". Asleep vs awake is a file-level label. | spot check |
| ds003392 (MEG) [this check] | format | Raw MaxShield/IAS fif. MNE refuses it without allow_maxshield. UBM needs all 306 sensors. | spot check |
| ds004745 (SSVEP) [this check] | format, SMALL | Channels are named "1".."8", so there are no positions. n = 6. | spot check |
| ds007823 = ds008082 = ds009198 [this check] | duplicate | The same 173-subject dataset under three ids. Contains EDF discontinuities. Never use two of them as "two datasets". 11 other id groups also share names (results/duplicate_names.json). | survey |
| ds004148 EO/EC [this check] | LEAK | EO and EC are separate files, so within-file balanced accuracy is 1.0 and recording identity alone separates them. | spot check |
| ds000117 (MEG faces) [this check] | size | Every task run is 860-885 MB. | spot check |
| 13 "EEG/MEG/sleep" titles with no ephys folders [this check] | ID | e.g. ds000116, ds002739, ds005346, ds007327, ds003838 (see results/title_modality_traps.json) | survey |

## B. Hosts

| host | status | what it would unlock |
|---|---|---|
| s3.amazonaws.com/openneuro.org | OK (listing and downloads at 20-100 MB/s; one stream sometimes ~3 MB/s) | 2,586 datasets: 600 EEG, 88 MEG, 86 iEEG [this check] |
| openneuro-derivatives / fcp-indi / dandiarchive S3 buckets | the bucket root answered 200 to one HEAD [this check]; not otherwise used | DANDI via S3 might work without api.dandiarchive.org. Not tested further: the proxy asks us not to sweep hosts. |
| huggingface.co | OK. Anonymous throttle, with HTTP 429 after about 6k files. Gated sets need a token. | braindecode, quakeflow, reef, orca and more |
| pypi.org, github.com, raw.githubusercontent.com | OK | code only |
| openneuro.org (website/API) | blocked | nothing that S3 doesn't already give |
| physionet.org | blocked | Sleep-EDF, CHB-MIT, EEGMMI, eegmat, HMC, Siena, BIDMC, apnea, PTB-XL, heart sounds |
| zenodo.org | 403 / "unusual traffic" | DMT EEG (zenodo 3992359), Gravity Spy labels, fungal spikes, many BCI sets |
| figshare.com, osf.io | refuse | lucid-dream EEG, freediving, misc |
| data.mendeley.com | refused | hypnotizability EEG |
| bnci-horizon-2020.eu, www.bbci.de | refused by proxy [this check] | BCI Competition and BNCI motor-imagery sets |
| dataverse.harvard.edu, nemar.org, isip.piconepress.com (TUH), brainsignals.de | refused by proxy [this check / audit] | TUH EEG corpus, NEMAR |
| eegdash.org, ncbi.nlm.nih.gov, f1000research.com | blocked | dataset index, paper texts |
| download.pytorch.org | blocked | torch CPU wheels (PyPI works instead) |
| kaggle.com, xeno-canto, PeMS, IEEE DataPort | need registration | beehive audio, bat calls, traffic, jazz-improvisation EEG |

## C. Hugging Face mirrors of blocked hosts (approved by the project owner on 2026-12-16)

These are third-party re-uploads, on huggingface.co, of data whose home host is blocked here. They were withheld at first, and the project owner approved their use on 2026-12-16. Each was spot-checked afterwards with a dedicated reader (code/mirrorcheck.py). Licences are ODC-By or CC BY.

| mirror | what it really is | traps |
|---|---|---|
| dronefreak/HMC-Sleep-Staging | HMC PSG sleep. The `samples` file is 60 epochs picked by the uploader (12 per stage across 26 recordings). Full data is in data/ shards (19 × ~0.8 GB). 256 Hz; bipolar names such as "EEG F4-M1". | The samples file is class-balanced by design, so use the data shards for any real test. Names need stripping for positions. **Two filter settings** (card): 83 recordings low-passed at 35 Hz, 68 at 128 Hz, so features above 35 Hz track the filter setting. Hold it fixed or stratify by it. |
| dronefreak/EEG-Motor-Movement-Imagery | PhysioNet EEGMMI, 160 Hz, 64 ch. Labels: left_fist, right_fist, both_fists, both_feet, rest. Imagined vs executed is in `condition`. | **This is the same data as OpenNeuro ds004362**, so it is never a "second dataset" for it. Left vs right fist band power in one subject was 0.54 (null 95th 0.60): weak in one subject, as expected for MI. |
| dronefreak/Siena-Scalp-EEG | Siena scalp seizures, 14 patients, 512 Hz, standard 10-20 names. | The `samples` file holds uploader-picked 10-s windows (seizure onset vs background), which are too short for the processor alone. Use the per-patient data shards. |
| dronefreak/BIDMC-PPG-Respiration | 53 ICU records × 8 min at 125 Hz (RESP, PLETH, ECG leads), with breath annotations. Breathing rate ranges 6.0-24.6 /min, median 17.6. | ICU patients; no clinical claims. Continuous target. The original zip is also in the repo. |
| dronefreak/Sleep-Accel | Apple Watch accelerometer + heart rate with PSG stages, 31 people. | **Old R&K scoring:** N4 appears next to N3, plus "unscored". 10,101 of 37,312 rows (27%) fall outside the PSG window. The accelerometer is irregularly sampled and must be resampled before UBM. |
| braindecode/arithmetic_zyma2019 | PhysioNet eegmat (mental arithmetic vs rest) at 200 Hz, in windowed zarr. | **One condition per recording** (recording_0 = all "0", recording_1 = all "1"), so the label is a file label and recording identity can carry it. |
| braindecode/bcic2a | BCI Competition IV-2a, 4-class motor imagery, windowed. | Only 12 windows per class per recording. |

Not spot-checked, but presumably usable on the same terms: dronefreak/Apnea-ECG, maia-grupo25/sleep-edfx-data (Sleep-EDF; no licence on the card), braindecode/physionet and braindecode/chbmit. Check each card's licence before use.

## D. Licence audit of Hugging Face repos (2026-12-16, requested by the project owner)

Each repo's card licence tag, the licence files inside it, and the original source's licence where a reachable host states it: OpenNeuro dataset_description.json, or the original LICENSE file shipped in the repo. physionet.org, bnci-horizon-2020.eu and the ISRUC site are blocked, so for most PhysioNet-derived mirrors only the card's word is available. Full columns are in datasets.csv (`licence_hf_card`, `licence_original`, `licence_original_source`, `licence_flag`). Script: code/add_licence.py; raw: results/licence_audit_raw.json.

**Every licence found allows non-commercial research.** The problems are missing licences, contradictions and no-derivatives terms:

| repo | problem | what to do |
|---|---|---|
| braindecode/arithmetic_zyma2019 | No licence ("unknown"); original (PhysioNet eegmat) not reachable | **Use dronefreak/EEG-Mental-Arithmetic instead** (same data, ODC-By on its card). |
| braindecode/isruc-sleep | No licence; ISRUC site not reachable | Do not use until clarified. Sleep has enough clean sets without it (BOAS, ds007181, Surrey, HMC). |
| braindecode/chbmit, bcic2020-3, faced, mdd_mumtaz2016 | No licence; originals not verifiable here (mdd is also a diagnosis set, so out of scope) | Do not use. |
| braindecode/physionet | No licence on the card | Same data as ds004362 (CC0 on OpenNeuro). **Use ds004362 directly.** |
| braindecode/bcic2a | No licence on the card. The original BCI IV-2a is CC BY-ND 4.0 per BNCI (quoted second-hand), so this windowed copy is itself a derivative of no-derivatives data | Research use is OK. **Don't redistribute derived data** (embeddings or re-cut windows). |
| raei/Brunner-2008 (BCI IV-2a) | CC BY-ND 4.0 | Same as above. |
| dronefreak/BIDMC-PPG-Respiration | Card says ODC-By, but the repo's own LICENSE.txt says "modified PhysioNet files" under PhysioNet's modified-data terms, and the data are MIMIC II-derived | **Check PhysioNet's terms by hand before publishing anything.** Fine for exploratory research meanwhile. |
| Belykh-Lab/hup-multi-center-cleaned-combined-ieeg | The tag says CC BY-SA 4.0 and the text says CC BY 4.0 | Treat as CC BY-SA. Or use HUP from ds004100 (CC0). |
| Terrycz/ECOG-ds005574, 247-ECoG/Podcast | No licence on the mirror | Use OpenNeuro ds005574 (CC0) directly. |
| ThomasTheMaker/ptb-xl-ecg | No card tag; the repo LICENSE.txt is CC BY 4.0 | OK; cite the original. |
| Omni-iEEG/Omni-iEEG, SamLegion888/AJILE12-ECOG-POS, maia-grupo25/sleep-edfx-data, Competetor/cattle_accelerometer_data | No licence anywhere | Do not use until clarified. |
| geodynamic-array-lab broadband seismic | CC BY-NC-SA 4.0 | OK for this project (NC). Derived data must be shared under the same licence. |
| cangyeone/SeismicX-Cont-mini | Custom layered terms for non-commercial research | OK. Read LICENSE_CLARIFICATION.md first. |

**Clean (licence present and fine for non-commercial research):**
- dronefreak/HMC-Sleep-Staging and dronefreak/Siena-Scalp-EEG: CC BY 4.0, with the original licence file shipped in the repo.
- dronefreak/EEG-Motor-Movement-Imagery: ODC-By; the same data is CC0 on OpenNeuro.
- dronefreak/Wearable-Exam-Stress: ODC-By, with the original file.
- These state their licence on the card only, with no original file available to check against:
  - dronefreak/EEG-Mental-Arithmetic, Sleep-Accel, Wrist-PPG-Exercise, Apnea-ECG and MIT-BIH-Arrhythmia (ODC-By)
  - PPG-DaLiA and Twu31/ssvep (CC BY 4.0)
  - NeuroTec/SWEC (CDLA-Permissive-2.0)
  - rockerritesh/accelerometerData (MIT)

**OpenNeuro:** 151 of the 784 OpenNeuro rows have no License field in dataset_description.json. OpenNeuro's default is CC0, but confirm before publishing. These are flagged in `licence_flag`.

The weights themselves are CC BY-NC 4.0, so the whole project stays non-commercial regardless of data licence.
