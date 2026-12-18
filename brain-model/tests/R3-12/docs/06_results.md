# R3-12 results

All numbers are trace-level unless marked. delta-MAE = MAE(reference) - MAE(new): positive means the new model is better. 95% CIs come from a cluster bootstrap over events (2,000 reps). Raw tables: `results/main_z_*.csv`, `results/main_3c_*.csv`, `results/ncbb_*`.

## Primary: Z only at Cz, NC 1993-2003 (35,973 traces, 478 stations), station x day held-out CV

| Model | MAE | R^2 | AUC M>=3 | Event-level MAE |
|---|---|---|---|---|
| (a) HAND: tau_c, Pd, peak v, snr, distance, depth | 0.303 | 0.641 | 0.950 | 0.271 |
| (b) UBM + distance | 0.294 | 0.682 | 0.946 | 0.266 |
| (c) UBM + HAND | **0.265** | **0.713** | **0.959** | **0.233** |
| PERM (b) | 0.350 | 0.563 | 0.917 | 0.318 |
| PERM + HAND | 0.302 | 0.642 | 0.950 | 0.269 |

| Test | Result | Pre-registered bar | Outcome |
|---|---|---|---|
| **P1** a - c, held-out NC | **+0.038** [0.036, 0.040] | CI excludes 0 **and** >= 0.05 | **FAIL** (the gain is real but below the minimum) |
| K1 (CI includes 0) | no | - | not triggered |
| **P2** a - c, trained NC, tested SC | **+0.159** [0.153, 0.165] | CI excludes 0 | PASS (but see D6 check below) |
| **P3** PERM b - b | **+0.056** [0.054, 0.059] | CI excludes 0 | PASS |
| PERM+HAND vs HAND | PERM+HAND - HAND = 0.001 | - | scrambled weights add nothing to HAND |
| UBM+dist vs HAND (a - b) | +0.009 [0.006, 0.013] | - | UBM with only distance slightly beats tau_c/Pd/snr/depth |
| Shuffled null (200 reps, model c) | null MAE 0.514-0.525 vs real 0.265 | - | p = 0.005 (the floor for 200 reps) |
| K2 SNR tertiles (refit) | low +0.032 [0.029, 0.035]; mid +0.043 [0.040, 0.046]; high +0.040 [0.037, 0.043] | killed if >= 2 tertiles include 0 | not triggered |
| SNR leak: UBM-only -> log snr | R^2 = 0.964 | report | UBM features carry SNR almost entirely |
| K3 position: Z at C3 instead of Cz | MAE (b) -0.9%, (c) -0.5% | > 10% | not triggered |
| K4 transfer ratio | 0.159 / 0.038 = 4.2 | < 0.25 | not triggered (but see D6) |
| K5 magnitude bins | M<2 +0.042 [0.039, 0.044]; 2-3 +0.026 [0.023, 0.029]; **M>=3 +0.072 [0.061, 0.083]** (n = 1,252) | gain only for M<2 | not triggered: the gain is largest for M>=3 |
| Distance terciles | 0-12 km +0.030; 12-23 km +0.064; 23-150 km +0.019 (all CIs exclude 0) | report | - |
| K6 depth (#20) | AUC HAND-noDepth 0.579 -> +UBM 0.610; delta +0.031 [0.025, 0.037] | descriptive | small but nonzero |

On SC, AUC for M>=3 goes from 0.873 (a) to 0.951 (c), and delta-MAE in the M>=3 subset is +0.114 [0.097, 0.130].

## The D6 check undercuts P2

The NC training set (1993-2003) is short-period (EH/EL); SC is broadband (HH/BH) and uses a different magnitude scale (ML vs Md). Trained on NC short-period data, HAND transfers badly (SC MAE 0.644, R^2 -0.17), and UBM features, which are scale-free after robust scaling, lose less. Trained instead on NC broadband (HH 2005-2006, 1,609 traces, 38 stations):

| NC broadband -> SC | MAE | R^2 | AUC M>=3 |
|---|---|---|---|
| (a) HAND | **0.404** | **0.537** | **0.953** |
| (b) UBM + distance | 0.503 | 0.296 | 0.844 |
| (c) UBM + HAND | 0.414 | 0.517 | 0.933 |
| PERM (b) | 0.509 | 0.288 | 0.846 |

- Z only: a - c = **-0.010** [-0.017, -0.003], so UBM makes it slightly worse. PERM b - b = +0.006 [0.001, 0.012].
- 3-component: a - c = +0.026 [0.019, 0.032]. Within NC broadband (CV): a - c = -0.033 (Z only) and -0.020 (3-component).
- Reading: most of the P2 gain comes from HAND failing to cross an instrument and magnitude-scale change, not from UBM finding extra magnitude information. This training set is small (1,609 traces), and 384 features may overfit it, so the check is suggestive, not decisive.

## Secondary: 3-component, E/N/Z at C3/C4/Cz (17,460 NC traces, only 44 stations)

| Model | MAE | R^2 |
|---|---|---|
| (a) HAND | 0.304 | 0.529 |
| (b) UBM + distance | 0.310 | 0.559 |
| (c) UBM + HAND | 0.296 | 0.564 |
| PERM (b) | 0.329 | 0.532 |

- P1: +0.008 [0.005, 0.012]: FAIL.
- K2: low-SNR +0.003 [-0.003, 0.009], mid +0.011 [0.005, 0.017], high -0.002 [-0.007, 0.003]. Two of three tertiles include 0, so in this set the small gain behaves like the amplitude twin (KILLED by K2).
- P3: +0.018 [0.015, 0.022]. P2: +0.210 [0.202, 0.217] (same instrument caveat).
- K3 (#13): permuting components across C3/C4/Cz changes MAE by +0.02% (b) and -0.09% (c). All three at Cz changes it by -1.7% (b) and -4.1% (c). Both are under 10%, so no position artefact. The encoder hardly uses channel position for this signal.
- K5: M>=3 +0.013 [-0.003, 0.030]: no clear gain where it would matter.
- K6: delta-AUC -0.019 [-0.025, -0.011]: UBM doesn't help depth here.

## Figures

- `figures/main_z_pred_vs_cat_NC.png`, `main_z_pred_vs_cat_SC.png`: predicted vs catalogue magnitude, four models.
- `figures/main_z_delta_mae_strata.png`: delta-MAE by distance tercile, magnitude bin, SNR tertile.
- `figures/main_z_transfer.png`: MAE by model for NC CV, NC -> SC, and NC broadband -> SC.
- `figures/main_z_null.png`: shuffled-label null.
- `main_3c_*`: the same for the 3-component secondary.
