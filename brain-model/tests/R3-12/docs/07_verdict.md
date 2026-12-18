# R3-12 verdict: NULL (by the pre-registered P1 size bar)

**One line.** Frozen UBM features of the first 3 s of a P wave add a real but small amount of magnitude information on top of tau_c/Pd/SNR/distance/depth: 0.038 magnitude units, 95% CI 0.036-0.040, on held-out NC stations and days. That is below the pre-registered minimum of 0.05, so P1 fails and the verdict is **NULL**. K1 is not triggered: the gain is not zero.

## Why NULL and not WEAK

The pre-registration says P1 needs the CI to exclude 0 **and** the gain to be at least 0.05, and that NULL = P1 fails. The CI excludes 0 but the gain misses the bar. I'm not moving the bar after seeing the result.

## What held up

- The gain survives every pre-registered twin check on the primary (Z-only) set:
  - SNR tertiles, refit: +0.032 to +0.043.
  - Station x day held-out CV.
  - Shuffled null: p = 0.005.
  - Position: moving Z from Cz to C3 changes MAE by under 1%.
- The gain is largest for M >= 3 (+0.072 [0.061, 0.083], n = 1,252), so K5 is not triggered.
- The real weights matter: PERM features add nothing to HAND (0.302 vs 0.303), and UBM + distance alone (0.294) edges out the full HAND set (0.303).

## What didn't hold up

- **P2's pass is mostly an instrument artefact.** NC 1993-2003 is all short-period (EH/EL, Md); SC is broadband (HH/BH, ML). HAND trained on short-period data collapses on SC (R^2 -0.17), and UBM loses less, giving +0.159. Trained on NC broadband (2005-06), HAND transfers well (SC MAE 0.404) and UBM adds nothing or slightly hurts (Z only -0.010 [-0.017, -0.003]; 3-component +0.026). That training set is small (1,609 traces), so this is suggestive, not final.
- **The 3-component secondary (44 NC stations)** gives only +0.008, and K2 kills it: 2 of 3 SNR tertiles include 0.
- **UBM features are almost a SNR meter:** UBM-only -> log snr R^2 = 0.96. The robust scaler does not remove amplitude ratios, so most of what UBM "knows" overlaps with HAND.
- **Depth (#20):** +0.031 AUC on Z only, -0.019 on 3-component, both near chance (0.58-0.61). Nothing to follow up.
- **Position (#13):** no artefact. Permuting or collapsing positions changes MAE by 0-4%.

## Kill-test scorecard

| | Primary (Z) | 3-component |
|---|---|---|
| P1 (>= 0.05, CI excl. 0) | fail (0.038) | fail (0.008) |
| P2 NC -> SC | pass (0.159), instrument-confounded | pass (0.210), same caveat |
| P3 UBM > PERM | pass (0.056) | pass (0.018) |
| K1 CI includes 0 | no | no |
| K2 SNR tertiles | not triggered | **triggered** |
| K3 position > 10% | no (<1%) | no (<=4.1%) |
| K4 transfer < 25% | no (confounded) | no (confounded) |
| K5 only M<2 | no (M>=3 largest) | M>=3 CI includes 0 |
| K6 depth | +0.031 AUC | -0.019 AUC |

## If anyone wants to push it

The one result worth a second look is the M >= 3 gain of +0.07 on short-period NC data. A clean retest needs a large same-instrument broadband training set (NC 2010+ HH, or SC trained on SC) with the same station x day CV. That is the test that separates "UBM reads P-wave shape" from "UBM is a scale-free amplitude proxy that survives instrument changes better than Pd". Non-commercial research only: no operational early-warning claim.
