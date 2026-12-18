# Pre-registration: round 1 ivy results under a position sweep

**Written 2026-12-16, after the plant data arrived (PhytoNode ivy, `Plant_data.zip`, 579 CSVs for P1, P2, P3 and P5, 443,701,660 bytes) and before any ivy window or embedding was built in this session.** SHA-256 is in the matching `.sha256` file, committed before the code runs. I have read only the zip's file listing.

**Why.** Round 3 found that within-site results move by up to 0.04 AUC when only the made-up electrode position changes. Round 1's headline ivy claims sit near or inside that range:

| Claim | Round 1 margin |
|---|---|
| Rain: UBM beats handcrafted (HAND) | +0.029 (0.948 vs 0.919) |
| Humidity: UBM beats HAND | +0.064 (0.834 vs 0.770) |
| Rain: UBM beats scrambled weights | +0.151 |

## Method (round 1's code, unchanged except the declared positions)

- **Windows.** Round 1's `plants_data.ivy_windows()` and `ivy_labels()`, copied verbatim:
  - 1 Hz CH1/CH2 declared at 200 Hz, 1,600-sample windows, the official UBM processor
  - weather from `04_weather`
  - T2 rain (precip > 0 vs dry for ±2 h) and T3 humidity (within-month top vs bottom tercile)
- **Positions.** The processor's output doesn't depend on the channel coordinates, so windows are built once with round 1's C3/C4. Only the `channel_positions` passed to the encoder are swapped. There are 8 pre-set pairs for (CH1, CH2): **(C3,C4) original**, (Fp1,Fp2), (F3,F4), (P3,P4), (O1,O2), (T7,T8), (Fz,Cz), (Pz,Oz).
- **Features.**
  - UBM-small at each pair.
  - PERM0 (scrambled weights, seed 0) at each pair.
  - HAND, 9 features, computed once since it ignores position.
- **Probe and CV.** Round 1's: StandardScaler + logistic regression, balanced, C by inner StratifiedKFold(5) over {1e-3 … 100}, leave-one-plant-out (4 folds), pooled held-out AUC.
- **Uncertainty.** Round 1's `cluster_bootstrap_diff`: resampling plant×file groups, 2,000 resamples, 95% CI on UBM − control.
- **Reproduction check.** At (C3,C4), UBM rain AUC must come out within ±0.01 of round 1's 0.948 and HAND within ±0.01 of 0.919. If not, that's flagged as a reproduction failure and reported before anything else.

## Decision rule (fixed now)

**Two pre-registered claims:**
- **Claim A (rain): UBM beats HAND.**
- **Claim B (humidity): UBM beats HAND.**

For each, count the pairs where the bootstrap 95% CI of UBM − HAND lies entirely above 0.
- **SURVIVES:** 8 of 8.
- **FAILS:** 6 or fewer of 8 (it fails at 2 or more positions).
- **PARTIAL:** 7 of 8.

**Secondary: rain, UBM beats scrambled weights (PERM0 at the same pair).** Same rule.

Also reported, without any decision attached:
- the range R of UBM AUC across pairs, per task
- PERM0's range, which round 3 found close to zero

## Predictions

- **Rain, UBM vs HAND: FAILS.** The margin is +0.03, inside round 3's swing.
- **Humidity, UBM vs HAND: PARTIAL or SURVIVES.**
- **Rain, UBM vs scrambled: SURVIVES.**
- **Range R of UBM AUC:** about 0.03 for rain and 0.04 for humidity.

## Rules

CPU only, $0 GPU. Public CC BY 4.0 data, provided by the user through Drive. No emails, posts or submissions. Results go in `docs/16_ivy_position_audit_results.md` and `results/ivy_position_audit.json`.
