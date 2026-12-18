# 01 Pre-flight (checklist v2/v3 from "CHECK dataset pre-flight list"), done before hashing

All steps read metadata or one night per lab. Nothing below compares UBM with HAND. Raw output: results/preflight_one_night_per_lab.json, results/preflight_log.txt, results/s3_*.tsv.

## 0. Shelf, hosts, licences
| lab | source | host | licence (checked 2026-12-16) | on known_bad? |
|---|---|---|---|---|
| BOAS (Bitbrain, Zaragoza, ES) | OpenNeuro ds005555 acq-psg | s3.amazonaws.com/openneuro.org | CC0 (dataset_description.json) | listed only for traps: use `stage_hum` not `stage_ai`, split by person (128 nights / 100 people), code 8 = disconnected. All handled. |
| HMC (Haaglanden MC, The Hague, NL) | HF dronefreak/HMC-Sleep-Staging, data/ shards | huggingface.co (approved mirror) | CC BY 4.0 on the card, and the original PhysioNet LICENSE.txt (CC BY 4.0) is shipped in original/. Non-commercial research is allowed. | Traps: use the data shards, not the samples file; two low-pass settings (83 at 35 Hz, 68 at 128 Hz). Handled (common 35 Hz LP + kill test). |
| ZAN (Chongqing, CN) | OpenNeuro ds007181 acq-PSG | S3 | CC0 (README + dataset_description.json) | Not on known_bad. In second_dataset_pairs as a starred pair with BOAS. Clinical cohort (zoster neuralgia vs controls): stages only, no group claims. |
| SURREY (Surrey CRC, UK) | OpenNeuro ds005207 acq-PSG | S3 | CC0 | Trap: stages are in `acq-PSGScoring_events.tsv`, column `staging`. Handled. |
| ~~Sleep-Accel~~ | HF dronefreak/Sleep-Accel | huggingface.co | ODC-By 1.0 (card): allowed | **Not usable for this test: it has no EEG.** It holds Apple Watch acceleration and heart rate with PSG stages. A 5-stage EEG staging lab can't be built from it. See preregistration §0 (design change D0). |

No blocked host is needed. No registration form is involved.

## 1. Identity
- BOAS: full-night PSG, F3 F4 C3 C4 O1 O2 all referenced to M1, plus one EOG (bipolar, or EOGL/EOGR vs M1) and bipolar chin EMG, 256 Hz. 128 nights from 100 people (pid in participants.tsv). Human consensus of 3 scorers (AASM).
- HMC: 151 clinical PSGs (patients referred for sleep disorders), F4-M1 C4-M1 O2-M1 C3-M2, E1-M2 E2-M2, chin EMG, 256 Hz. Scored by sleep technicians (AASM).
- ZAN: 59 PSG nights at 1024 Hz, 19 EEG to contralateral mastoid, E1-M2 E2-M2, chin bipolar. Majority vote of 3 scorers (AASM, "N3 includes former N4").
- SURREY: 20 nights, EEG to contralateral A1/A2 (stored at 256 Hz in EEGLAB; channels.tsv says EEG sampled at 128 Hz), EOG, chin EMG. Manual scoring, codes 1 W, 2 REM, 3 N1, 4 N2, 5 N3, 6 A, 7 movement, 8 artefact, 9 unscored.
- Duplicates: none of the four is a re-upload of another.

## 2. Labels
- BOAS `stage_hum` codes are undocumented in the sidecar. Decoding rule 0 W, 1 N1, 2 N2, 3 N3, 4 REM (8 = PSG disconnected, dropped). Evidence from sub-1: code 3 has 11.2 slow waves per epoch at F4 vs ≤1.2 for every other code, and the lowest O2 alpha. Code 4 has low chin EMG (−1.05 vs +2.6 for code 0) and the fewest spindles. Code 0 has the highest EMG and lies at the start and end of the night in 4 of 5 nights checked. This matches the CHECK home-turf use of 0-4.
- ZAN: W/N1/N2/N3/REM strings (N4 merged by the authors). SURREY: numeric key documented in task-sleep_acq-psgScoring_events.json. HMC: W/N1/N2/N3/R.
- **R&K merge rule (recorded before hashing):** any N4 label (in any lab) maps to N3. None of the four EEG labs actually uses N4 (ZAN states N4 is already merged into N3). The rule would only have mattered for Sleep-Accel, which is dropped.
- Labels vary within every night (5 stages per night), so recording identity can't carry the label.
- Per-stage counts on one night per lab (W/N1/N2/N3/REM): BOAS 200/57/398/172/87, ZAN 39/148/570/109/167, SURREY 681/110/402/142/99, HMC 151/109/430/23/141. Every night has epochs of all 5 stages.
- No `boundary` or `discontinuity` markers. The onsets are 30-s contiguous epochs.

## 3. Files
- Header-vs-payload: BOAS sub-1 EDF 154,652,160 bytes = header + records × samples × 2 (OK). ZAN sub-02 428,784,296 (OK). SURREY sub-001 .fdt 661,585,920 = n_times × nchan × 4 (OK). HMC: the mirror states every EDF was checked against SHA256SUMS and rebuilt identically from the Parquet rows. The recordings table carries the EDF sha256.
- Every later download is size-checked against the S3 listing / HF metadata, and EDFs are header-checked again in the runner.

## 4. Channels
- Shared set: F4, C3, C4, O2 (all four labs have them). They map to standard_1005 positions after stripping the reference suffix.
- Reference mismatch (artefact-hunter note): BOAS references everything to M1, so its C3 is ipsilateral (C3-M1). The other labs use contralateral C3-M2/C3-A2. This is a true lab difference that neither UBM nor HAND can undo. It's recorded as a nuisance, and the leave-one-lab-out design keeps it from being learned as a shortcut to the label.
- EOG harmonised to one bipolar signal (E1−E2, or BOAS's own bipolar EOG). EMG is one bipolar chin channel analysed only in 10-35 Hz, a band every lab records unfiltered.
- The processor got 7-12 h nights (well over 33 s). Processor input after robust scaling is finite in all 4 dry runs.

## 5. Design
- Units: nights from different people. BOAS 100 people (first night per pid), HMC 151, ZAN 59, SURREY 20. The smallest held-out lab (SURREY) has exactly 20 units, at the checklist minimum.
- Second datasets come from second_dataset_pairs_v3 (BOAS↔ds007181 ★, HMC ★, Surrey SC). All four labs are independent.
- Boring twins can be computed on these files (see preregistration §2).
- Licences recorded above. No diagnosis claims: HMC (patients) and ZAN (neuralgia) contribute stage labels only.

## 6. Dry run
- build.py --dry on one night per lab: all arrays have the right shapes and are finite. Peak RAM was 2.8-5.5 GB (ZAN's 1024 Hz file is the largest). About 35-55 s per night of fixed cost.
