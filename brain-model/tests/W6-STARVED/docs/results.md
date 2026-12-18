# W6 label-starved sleep with UBMz: results

All numbers come from `results/` (summary.json, tables.md, curves_long.csv, null_reps.json,
probe_decision.json, E1_ds003768_zperson.json, meta/). The pre-registration is docs/preregistration.md
(SHA-256 383beb7b… in docs/00_hashes.txt, written 22:44 UTC and uploaded to Drive at 22:45 UTC, before
any feature build or fit). Deviations: D1-D4 were logged before the results they affect. E1 is post hoc
and labelled as such.

## Headline

**H1 is not supported, so the label-starvation idea gets no confirmation. Only one lab of three passes,
and it is the anchor lab (HMC, not a new lab), and only with the tree probe.** Under the pre-registered
verdict rule (exactly one lab passes and its kills are clean), the formal verdict is WEAK. In plain terms
it is close to a null for the question asked:

- **HMC** (anchor, 30 whole nights, 9 test people): UBMz-b+HANDz vs HANDz = **+0.033 kappa** (95% CI
  +0.018 to +0.047; Holm p = 0.0015; night-shuffle null p = 0.020, 0 of 50 null reps reached it;
  beats PERMz-b+HANDz by +0.041). All four criteria pass and no kill fires. But with the logistic probe
  the same contrast is **+0.005** (CI −0.014 to +0.024).
- **ds003768** (fresh, Penn State EEG-fMRI, 33 people): **−0.005** (CI −0.014 to +0.007; null p = 0.76).
  This lab turned out to be **uninformative**: every per-recording z-scored arm sits near chance (HANDz
  kappa 0.06-0.10), so the contrast compares two near-chance models (see danger #2).
- **ds003574** (fresh, Geneva EEG-fMRI naps, 14 people, 5 test): **+0.013** (CI −0.014 to +0.036;
  null p = 0.51). Underpowered.

The HMC gain is **flat across N** (+0.032, +0.034, +0.033, +0.035 at N = 1, 3, 5, 10). It does not
shrink as labels grow, so HANDz never "catches up" (S1 = none). Whatever it is, it is not a
label-efficiency effect. It matches W5's earlier finding that HMC is one of the two labs where UBM helps
(+0.054 there).

## Data actually used

| | HMC (anchor) | ds003768 (fresh) | ds003574 (fresh) |
|---|---|---|---|
| people / recordings | 30 / 30 nights (LP 35 Hz only) | 33 / 254 runs | 14 / 14 naps |
| built epochs (scored) | 9,403 (all scored; every 3rd epoch) | 6,878 scored | 2,235 scored |
| classes | W N1 N2 N3 REM | W N1 N2+ (N3 merged) | W N1 N2 N3 |
| test people / test epochs | 9 / 2,682 | 10 / 1,819 | 5 / 808 |
| redraws (training set missing a class) | 5 | 8 | 80 |

Probe decision (prereg 6; HANDz, N = 3, HMC, 50 draws): LR 0.5006, LGBM 0.5067, so LGBM is primary (D3).
The two probes are effectively tied for HANDz.

## Primary (LGBM, 10 draws per N; Holm over 3 labs)

| lab | κ HANDz (N1/3/5) | κ UBMz-b+HANDz (N1/3/5) | D [95% CI] | Holm p | null p (50 reps) | > PERMz? | pass |
|---|---|---|---|---|---|---|---|
| HMC | 0.407 / 0.531 / 0.562 | 0.440 / 0.565 / 0.595 | **+0.033 [+0.018, +0.047]** | 0.0015 | 0.020 | +0.041, p 0.0005 | **yes** |
| ds003768 | 0.057 / 0.069 / 0.101 | 0.054 / 0.059 / 0.099 | −0.005 [−0.014, +0.007] | 0.75 | 0.76 | +0.006, p 0.08 | no |
| ds003574 | 0.322 / 0.324 / 0.316 | 0.329 / 0.340 / 0.331 | +0.013 [−0.014, +0.036] | 0.40 | 0.51 | +0.020, p 0.08 | no |

My predictions were +0.010 / +0.000 / +0.010. I got +0.033 / −0.005 / +0.013. My predicted verdict mix
was NULL 55%, KILLED 25%, WEAK 15%, STRONG 5%; it came out WEAK by rule.

## Kill tests (LGBM)

| kill | HMC | ds003768 | ds003574 |
|---|---|---|---|
| K1 PERMz-b+HANDz gain over HANDz | −0.008 (no) | −0.011 (fires formally; moot) | −0.008 (no) |
| K2 RPz+HANDz (same width) gain | −0.013 (no) | −0.008 | −0.008 |
| K3 largest stage share of F1 gain | 0.65 (W), under 0.70 (no) | — | 0.57 |
| K4 TIMEz+HANDz gain (LR only, D1) | −0.002 (no) | +0.005 | +0.018 |
| K5 with EOG/EMG: UBMz-b+HANDz+EXGz − HANDz+EXGz | **+0.023 [+0.007, +0.038]** (survives) | −0.003 | +0.028 |

In HMC the gain survives adding EOG/EMG features (EXG alone adds +0.034). That differs from W4, where
EOG/EMG absorbed the gain.

## Same tests with the logistic probe (S4, full grid, 50 draws)

| lab | D (UBMz-b+HANDz − HANDz) | vs PERMz-b+HANDz | K5 montage |
|---|---|---|---|
| HMC | +0.005 [−0.014, +0.024] | +0.064 | −0.002 |
| ds003768 | +0.000 [−0.008, +0.009] | +0.004 | −0.000 |
| ds003574 | +0.017 [−0.027, +0.056] | +0.039 | +0.047 |

With LR, nothing passes anywhere. This is the probe-flip trap from earlier waves, seen again.

## Secondary

- **S1 catch-up N (LGBM):** HMC none (the gain is flat up to N = 10); ds003768 and ds003574: N = 1 (no gain to catch).
- **S2 N1 recall (LGBM, UBMz-b+HANDz − HANDz):** HMC −0.013 / −0.021 / −0.033 / −0.039 at N 1/3/5/10, so
  UBM makes N1 recall *worse* in HMC. ds003574 is noisy (−0.05 to +0.11). The HMC F1 gain is mostly
  Wake (+0.072), then N3 (+0.020) and N2 (+0.019); N1 −0.005, REM −0.002.
- **S5 UBMz-s+HANDz (LR):** −0.005 / +0.002 / −0.001. The small encoder adds nothing.
- **S6 does z help UBM alone? (LR):** no. UBMz-b vs UBM-b: −0.021 (HMC), −0.163 (ds003768), −0.060 (ds003574).
  This contradicts the W4 post-hoc lead, where z helped UBM at every N.
- **S7 HANDz vs HAND (LR):** +0.014 (HMC), −0.150 (ds003768), +0.004 (ds003574; but −0.090 at N = 10).
  Per-recording z is not a free win once recordings are short or differ in stage mix.
- **UBM learned weights carry sleep information:** UBMz-b alone beats PERMz-b alone by +0.160 (HMC),
  +0.021 (ds003768) and +0.134 (ds003574). But UBMz-b alone loses to HANDz alone (−0.034 HMC).

## E1 (post hoc, exploratory): ds003768 with z per person instead of per run

LR, 20 draws. HANDzP 0.047 / 0.070 / 0.087 / 0.094; UBMzP-b+HANDzP 0.050 / 0.065 / 0.079 / 0.097
(contrast −0.003); raw HAND 0.098 / 0.213 / 0.250 / 0.303. Per-person z doesn't rescue the lab. Within a
person, staging this scanner EEG is near chance with this pipeline. The raw features' kappa of ~0.3 most
likely comes from telling recordings apart (rest runs are almost all wake), not from staging epochs.

## Weird things, ranked by danger (things that could be silently wrong first)

1. **The only pass depends on the probe.** HMC +0.033 with LGBM, +0.005 with LR. LGBM became primary on
   a 0.006 kappa margin and, for compute (D1), ran with 10 draws per N and a 50-rep null whose p-value
   floor (0.0196) is where the observed p landed. PERM and random-projection kills are clean under LGBM,
   so this is not width or architecture. But "UBM helps" here is a statement about trees on these
   features, not a robust one.
2. **ds003768 is uninformative, not negative.** Every z arm is near chance (κ ≤ 0.10). My gradient and BCG
   artefact subtraction (AAS) may have left residue that hides within-run stage differences. Raw features
   (κ ~0.3) probably learn run type. Its null result should not count against UBM, and it cannot count for it.
3. **ds003574 is small and messy:** 5 test people, 80 redraws for missing classes at small N, and sub-05's
   EEG is truncated (35 epochs). Per-nap z hurts at N = 10 (HANDz 0.387 vs HAND 0.476 with LR).
4. **The HMC gain is mostly Wake F1** (share 0.65, just under the 0.70 flag), and N1 recall falls.
5. **HMC is not a fresh lab** (W5 found +0.054 there). This replicates a known lab-specific gain in the
   small-N regime; it is not new-lab evidence.

## Caveats

- Both fresh labs are EEG recorded inside an MRI scanner: short sessions, no REM, residual artefact. The
  verdict says little about overnight clinical PSG beyond HMC.
- HMC used 30 recordings (35 Hz stratum) and every 3rd epoch, for compute.
- One 8-s UBM window per epoch (W4/W5 used two).
- K4 (time twin) is LR-only because of D1.
- Research use only; no diagnosis claims; no person matching.
