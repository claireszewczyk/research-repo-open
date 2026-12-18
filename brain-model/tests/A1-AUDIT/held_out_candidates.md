# Public datasets outside UBM pretraining (A1)

**How "outside" was checked.** A dataset counts as outside if it is absent from both:

- the released configs (universal-brain@8bb91c7 / pip 0.1.1, `configs/*.yaml`);
- NeuralBench's full list of the 526 studies in UBM pretraining (`neuralbench/plots/_models.py` L437-557, neuralbench 0.5.0 / neuroai@0981f07).

The released v0.1 checkpoints used a subset of those 526, so absence from the list is definitive.

There are two strengths of "outside":

- **Named:** NeuralBench names the dataset as a task's *primary* dataset, and the paper says those are left out of pretraining whole: "the datasets of 95 of the 132 scored task-device pairs are left out of the pretraining corpus" (paper p. 4, Sec. 2).
- **Absent:** the dataset appears nowhere in UBM's sources.

**About dates.** No source states a pretraining cutoff date. The newest OpenNeuro accession in the 526-study list is ds008894. The newest in the HF config's fNIRS frames is ds008798. So release date alone can't prove a dataset is clean; the list check above is the real test. The dates below are each dataset's OpenNeuro `CHANGES` last-modified time on S3.

Every OpenNeuro entry was reached on https://s3.amazonaws.com/openneuro.org/ (dataset_description.json read on 2026-12-18).

## (a) Sleep staging with expert labels

| dataset | outside how | licence | CHANGES modified | notes |
|---|---|---|---|---|
| BOAS ds005555 (Bitbrain) | absent | CC0 | 2026-08-31 | PSG + headband, human-consensus stages. Already in S2/S4 |
| Surrey cEEGrid ds005207 | absent | CC0 | 2024-06-01 | PSG + ear-EEG. Already in S2/S4 |
| ZAN ds007181 | absent | CC0 | 2026-01-16 | Clinical cohort (zoster neuralgia); stages only |
| EESM19 ds005185 | absent | CC0 | 2025-01-29 | Scalp PSG + ear-EEG, 20 subjects. S3 uses it |
| EESM17 ds004348 | absent | CC0 | 2024-09-23 | 9 people, arousal labels too |
| ds006695 forehead-patch sleep | absent | CC0 | 2025-09-20 | Used as probe training in R2-38/R3-80; check scoring per night |
| Sleep-EDF (Kemp2000Analysis) | **named** (NeuralBench sleep_stage primary) | ODC-By 1.0 | n/a | physionet.org is blocked. HF copies exist (e.g. `wbxlala/sleep_edf_*`, `iatosh/SleepEDF-V-Dataset`, ODC-By tags) but they're third-party mirrors, not on the approved list. the project owner's call |
| **Do not use as clean:** HMC (Alvarez2022Haaglanden) | IN pretraining | CC BY 4.0 | | eeg.yaml L106. Every night |
| **Do not use as clean:** PhysioNet 2018 challenge (Ghassemi2018You) | its unlabelled half is IN | | | eeg.yaml L95-99 |

## (b) Eyes open/closed or rest-state EEG

| dataset | outside how | licence | CHANGES modified | notes |
|---|---|---|---|---|
| ds004148 test-retest rest/cognitive | absent | CC0 | 2022-06-13 | Eyes closed/open + tasks. Used in W6 |
| ds003478 Arizona depression rest | absent (NeuralBench names it Cavanagh2019Multiple, only as a secondary of an unvalidated task) | CC0 | 2021-01-18 | Used in S2. Same lab's Grundler2009Task and Cavanagh2019Erps ARE in pretraining |
| ds005305 France rest (RS_EC/RS_EO in one file) | absent | CC0 | 2024-07-04 | S3 |
| ds007823 Cuba COVID-cohort rest | absent | CC0 | 2026-06-19 | S3. Use eye-state labels only |
| ds005385 Getzmann lifespan rest | **named** (NeuralBench age/sex primary, Getzmann2024Resting) | CC0 | 2025-05-05 | EyesClosed/EyesOpen sessions. The strongest "named" candidate here |
| **Do not use as clean:** EEGMMI ds004362 (baseline runs are eyes open/closed) | IN (Schalk2004Bci2000, eeg.yaml L127) | | | |

## (c) Multi-task fMRI with fMRIPrep or CIFTI derivatives

| dataset | outside how | licence | CHANGES modified | derivatives (checked) |
|---|---|---|---|---|
| ds000009 generality of self-control | absent | PDDL 1.0 | 2020-08-21 | fsLR-91k CIFTI on openneuro-derivatives (`fmriprep/ds000009-fmriprep/.../space-fsLR_den-91k_bold.dtseries.nii`) |
| ds001242 arousal, younger/older | absent | PDDL 1.0 | 2019-06-06 | fsLR-91k CIFTI on openneuro-derivatives |
| ds001748 LTM retrieval, children/adolescents | absent | CC BY-SA 4.0 | 2019-03-18 | fsLR-91k CIFTI on openneuro-derivatives |
| AOMIC PIOP1 ds002785 / PIOP2 ds002790 / ID1000 ds003097 | absent | CC0 | 2020-07-21 / 2024-01-19 / 2025-12-03 | fMRIPrep in `openneuro.org/<ds>/derivatives/fmriprep` (MNI volumes + surfaces; no fsLR CIFTI tree on openneuro-derivatives) |
| MDTB ds002105 (King2019Functional) | **named** (NeuralBench cognitive_state primary) | CC0 | 2020-05-10 | no fMRIPrep tree found on openneuro-derivatives; raw only |
| IBC ds002685 (Pinho2018Individual) | **named** (fmri.yaml L119: NeuralBench primaries "stay out of both") | CC0 | 2021-01-25 | no derivatives found on either bucket |
| **Do not use as clean:** UCLA CNP ds000030 | IN (fmri.yaml L235-239; only NeuralBench test+val participants held out) | | | |
| **Do not use as clean:** StudyForrest ds000113, TCP ds005237 and the 46 OpenNeuro accessions | IN (fmri.yaml L213-262) | | | |

Hugging Face: apart from the HMC mirror (in pretraining) and the third-party Sleep-EDF copies, I found no HF dataset here that is cleaner than its OpenNeuro original.
