# R3-61 results

Run 2026-12-16, 03:26-04:45 UTC, CPU only (4 cores). The pre-registration (SHA-256 `140af7d9…4c51`, docs/00_hashes.txt) was committed before any data was read. Deviations D1-D6 were logged before any worm feature existed; E1 is an exploratory addition made after the results and is labelled as such throughout. All numbers below come from `results/*.csv`. CIs are 95 % stratified worm bootstraps (2,000 reps). p values are one-sided within-genotype label permutations (5,000 reps), testing the pre-registered direction (lethargus/starved scores higher).

**Caveat stated in every write-up:** Skora2018 comes from the same lab (Zimmer) as Nichols2017, in a different paper with a different paradigm. It is not an independent lab replication.

## Set-up as run

- **Human probe:** all 128 BOAS PSG nights (100 people) processed, none failed. Six PSG electrodes (C3, C4, F3, F4, O1, O2; D1). Up to 40 human-scored epochs per stage per night gave 21,501 windows (W 5,085, N1 3,673, N2 5,120, N3 2,570, REM 5,053). The 80/20 split is by person (D3): 80 people train, 20 people test.
- **Worm montage** (chosen by neuron-name coverage, `results/montage.csv`): AVAL->C3, AVAR->C4, AIBL->F3, AIBR->F4, VB2->O1, RMED->O2. RIS and ALA banned.
- **Worms included:** Nichols 40 of 44 (n2_let 10, n2_prelet 11, npr1_let 9, npr1_prelet 10). Four lethargus worms lacked 2 or more montage neurons. Skora 12 of 12. Every included worm gave exactly 6 windows at 20x (about 18 min of recording each).

## Sanity gate S1 (K7): PASS

Results for the 20 held-out people (`results/s1_human_gate.csv`):

| Features | AUC wake vs N2+N3 | AUC wake vs N1+N2+N3 | 5-class balanced accuracy |
|---|---|---|---|
| UBM | **0.985** | 0.940 | 0.788 |
| PERM | 0.967 | 0.880 | 0.631 |
| HAND | 0.973 | 0.850 | 0.689 |

The human probe works. The scrambled-weight and handcrafted probes are also good at wake vs deep sleep, but UBM is clearly better at the full five-stage problem.

## Positive control, twin 3 (K6): FAILS by a small margin

RIS-only means the sleep neuron's trace copied to all six electrodes. Nichols worms with RIS (n = 44) (`results/twin3_ris_positive_control.csv`):

| Speed-up | UBM AUC | PERM AUC | HAND AUC |
|---|---|---|---|
| 5x | 0.27 | 0.15 | 0.52 |
| 10x | 0.24 | 0.36 | 0.37 |
| **20x (pre-registered)** | **0.683** (CI 0.53-0.82, p = 0.020) | 0.80 | 0.70 |
| 40x | 0.83 | 0.81 | 0.76 |

At the primary speed-up, UBM scores 0.683, below the pre-registered 0.70 bar, so **K6 fires**. By the pre-registered rule this means "pipeline broken; stop and say so": the main test can't be read as a fair test of the hypothesis. The scrambled-weight encoder (0.80) and the handcrafted features (0.70) both do at least as well as UBM on the very neuron whose activity defines worm sleep. So whatever the probe picks up from RIS, it is not specific to UBM's learned weights.

## Primary result P1: FAILS (wrong direction)

Nichols pooled, 20x (`results/all_aucs.csv`, `results/p1_margins.csv`):

| Score | AUC lethargus vs pre-lethargus | 95 % CI | p (pre-registered direction) |
|---|---|---|---|
| **UBM** | **0.368** | 0.21-0.53 | 0.94 |
| PERM | 0.286 | 0.14-0.44 | 0.99 |
| HAND | **0.747** | 0.59-0.88 | 0.002 |

The difference UBM - PERM is +0.08 (CI -0.13 to +0.31), and UBM - HAND is -0.38 (CI -0.60 to -0.15). The UBM probe scores lethargus worms as *less* NREM-like than pre-lethargus worms (left panel of `figures/per_worm_scores.png`). P1 fails on every criterion.

## P2, within genotype: FAILS, and K5 fires

| Genotype | UBM | PERM | HAND |
|---|---|---|---|
| N2 (10 vs 11) | 0.227 (p = 0.98) | 0.200 | 0.836 (p = 0.006) |
| npr-1 (9 vs 10) | 0.544 (p = 0.39) | 0.289 | 0.644 (p = 0.15) |

The two genotypes fall on opposite sides of 0.5 for UBM, so **K5 fires**.

## P3, Skora starved vs fasted (descriptive, n = 12): wrong direction

UBM 0.361 (CI 0.06-0.72, p = 0.80), PERM 0.861 (p = 0.023), HAND 0.611. At the other speed-ups UBM gives 0.53 at 5x, 0.39 at 10x and 0.39 at 40x. Nothing supports the hypothesis.

## Speed-up sweep (K3)

`results/speed_sweep.csv`, `figures/speed_sweep.png`:

| Speed-up | UBM | PERM | HAND |
|---|---|---|---|
| 5x | 0.115 | 0.852 | 0.368 |
| 10x | 0.093 | 0.551 | 0.436 |
| 20x | 0.368 | 0.286 | 0.747 |
| 40x | 0.140 | 0.251 | 0.333 |

No speed-up gives UBM an AUC above 0.5 in the pre-registered direction, so K3 does not fire. The controls jump around with speed-up too: PERM reaches 0.85 at 5x, and HAND 0.75 only at 20x. With 40 worms these probes are unstable.

## Twin 1, global quiescence (K1): fires

- HAND probe 0.747 >= UBM 0.368 (K1a).
- Direct summary scores, unsupervised, reported as max(AUC, 1 - AUC) (`results/twin1_summary_scores.csv`):
  - **mean activity 0.945** (lower in lethargus; CI 0.87-0.99)
  - **mean pairwise correlation 0.917** (higher in lethargus; CI 0.81-0.99)
  - variance 0.53
  - 0.01-0.1 Hz power 0.59

  The two simplest numbers you can compute on a worm separate lethargus almost perfectly (K1b). Any claim for UBM would have to beat about 0.92-0.95, and it isn't close.

## Twin 2, spectrum vs coordination (K2): fires

At 20x, mean of 10 surrogates (`results/twin2_phase_summary.csv`, `figures/phase_randomisation.png`): intact 0.368; joint phase randomisation 0.666 ± 0.013; independent phase randomisation 0.555 ± 0.039. Destroying coordination does not lower the UBM AUC by 0.05; it moves it toward and past 0.5. So K2 fires. (The real reading is that the intact AUC was below chance to begin with.)

## Twin 4, electrode mapping (K4): fires

Across 20 random neuron-to-electrode permutations, UBM AUC ranges from 0.30 to 0.68 (mean 0.47). The maximum |Δ| from the primary map is **0.31**, which is more than 0.10, so K4 (KILLED) also fires (`figures/electrode_permutations.png`). Which neuron is called which electrode changes the answer more than the effect we were looking for.

## Twin 5, length / normalisation: within limits

Every included worm already had exactly 6 windows, so cropping changes nothing (AUC 0.368). Recording length is not a confound here.

## Kill-test table

`results/kill_tests.csv`:

| Test | Fired? | Value |
|---|---|---|
| K7 S1 gate | no | 0.985 |
| **K6 RIS positive control** | **yes** | 0.683 < 0.70 |
| K1 HAND / summary >= UBM | yes | 0.747 / 0.945 vs 0.368 |
| K2 phase randomisation within 0.05 | yes | 0.555 vs 0.368 |
| K3 only at non-primary speed | no | no speed passes |
| **K4 mapping spread > 0.10** | **yes** | 0.31 |
| K5 opposite genotype signs | yes | N2 0.23, npr-1 0.54 |
| twin 5 crop | no | 0.368 |

## Exploratory (E1, not pre-registered, cannot change the verdict)

At 5x, 10x and 40x the UBM probe separates lethargus strongly, but in the **reversed** direction (`results/exploratory_reversed.csv`):

| Speed-up | Reversed UBM AUC | p | Within N2 | Within npr-1 | PERM (reversed) | HAND (reversed) |
|---|---|---|---|---|---|---|
| 5x | 0.88 | 0.0002 | 0.88 | 0.91 | 0.15 | 0.63 |
| 10x | 0.91 | 0.0002 | 0.91 | 0.88 | 0.45 | 0.56 |
| 40x | 0.86 | 0.0002 | 0.82 | 0.90 | 0.75 | 0.67 |

At 10x, the probe's mass moves from N2 in pre-lethargus worms (P(N2) 0.56 in N2, 0.40 in npr-1) to **REM** in lethargus worms (P(REM) 0.60 and 0.40) (`results/exploratory_stage_probs.txt`). Taken at face value, a human sleep probe calls sleeping worms "REM-like" and awake worms "N2-like", consistently in both genotypes, and the scrambled-weight encoder does not. But this was found after looking, at non-primary speed-ups, and the primary 20x run doesn't show it cleanly. The unsupervised mean-activity score (0.945) still beats it, and the electrode-mapping instability (K4) applies here too. It is a lead for a new pre-registered test, not a finding.

## Not done

- ds006695 robustness copy: not run. K6 is a pre-registered stop, and the verdict can't move.
- Hugging Face printed an anonymous-download quota warning. Downloads still worked; a free HF token would avoid throttling later.
