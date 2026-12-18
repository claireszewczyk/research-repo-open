# Deviations

## Before data (recorded at pre-registration time, also in 04 section 0)

- D1 Montage: 6 channels F3, F4, C3, C4, O1, O2 instead of the brief's 8 (Fp1, Fp2, Fz, Cz, Pz, O1, O2, T7). BOAS PSG has only F3/F4/C3/C4/O1/O2.
- D2 Ratings: ID 101-113 -> sub-001..013 mapping not confirmable from code/trance_bids_export.m. P2 dropped as confirmatory; exploratory only.
- D3 Eyes state unconfirmed (README silent; ncbi.nlm.nih.gov and f1000research.com blocked). Alpha restriction made a required sensitivity analysis.
- D4 ds006695 robustness set dropped: it releases only a 3-electrode forehead patch, no shared channels.

## After pre-registration (before results)

- A1 (04:00 UTC, before any trance score was computed): a 0.5 Hz high-pass (MNE FIR, applied after average referencing) was added to all three datasets in the same way. Reason: the Biosemi .set files carry large DC offsets (median |x| about 14 mV on the raw channels), and the UBM processor applies only a notch and a low-pass.
- A2: the UBM processor is called once per recording with all window starts, not in batches. This is a speed fix (the processor filters the whole recording on every call) and doesn't change the values.
- A3: trance and hypnosis features were embedded while the human features were still extracting, i.e. before the K5 check. Embedding only; no trance score was computed before K5 was checked on the full human set.
- A4: to check code paths, the full analysis script was run once on partial features (8 then 30 human recordings, about 20 trance sessions). Its outputs were deleted unread; only the exit status, the list of output files and the warning types were looked at. The human-only debug output (8 recordings) was read: code map check passed, held-out UBM wake-vs-NREM AUC 0.886. That is not the K5 result.
- A5: ds004040 blocks are longer than the brief's 244-313 s in some sessions (sub-001 ses-01 rest1 is 613 s). All windows inside each block are used, per the pre-registration.
- A6 (04:52 UTC, before any trance score): the pre-registered stage-code physiology check passed for W (highest pooled EMG) and N3 (highest delta) but failed for REM: pooled log-EMG medians by code 0..4 = -9.21, -9.47, -9.56, -9.44, -9.47, so the REM code ranks 3rd lowest (the pre-registration asked for lowest or second lowest; it trails N1 by 0.006). Within each recording (91 with all five codes), the mean EMG rank (1 = lowest) is W 3.93, N1 3.19, N2 2.53, N3 2.66, REM 2.69. Chin EMG in this set doesn't separate REM from NREM, so the check can't define an alternative mapping, as the pre-registration's fallback assumed it would. N3 is also the rarest code, as expected. **Decision: keep the standard Bitbrain coding 0 W, 1 N1, 2 N2, 3 N3, 4 REM.** If this mapping were wrong for REM, the score P(N1)+P(REM) would be partly mislabelled; the W-vs-NREM gate (K5) doesn't depend on REM.
