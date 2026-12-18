# W5 sleep onset follow-up

A pre-registered follow-up to **W4 sleep onset base** (verdict WEAK), run in parallel in round 2 of the UBM discovery project.

**Question:** does frozen UBM-base add to expert sleep features for telling wake from light sleep (N1) within a night? Three sub-questions:
- Does it replicate in a third independent lab (Surrey ds005207)?
- Was ds007181's W4 shortfall caused by the C grid?
- Does UBM still add once the expert features get a tuned gradient-boosted learner?

Each lab is analysed on its own, with nights (people) held out. Nothing crosses labs.

**Verdict: NULL** (details in `verdict.md`, plain version in `dinner_version.md`, every number in `docs/results.md`).

| within-night AUC, wake vs N1 | Surrey ds005207 (19) | ds007181 (59) | HMC (52, replication) |
|---|---|---|---|
| HANDz (expert features, z-scored per night), logistic | 0.957 | 0.908 | 0.901 |
| UBM-base + HANDz, logistic | 0.965 | 0.917 | 0.941 |
| **Family A gain** [95% CI] | +0.008 [+0.004, +0.014] | +0.010 [+0.004, +0.016] | +0.040 [+0.031, +0.051] |
| shuffled-label null p (200) | 0.18, **fails** | 0.095, **fails** | 0.005, passes |
| GBM on HAND+HANDz (tuned) | 0.962 | 0.920 | 0.928 |
| GBM on HAND+HANDz+UBM-PC32 | 0.967 | 0.919 | 0.937 |
| **Family B gain** [95% CI] | +0.006 [+0.003, +0.008] | −0.001 [−0.003, +0.002] | +0.009 [+0.005, +0.013] |
| shuffled-label null p (200) | 0.24, **fails** | 0.49, **fails** | 0.055, fails |
| best vs best: UBM+HANDz − GBM-HAND | +0.004 (tie) | −0.002 (tie/loss) | +0.014 |
| chosen C, primary arms (grid 1e-4..1e3) | 1e-3..3e-2, no edge | 3e-4..1e-3, no edge | 3e-3..1e-1, no edge |
| S1: N1 score rises earlier at 10% false alarms | −0.3 epochs (n.s.) | +1.4 epochs (Holm p 0.007) | +2.3 epochs |

**In one line:** UBM beats the logistic expert model by a small, consistent margin in both primary labs. It doesn't beat the tuned gradient-boosted expert model, and it doesn't clear the shuffled-label null anywhere except HMC. HMC is the outlier.

**Another round?** No. Only a study of why HMC differs would justify more work, and that is a different question.

## Design in one paragraph
- **Data:** Surrey ds005207 (CC0, OpenNeuro S3; 19 PSG nights, F3 F4 C3 C4 O1 O2 at 128 Hz, EOG, chin EMG, technician AASM scoring). ds007181 (CC0, S3; the same 59 nights as W4). HMC (CC BY 4.0, Hugging Face mirror; the same 52 nights as W4; replication only).
- **Features:** reused unchanged from W4. HAND is the expert sleep block. HANDz is HAND z-scored per night. UBM small/base/PERM-base uses the official processor, one 30-s window per epoch, token mean.
- **Validation:** 5-fold night-grouped CV.
- **New in this follow-up:** a C grid 1e-4..1e3 (15 values) for every logistic model, and a tuned HistGradientBoosting on HAND+HANDz. Its grid is learning rate {0.05, 0.1} × leaves {15, 31}, chosen by inner night-grouped CV.
- **Family A:** base+HANDz vs HANDz (logistic).
- **Family B:** GBM with vs without 32 UBM-base principal components.
- **Pass rule:** each family is Holm-corrected over Surrey and ds007181. A dataset passes only if all of these hold: Holm p < 0.05, CI excludes 0, null p < 0.05, gain >= +0.010. A family passes only if both primary datasets pass.
- **Kill tests:** the W4 set K1-K6.
- **Secondaries:** onset timing, N1 F1, base vs small (Holm over 6).

## Layout
- `verdict.md`: one paragraph, starts with the call.
- `dinner_version.md`: the same for a non-specialist.
- `docs/`:
  - `preregistration.md` and `premortem.md`, hashed at 11:46 UTC on 2026-12-17 before any model fit.
  - `00_hashes.txt`: also has the analysis-code hashes from before the first real fit, and the final files.
  - `deviations.md`: D1-D8, each dated and marked before or after results.
  - `results.md`: every number, predicted vs observed, kill tests, things that could be silently wrong, data traps.
- `results/`:
  - `tables.md`: every arm and contrast.
  - `all_results.json`: everything, including per-night gains.
  - `arm_table.csv`, `gains.csv`, `primary_per_night.csv`, `null_gains.csv`.
  - `interim/`: the Surrey-only look, D5.
  - `logs/`.
- `code/`:
  - `rerun_all.sh`: **the one rerun script**. Resumable; about 13 h on 4 CPUs and about 50 GB of transient downloads.
  - It calls `s3list.py`, `build_all.sh`, `run_build.sh`, `build_night.py` (W4's, plus the Surrey loader), `common.py`, `run_analysis.sh`, `analyze.py` (W4's with W5 changes; `DRY=1` gives a shuffled-label dry run) and `tables.py`.
- `w5_sleep_onset_followup.zip`: all of the above. The out-of-fold scores for every arm (`results/arms/*.npz`) are in `w5_oof_scores_ds005207.zip`, `w5_oof_scores_ds007181.zip` and `w5_oof_scores_hmc.zip`, split to fit the Drive upload cap. The per-night caches (about 6 GB) are left out; `rerun_all.sh` rebuilds them.

## By-hand items for the project owner
- None. All data came from s3.amazonaws.com/openneuro.org and huggingface.co. No blocked host was used or worked around, and no form was filled in.
- Nothing was emailed, submitted or posted.

## Ground rules and overlap
- **Data and claims:** public, consented, de-identified data only. Only sleep stages were used: no group comparisons, no clinical or diagnostic claims, no re-identification.
- **Licence and compute:** UBM weights are CC BY-NC 4.0, so this is non-commercial research only. CPU only, $0 GPU.
- **Scope:** this covers only wake vs N1 and onset timing, within lab. It does not redo W3 cross-lab staging, W5 single-channel sleep or the W5 within-lab sleep meta-analysis.
