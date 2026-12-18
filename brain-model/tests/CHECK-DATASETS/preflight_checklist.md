# Pre-flight checklist (paste into every future test prompt)

Do these in order, **before** hashing the pre-registration. Each step only reads metadata or a single file; none of them shows you an effect size. Record every answer in `docs/01_preflight.md`. If any step fails, swap the dataset or change the question before you register. Do not register first and patch afterwards.

## 0. Is it on the shelf?
- [ ] Look the dataset up in `datasets.csv` and `known_bad.md` (CHECK dataset pre-flight list). If it appears in known_bad.md for the purpose you want, stop.
- [ ] The host must be one that works here: `s3.amazonaws.com/openneuro.org`, `huggingface.co`, `pypi.org` or `github.com`. Blocked hosts (physionet, zenodo, figshare, osf, mendeley, openneuro.org, bnci, TUH) go on the by-hand list. Do not work around them, and do not use a third-party Hugging Face mirror of a blocked host unless the owner has said yes.

## 1. Identity: what is it really? (README, not title)
- [ ] Modality from the S3 layout (`sub-*/eeg|meg|ieeg|func/`), not from the title. fMRI-only ids have been mistaken for EEG before (ds003059, ds006072).
- [ ] The true task comes from the README and the `task-` names in the file names. Did people actually do the thing (perform, sleep, meditate), or only listen to or watch it? (ds003570 "improvisation" is a listening oddball task.)
- [ ] Who did the labelling: a human, an algorithm, or a group label? BOAS headband `stage_ai` is AI-scored; the human stages are `stage_hum` in acq-psg.
- [ ] Is the control condition what you think? (ds004040 "rest" is guided imagery; ds008037's "control" is TMS over the shoulder.)
- [ ] Is it a duplicate of another id? Several OpenNeuro datasets are re-uploads under a new id, for example ds007823 = ds008082 = ds009198. See results/duplicate_names.json.

## 2. Labels: where are they, and do they parse?
- [ ] Open one `*_events.tsv` and name the exact label column and codes. If the codes are undocumented (MSSV stages, ERP CORE numeric codes), write down the decoding rule and its evidence.
- [ ] Check that labels vary **within** a recording. If each class is its own file or run (ds004148 EO/EC, ds004770 rest, ds004100 ictal vs interictal), recording identity and per-file scaling can carry the label, so plan a within-file control.
- [ ] Count events per class per subject on 3 or more subjects, and check that onsets lie inside the recording.
- [ ] Look for gap markers: `boundary` (EEGLAB) and `discontinuity` (EDF+D). They mean the time axis has holes.

## 3. Files: are they whole?
- [ ] HEAD each file you will use and compare Content-Length with the S3 listing size.
- [ ] **Header vs payload.** For EDF/BDF, header bytes + n_records × samples × 2 (or 3) must equal the file size. For EEGLAB, pnts × nbchan × 4 must equal the .fdt size. For BrainVision, read `DataFile=` from the .vhdr (names can differ from the BIDS name), and check that the last event is before the data ends. A listing-size match cannot catch a file that was truncated **at upload** (ds003029 UMF, ds003570).
- [ ] Size outliers: any data file under 5% of the median size for its format is suspect. Ninety-nine of 771 ephys datasets have at least one (datasets.csv `flags`).
- [ ] Open the middle 60 s and look for flat channels (ds004120 sub-04 is all zeros), NaNs, and duplicate sessions (ds004541 sub-11 is byte-identical).

## 4. Channels and UBM compatibility
- [ ] Channel names must map to real positions. Bare numbers ("1".."8", ds004745) give no positions. **BioSemi A1..D32 names silently collide with the 10-05 A1/A2 ear positions.** Use `biosemi64/128/256`, or the electrodes.tsv.
- [ ] Every window the processor sees needs at least 33 s of continuous signal (the 0.1 Hz high-pass). Windowed-only releases (braindecode zarr, 4-s trials) must be concatenated or re-cut.
- [ ] Device type: MEG goes in as `device="meg"`, and iEEG channel types must be seeg/ecog, not "eeg" or "misc".
- [ ] Sampling rate vs label: does the sampling rate, amplifier, or recording site differ between classes? (DCLDE sample rate tracks ecotype; MARRS site equals label.)

## 5. Design: does a fair test exist?
- [ ] Need at least 20 independent units (people, animals or sites) in the held-out split. Count units, not nights (BOAS has 128 nights from 100 people).
- [ ] A matched second dataset (same task, different lab or device) must come from `second_dataset_pairs.md`. Different papers from the same lab are not independent.
- [ ] Name the boring twin (spectral power, amplitude/SNR, duration, recording identity) and check it can be computed on these files.
- [ ] Licence and consent: public, de-identified, licence recorded (CC0 / CC BY / ODC-By; NC is OK for this project). No diagnosis claims, even if the dataset is clinical.

## 6. Dry run, then hash
- [ ] Run the full pipeline on 1-2 subjects (fresh process per file) or on synthetic data. Confirm the shapes, and confirm that the embeddings are finite and not constant.
- [ ] Only now write `docs/preregistration.md`, hash it, and download the rest.
