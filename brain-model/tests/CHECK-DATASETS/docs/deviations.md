# Deviations log

Each entry below was written before the full spot-check results were seen, unless it says otherwise.

1. **Dry-run on real files.** The pipeline was dry-run on two small real datasets (ds004745 and braindecode/bcic2a) instead of synthetic data, because nearly all likely bugs were in reading and downloading. Two bugs were fixed, and neither changes a config or a pass rule:
   - The UBM processor's 0.1 Hz high-pass needs at least 33 s of continuous signal, but the crop was 10 s. It is now a 60 s crop.
   - The zarr metadata path was wrong.

   Both datasets were then re-run cleanly inside the full batch.

2. **Short windowed data (braindecode zarr, npz, parquet rows of a few seconds).** The processor cannot filter a single window that short. To test whether UBM accepts the data, consecutive windows or trials are concatenated to reach 40 s or more. This is logged as a pre-flight lesson: windowed-only releases need concatenation, or a different filter setting, before the standard processor will run.

3. **ds007870 (MEG audiobook).** The audiobook files are about 2.1 GB, which is over the 800 MB cap, so the spot check uses the same dataset's `task-Tone` run. Its labels are tone events rather than speech onset and offset.

4. **ds005555 (BOAS).** The PSG acquisition (`acq-psg`) is checked rather than the headband, because the pre-registered question is whether the labels come from a human or the AI scorer. Both acquisitions share the events layout.

5. **ds008081.** Only the raw recordings are considered; the `derivatives/` copies are excluded.

6. **Label-sanity epoch rules for each dataset** were set from the events.tsv headers already read during the survey (see code/spotcheck.py ON dict), before any payload was opened:
   - ERP CORE-style codes: P3 target when the two digits of the stimulus code match; MMN with 70 = deviant and 80 = standard.
   - ds004100: in-seizure windows vs windows of the same length before onset.

7. **Parallelism.** The batch runs 3 datasets at a time, each in a fresh process. The pre-registration did not mention parallelism, and it does not affect results.

8. **Withheld: Hugging Face re-uploads of PhysioNet data.** This was logged before any of these were downloaded. While reading the idea scout's hosts_checklist.md mid-run, I found that the scout had deliberately not used third-party Hugging Face re-uploads of PhysioNet data, because that "could count as working around the blocked physionet.org", and had left the decision to the owner. My pre-registered list included six such mirrors:
   - dronefreak/HMC-Sleep-Staging
   - dronefreak/EEG-Motor-Movement-Imagery
   - dronefreak/Siena-Scalp-EEG
   - dronefreak/BIDMC-PPG-Respiration
   - dronefreak/Sleep-Accel
   - braindecode/arithmetic_zyma2019 (PhysioNet eegmat)

   None had run yet. All six are now **WITHHELD**, with placeholder result files, and are listed for the owner to decide. braindecode/bcic2a (whose origin, BNCI Horizon, also refused from here) had already run as a 3 MB dry-run. Its result is kept but flagged with the same caveat. It does not count toward the 25 spot checks.

9. **Replacements to keep at least 25 spot checks, all from OpenNeuro S3, added before their results were seen:**
   - ds003029 sub-umf002 ictal: a positive control for truncation detection, because a past run found it truncated.
   - ds005207: Surrey PSG, with human stages.
   - ds005342: motor imagery for sit/stand.
   - ds007558: eyes closed vs open.
   - ds006036: eyes open/closed with photic stimulation.

10. **Header-consistency check added.** Comparing the download with the S3 listing cannot catch a file that was already truncated when it was uploaded, which is how ds003029 failed in W2 70. I added two checks:
    - Expected bytes from the EDF/BDF header (records × samples) or the EEGLAB .set header (pnts × nbchan × 4), compared with the actual payload.
    - Events falling beyond the end of the data, which is how truncation shows up for BrainVision files.

    FULL PASS now also needs both of these checks to be clean. Datasets that started under the earlier script (ds005555, ds006366, ds007181, ds004745) are re-run with the final script.

11. **Two bug fixes made after seeing the first three results (ds004745, ds007823, ds005305).** Neither fix changes a pre-registered rule. Both make the code do what the pre-registration already said.
    - (a) The `classes` filter in the configs was never applied. In block mode, ds007823's "discontinuity" marker became a class. The pre-registration says EC vs EO. Non-class markers now end a block but never become a class. The discontinuity markers themselves are reported as `other_markers`, because an EDF discontinuity means a gap in the recording.
    - (b) `onset_outside_recording` counted EEGLAB "boundary" rows, which can have a slightly negative onset. It now counts only label rows, with a 10 ms tolerance.

    An extra report was also added: how many picked channel names exist in the standard 10-05 montage, and whether names follow the BioSemi A1..H32 style or are bare numbers. BioSemi "A1"/"A2" silently match the 10-05 mastoid positions, so UBM gets wrong positions without any error.

    All datasets that ran before the fix are re-run: ds004745, ds007823, ds005305, ds003061, ds007056 and ds007069.

12. **Fixes after the main batch. These are reading fixes, not rule changes, and were logged before the affected datasets were re-run.**
    - (a) MNE raised on ds003392, a raw MaxShield/IAS fif file. Such files are now opened with `allow_maxshield=True` and flagged.
    - (b) iEEG EDF and BrainVision files load as type "eeg" unless the BIDS channels.tsv types are applied. Those types are now applied. Before this fix, the UBM processor test wrongly failed for ds003876, ds004100 and ds003029.
    - (c) The flat-channel rule used an absolute threshold of 1e-12, which marks every MEG channel flat because MEG is in tesla. It now uses a threshold relative to the median channel SD.
    - (d) ds005207's events have `trial_type` rather than `stage_hum`. My config was copied wrongly from a past run's notes, and the label column now falls back to `trial_type`.

    Re-run: ds003392, ds007870, ds003876, ds004100, ds003029, ds005207 and ds008446. ds008446 left no result file in the main batch, so it gets a solo re-run. ds000117 stays FAIL under the pre-registered rule: every task run is 860-885 MB, which is over the 800 MB cap. That is a size fact, not a defect.

13. **Last harness fixes, logged before these were re-run.**
    - (a) **ds003876:** the EDF names channels "POL ABT1" while channels.tsv says "ABT1", so the channel types were not applied. Names are now matched after stripping "POL/EEG/SEEG/ECOG " prefixes, and the report counts exact-name matches separately.
    - (b) **MEG:** the processor needs all MEG sensors. It failed on ds003392 when I passed 32 channels ("requested bases (95) exceeds good sensors (32)"), so all MEG channels are now passed.
    - (c) **ds005207:** the sleep stages are not in the PSG events.tsv (one row, "Start"). They are in a separate `acq-PSGScoring_events.tsv`, which is now used and recorded as `events_file`.

    Re-run: ds003876, ds003392, ds007870 and ds005207.

14. **ds008446.** Its events.tsv has 463,873 rows for one 20-minute run: one row per trigger sample, not one per event. The spot check stalled on it twice, once in the batch (with no output) and once solo, and both runs were killed. I added a run-length collapse (keep the first row of each run of identical values, or after a gap longer than 0.1 s) for this dataset only, then re-ran it. Logged before its result was seen.

15. **Owner approval, 2026-12-16 (after the first delivery).** the project owner answered "Yes" to using third-party Hugging Face re-uploads of PhysioNet data. The six withheld spot checks were then run with the unchanged final script and the unchanged pre-registered configs:
    - dronefreak/HMC-Sleep-Staging
    - dronefreak/EEG-Motor-Movement-Imagery
    - dronefreak/Siena-Scalp-EEG
    - dronefreak/BIDMC-PPG-Respiration
    - dronefreak/Sleep-Accel
    - braindecode/arithmetic_zyma2019

    braindecode/bcic2a (a BNCI mirror) now counts as well. These results are reported as an addendum, so the first 29-dataset scoring stays visible, and are then folded into the totals.

16. **Mirror readers.** The generic parquet reader in spotcheck.py misread four mirrors, and these failures were in my code, not in the data:
    - It took list-of-string columns (channel names, signal names) as signals.
    - It picked `task` instead of `label` on EEGMMI.
    - It read timestamps as signal on Sleep-Accel.
    - On arithmetic_zyma2019, recording_0 holds only one class, so it could not run.

    I wrote code/mirrorcheck.py with a dedicated reader per mirror, based on each parquet schema and zarr layout. It uses the same rules: size check, label parse, UBM processor on 40 s or more, and 200-permutation band-power sanity. The two "FULL PASS" results from the generic reader (EEGMMI, Sleep-Accel) were also re-run with the dedicated reader, because their label columns were wrong. All six use the mirrorcheck result.

    Differences from the OpenNeuro checks:
    - The HMC and Siena "samples" files are epochs the uploader picked across recordings, so their sanity check is not within one file.
    - Sleep-Accel and BIDMC get a label parse only: the accelerometer is irregularly sampled, and BIDMC's target is continuous.
    Two reader fixes were made after the first mirror pass: Siena joins 5 sample windows to reach 40 s for the processor test, and EEGMMI's sanity subset uses left_fist vs right_fist (the labels carry no 'imag' string; imagery vs execution sits in the `condition` column).

17. **Licence audit, requested by the project owner on 2026-12-16.** This is not part of the pre-registration and changes no spot-check result. For every Hugging Face repo in the table I recorded the card's licence tag, any LICENSE files in the repo, and the original source's licence wherever a reachable host states it (OpenNeuro dataset_description.json, or the original licence file shipped in the repo). I did not use blocked hosts and filled in no forms. Four columns were added to datasets.csv, and the flags are in known_bad.md §D. Three mirrors I had recommended are now flagged:
    - braindecode/arithmetic_zyma2019: no licence. Use dronefreak/EEG-Mental-Arithmetic instead.
    - braindecode/isruc-sleep: no licence.
    - braindecode/bcic2a: derived from CC BY-ND data.
