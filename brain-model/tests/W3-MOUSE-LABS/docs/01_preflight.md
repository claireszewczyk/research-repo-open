# Pre-flight (CHECK dataset pre-flight checklist, steps 0-6)

Done before the pre-registration was hashed. Nothing here scores a model or shows an effect size.

## Primary: ds006366 MSSV (Mouse Sleep Staging Validation)

| Step | Check | Answer |
|---|---|---|
| 0 | On the shelf? | Yes. `datasets.csv` row ds006366 and `second_dataset_pairs.md` (★ pair with ds006269). `known_bad.md`: "stage key undocumented, decoded 1=W, 2=NREM, 3=REM, 4=?, 80.3% vs an 80% bar". This is a LAB caveat, not a bar to use. |
| 0 | Host | `s3.amazonaws.com/openneuro.org` (official public bucket). openneuro.org itself is blocked and was not used. |
| 1 | Modality | EEG + EMG in `sub-*/eeg/*.edf`, 4-s scored epochs in `*_events.tsv`. |
| 1 | Who labelled | Human expert scorers at each of the 5 contributing labs (dataset description: "recordings and sleep scores were collected" from participating labs). It is not an algorithm. |
| 1 | Duplicate id? | No duplicate in `duplicate_names.json`. |
| 2 | Label column and codes | `stage` column, codes {1,2,3,4} only (no other codes in any of the 148 files). Key from round 2's label-only decoding: 1=W, 2=NREM, 3=REM. Code 4 (unscored or artefact) is dropped and treated as a "different label" for transition flags. |
| 2 | Labels vary within a recording? | Yes, every file has at least 5 label changes. Classes are not separate files. |
| 2 | Onsets inside recording | n_epochs × 4 s equals the recording length exactly in all 148 files. |
| 2 | Gap markers | All files are EDF+C (continuous). There are no EDF+D files. |
| 3 | Sizes | All 403 objects match the S3 listing (0 mismatches). |
| 3 | Header vs payload | header + n_records × samples × 2 equals the file size in all 148 EDFs. |
| 3 | Flat or NaN | Middle 60 s of EEG1/EMG in 2 files per lab: no flat channels and no NaNs (`results/preflight_mssv_signal.tsv`). |
| 4 | Channel positions | Single mouse EEG screw (EEG1) has no real 10-20 position. A declared position is pre-registered (Cz) and swept over 8 positions as a kill test. |
| 4 | ≥ 33 s continuous | Recordings are 3 h (lab_4) to 72 h (lab_1). Each recording is processed whole and separately. |
| 4 | Sampling rate vs label or site | 128 Hz in every lab, so rate cannot leak site. **Channel sets differ by lab** (EEG1+EMG / +EEG2 / +EEG2-4). Only EEG1 and EMG are used, so this cannot leak. **Amplitude differs strongly by lab** (EEG SD 19-212 µV in the spot check), so raw level fingerprints the lab. Handled by leave-one-lab-out, a level-free HAND variant, and the site-fingerprint test. |
| 5 | Units | 92 mice in 5 labs (10/17/32/27/6). Held-out unit = lab. All 92 mice are scored, each when its lab is held out. |
| 5 | Second dataset | ds006269 Syngap1 rats (different species, lab and device). **It has no expert sleep scoring.** Only round 2's accelerometer-immobility proxy is available (sleep-likely vs quiet-wake-likely, 2 classes). No other rodent set with expert 3-state scoring is reachable: OpenNeuro has none besides MSSV (`datasets.csv`), Hugging Face searches for mouse/rat/rodent sleep found none, and api.dandiarchive.org is blocked by this environment's network settings (by-hand item). |
| 5 | Boring twin computable? | Yes: band powers, EMG RMS, level and fine spectrum are computable on every window. |
| 5 | Licence | ds006366 CC0. ds006269 CC0. UBM weights CC BY-NC 4.0 (non-commercial research only). Animal data, no human subjects. |
| 6 | Dry run | Synthetic mouse through `build_mouse.py`, and synthetic arrays through `analysis.py` with 3 null reps: OK. Real build on sub-001 (lab_1) and sub-011 (lab_4): shapes (600,1,1600) and (600,2,1600), embeddings finite with SD > 0 for UBM, PERM and the 2-channel readout. No labels were scored. |

## Second dataset: ds006269 Syngap1 rats

- S3 listing: 24 rats with ses-01. Each `.eeg` payload is about 2.9 GB, float32, 33 channels at 1 kHz (32 skull EEG + 1 accelerometer). The `.vhdr` headers were downloaded. Units are 0.1 µV per count.
- Licence CC0. Genotype (HET vs WT) is not used, and nothing is claimed about it.
- `known_bad.md`: sub-06 ses-01 is `task-test`, so the file name is read from the header. Round 2's immobility rule left 6 of 12 rats usable. It is applied unchanged to all 24 rats here.
