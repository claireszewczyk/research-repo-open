# Results: W5 sleep onset follow-up

All numbers come from `results/all_results.json` (report run 2026-12-18 01:21 UTC on all three datasets with the hashed code). Full tables are in `results/tables.md`. Within-night AUC (wake vs N1) is averaged over nights. Nights are held out in 5-fold CV, one lab at a time.

## Verdict (mechanical, as preregistered): NULL
Family A fails in both primary datasets, so the verdict is NULL. Family B also fails in both. No kill test is binding, because Family A passed nowhere. For the record, K1 (PERM) would have fired in Surrey. HMC, the replication set outside the verdict rule, repeats W4: it passes Family A and narrowly misses Family B.

## Data actually used
| dataset | nights | W epochs | N1 epochs | role |
|---|---|---|---|---|
| Surrey ds005207 | 19 | 8,687 | 2,068 | primary |
| ds007181 | 59 | 7,173 | 6,645 | primary |
| HMC | 52 | 8,905 | 5,464 | replication |

Surrey has 20 scoring profiles but only 19 PSG EDFs. sub-007 has only `VAL07_psg_scored.edf`, so it is excluded, as the preregistration says. Every analysed night met the >= 10 W and >= 10 N1 rule.

## Family A (primary): UBM-base + HANDz vs logistic HANDz
| dataset | HANDz | base+HANDz | gain [95% CI] | sign-flip p (Holm) | null p (200) | null 95th pct | passes |
|---|---|---|---|---|---|---|---|
| Surrey | 0.957 | 0.965 | +0.0083 [+0.004, +0.014] | 0.0002 (0.0004) | 0.184 | +0.016 | **no** (null, gain < 0.010) |
| ds007181 | 0.908 | 0.917 | +0.0097 [+0.004, +0.016] | 0.0003 (0.0004) | 0.095 | +0.011 | **no** (null, gain < 0.010) |
| HMC (repl.) | 0.901 | 0.941 | +0.0403 [+0.031, +0.051] | 0.0001 | 0.005 | +0.011 | yes (unadjusted) |

Nights where UBM made things worse: Surrey 3 of 19, ds007181 15 of 59, HMC 4 of 52.

## Family B (co-primary): GBM on HAND+HANDz+UBM-PC32 vs GBM on HAND+HANDz
| dataset | GBM-HAND | GBM-HAND+UBM | gain [95% CI] | sign-flip p (Holm) | null p (200) | passes |
|---|---|---|---|---|---|---|
| Surrey | 0.962 | 0.967 | +0.0055 [+0.003, +0.008] | 0.0002 (0.0004) | 0.239 | **no** |
| ds007181 | 0.920 | 0.919 | −0.0007 [−0.003, +0.002] | 0.71 (0.71) | 0.488 | **no** |
| HMC (repl.) | 0.928 | 0.937 | +0.0093 [+0.005, +0.013] | 0.0002 | 0.055 | no (null p just over 0.05) |

## Does UBM beat the strongest HAND model? (preregistered descriptive, best vs best)
Logistic base+HANDz minus tuned GBM-HAND:
- **Surrey:** +0.0035 [−0.000, +0.007], p 0.051. It is a tie.
- **ds007181:** −0.0022 [−0.008, +0.003], p 0.79. GBM-HAND is at least as good.
- **HMC:** +0.0136 [+0.005, +0.022], p 0.001. UBM is better.

**In plain words:** in both primary labs, UBM beats only the logistic HANDz and not the tuned gradient-boosted HAND. A well-tuned nonlinear expert-feature model does as well without UBM. Only HMC shows UBM beating GBM-HAND.

## Question 1: was ds007181's W4 shortfall a C-grid artefact? No.
With the wider grid (1e-4 … 1e3), the chosen C for the two primary arms in ds007181 was 3e-4 to 1e-3. No fold landed on either edge in any arm except EMG-only. The gain (+0.0097) and null p (0.095) are essentially W4's (+0.010, 0.09). In Surrey and HMC no primary arm hit an edge either. Only the EMG-only arm sat at the lower edge (Surrey 4 of 5 folds), and it plays no role in any test.

## Question 2: is HMC's +0.04 or ds007181's +0.01 typical? ds007181's.
The third independent lab (Surrey) gave +0.008, close to ds007181. Two of three labs show a small, consistent but sub-threshold gain. HMC is the outlier at about 4-5 times larger.

## Question 3: does UBM still add once HAND gets a tuned nonlinear learner? Not in ds007181. A little in Surrey and HMC, but neither clears the null.

## Kill tests (W4 rules; binding only where Family A passes, so none is binding)
| test | Surrey | ds007181 | HMC |
|---|---|---|---|
| K1 PERM | PERM gain +0.0045 (54% of base's); base−PERM +0.0038 (p 0.011). **Would fire** (PERM ≥ half, base−PERM < 0.005) | PERM gain +0.0040; base−PERM +0.0057 (p 0.0003). OK | PERM +0.0124; base−PERM +0.0280. OK |
| K2 eye channels removed | 104% of gain kept | 111% | 91% |
| K3 rich EOG/EMG twin | +0.0118 [+0.005, +0.023] | +0.0095 [+0.004, +0.015] | +0.0402 [+0.031, +0.050] |
| K4 rich alpha twin | +0.0088 [+0.004, +0.015] | +0.0104 [+0.005, +0.016] | +0.0439 [+0.033, +0.055] |
| K5 time of night | matched +0.022; time-only AUC 0.734; with time in both models +0.0060 | matched +0.016; time-only 0.634; with time +0.0105 | matched +0.051; time-only 0.570; with time +0.0396 |
| K6 drop top-5 nights | +0.0033 | +0.0057 | +0.0317 |

In Surrey, half of UBM's small gain also comes from an encoder with scrambled weights. Time of night alone separates W from N1 at 0.73 AUC there, because wake piles up at the start and end of the night. Adding time features to both models cuts the gain to +0.006.

## Secondaries (Holm over 6; HMC unadjusted)
| | Surrey | ds007181 | HMC |
|---|---|---|---|
| S1 onset: epochs earlier at matched 10% false alarms | −0.31 [−1.57, +0.86], Holm p 1.0 | **+1.39 [+0.52, +2.30], Holm p 0.0066 (passes)** | +2.29 [+1.21, +3.34], p < 0.0001 |
| S2 N1 F1, 5-stage | +0.016 [−0.017, +0.049], Holm p 0.94 | +0.008 [−0.010, +0.025], Holm p 0.94 | +0.050 [+0.024, +0.073], p 0.0001 |
| S3 base − small | +0.0002, Holm p 1.0 | +0.0005, Holm p 1.0 | +0.0026, p 0.039 |

One secondary passes after Holm: S1 onset timing in ds007181, +1.4 epochs (about 40 s) earlier, the same as W4. It doesn't change the call (NULL is set by Family A). S2 in ds007181 fell from W4's +0.029 to +0.008. The 5-stage model now uses the wider C grid, so the comparison with W4 isn't exact. Base never beats small (S3).

## Predicted vs observed
| quantity | Surrey pred / obs | ds007181 pred / obs | HMC pred / obs |
|---|---|---|---|
| HANDz | 0.90 / **0.957** | 0.908 / 0.908 | 0.902 / 0.901 |
| base+HANDz | 0.915 / 0.965 | 0.918 / 0.917 | 0.940 / 0.941 |
| gain_A | +0.015 / +0.008 | +0.010 / +0.010 | +0.038 / +0.040 |
| gain_A null p | 0.10 / 0.18 | 0.09 / 0.095 | 0.005 / 0.005 |
| GBM-HAND | 0.905 / 0.962 | 0.915 / 0.920 | 0.920 / 0.928 |
| gain_B | +0.008 / +0.006 | +0.004 / −0.001 | +0.020 / +0.009 |
| best vs best | +0.010 / +0.004 | +0.003 / −0.002 | +0.020 / +0.014 |
| chosen C (ds007181 primary arms) | | 1e-4 to 1e-3 / 3e-4 to 1e-3 | |
| S1 shift | +1.0 / −0.3 | +1.4 / +1.4 | +1.9 / +2.3 |
| S2 N1 F1 | +0.02 / +0.016 | +0.03 / +0.008 | +0.05 / +0.050 |
| S3 | +0.002 / +0.000 | +0.001 / +0.001 | +0.002 / +0.003 |
| verdict | most likely NULL (55%) / **NULL** | | |

The main miss was Surrey's baseline. W vs N1 is much easier there (0.957 vs 0.90), so there was less room for any gain. My Family B guesses were too generous to UBM.

## Things that could be silently wrong
- **Surrey ceiling.** With HANDz at 0.957, a gain of +0.01 is about a quarter of the remaining error. The fixed +0.010 bar is harder to reach here than in a lab at 0.90. That is how the test was preregistered, but "UBM adds nothing" should not be read from Surrey alone. "UBM adds little that HAND doesn't already get" is fair.
- **Surrey's EDF/profile alignment.** I followed W4 UBMz (first onset 11 s). A one-epoch offset would hurt all models alike and would not explain the 0.957 baseline. I did not do a separate alignment check beyond W4 UBMz's.
- **Surrey at 128 Hz**, upsampled for UBM. If UBM depends on content above 64 Hz, it is handicapped here. HAND's bands are all below 45 Hz.
- **PCA-32 in Family B** may drop UBM information. The 768-dim best-vs-best comparison says the same thing in the two primary labs (tie or loss), so this is unlikely to change the conclusion.
- **Null for Family B** refits both GBMs with each fold's real-run hyperparameters and the per-fold PCA, as preregistered. It does not re-tune inside each null rep (as in W4 for C).
- **Interim look.** I saw Surrey's numbers (D5) before ds007181 and HMC finished. Nothing was changed after that, and the code hashes are in `00_hashes.txt`.
- **Container restart (D8)** during ds007181's Family B null. 48 reps were rerun with the same seeds. Each rep is deterministic, so this should be exact.

## Data traps met
- Surrey: 128 Hz EEG/EOG with 256 Hz EMG. MNE upsamples to 256 Hz on read, then the pipeline resamples to 200 Hz.
- Surrey sub-007 has only a scored EDF and is excluded.
- Surrey profile filename contains a space (`VALnn_Sleep profile_psg.txt`); it was URL-encoded for S3.
- Surrey sub-019 and sub-026 use `F3:M2`-style names. These are aliased.
- Surrey sub-004's profile has times without dates. The date comes from the header, with rollover at midnight.
- Surrey "A" (artefact) epochs are dropped.

## Deviations
D1-D8 are in `docs/deviations.md`. The analysis-relevant ones:
- **D4:** the analysis code was written after the preregistration hash, dry-run checked, and hashed before the first real fit.
- **D5:** the Surrey-only interim look.
- The rest are operational: early start of the build, extra parallelism, and the restart.

None changes a test, grid or threshold.
