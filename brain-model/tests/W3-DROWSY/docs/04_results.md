# W3 drowsy driving: results

Every number below comes from results/analysis.json, results/second_ds004118.json,
results/sleep_probe.json, results/exploratory.json and results/exploratory2.json. results/tables.md
lists every model, comparison and driver.

## Headline

**NULL.** Frozen UBM features don't add anything to the fatigue expert's handcrafted set (HANDz) for
predicting lane departures, with whole drivers held out. Adding UBM-small lowered the mean per-driver
AUC from 0.845 to 0.833 (Δ −0.012, 95% CI −0.028 to +0.001, one-sided p 0.93, Holm p 1.0). UBM-base
did the same (0.835, Δ −0.011, CI −0.019 to −0.002). The sleep probe's N1 score added +0.001 (CI −0.002
to +0.005, Holm p 0.88). Scrambled-weight (PERM) encoders lost about the same amount as the real ones,
so no real encoder beat its PERM twin (small +0.003, CI −0.009 to +0.014; base +0.001).

The pre-registered rules give NULL mechanically. Nothing was overridden.

## Sample

- 22 drivers from ds004120 (8 at site T1 with 64 channels, 14 at site T3 with 256 channels), 615
  departure/control pairs, 16 to 40 per driver. No drawn file failed the flat screen, so no reserve
  was used. One file (sub-108) has one flat cap channel outside the 19 used.
- Time-on-task matching worked. A model using only time on task scored 0.511 (K2 bar < 0.60).
- Second dataset: 20 ds004118 Calibration recordings from 20 people not in the primary sample, 150 pairs.
- Achieved SD of the per-driver Δ was 0.036, so the run had about 0.8 power to see a true +0.02
  (one-sided α 0.05). The observed Δ sits on the wrong side of zero, so low power doesn't explain the null.

## Main models (mean per-driver AUC, leave one driver out)

| model | AUC |
|---|---|
| HAND (raw) | 0.857 |
| HANDz (pre-registered comparator) | 0.845 |
| UBMz-small + HANDz | 0.833 |
| UBMz-base + HANDz | 0.835 |
| PERM-small + HANDz | 0.830 |
| PERM-base + HANDz | 0.834 |
| N1 score + HANDz | 0.846 |
| steering/lane only (STEER) | 0.727 |
| eye + EEG handcrafted only (EYEEEGz) | 0.582 |
| UBMz-small alone | 0.663 |
| UBMz-base alone | 0.662 |
| PERM-small alone | 0.610 |
| time on task only | 0.511 |

The shuffled-label null (200 reps, labels swapped inside each pair) puts the UBM+HANDz model far above
chance (null mean 0.500, 95th percentile 0.535, observed 0.833, p 0.005). The UBM gain isn't above
its null (observed −0.012, null mean −0.002 with SD 0.018, p 0.74). Adding 32 PCA dimensions of UBM costs
about a hundredth of AUC through extra noise even when labels carry no signal.

## Kill tests

None could fire, because neither H1 nor H2 passed. For the record:

- K1a, EOG regressed out of the EEG and re-embedded (small): Δ −0.007 (CI −0.022 to +0.008).
- K1b, low-EOG pairs only (343 pairs): Δ −0.022 (CI −0.045 to −0.002).
- K4, PERM: real minus PERM gain +0.003 (small) and +0.001 (base), CIs span zero.
- K5, files with a flat cap channel dropped (21 drivers): Δ −0.017 (small), −0.008 (base).
- K6, per site: T1 +0.009 (small) and +0.006 (base); T3 −0.025 and −0.020. Jackknife range for small
  −0.015 to −0.009. Top driver's share of the positive gain 26%.
- K7, site decodability from z-scored features: HANDz 0.49, UBMz-small 0.49, UBMz-base 0.53, PERM 0.46.
  Per-recording z-scoring removed the site signal that sank the W3 mouse run.
- K3, steering alone 0.727; UBM-small + steering vs steering +0.010 (CI −0.014 to +0.037).

Within each driver (5-fold over pairs, secondary): HANDz 0.770, UBM-small + HANDz 0.765 (Δ −0.005,
CI −0.016 to +0.007), base Δ −0.006.

## The one place UBM carried signal

The pre-registered secondary that leaves out vehicle and context features did show something. UBM-small
added +0.072 AUC to the eye + EEG handcrafted set (0.582 to 0.654, CI +0.039 to +0.110, p 0.0007), and
base added +0.065 (p 0.0001). UBMz alone beat PERM alone by +0.053 (small, p 0.004) and +0.051 (base,
p 0.0004). So UBM picks up something in the EEG before a departure that blink, alpha and theta features
miss, and a scrambled network gets less of it.

The exploratory follow-ups (D4, run after seeing results) point to what that is.

- The signal is spread over the whole 30 s. UBMz-small alone scored 0.60, 0.64, 0.62 and 0.63 using
  only the 8-s window starting at −30, −22, −14 or −8 s. A last-second steering artefact would sit in
  the final window.
- Perturbation timing alone (count of lateral pushes in the window and seconds since the last one)
  scored 0.843, nearly all of HANDz's 0.845. In 99.7% of departure windows there was at least one push,
  against 82% of control windows.
- UBM added nothing on top of that context: UBM-small + context vs context −0.014 (CI −0.033 to +0.005),
  base −0.014. Without the vehicle block, eye + EEG + context with and without UBM gave 0.816 vs 0.829.

So in this simulator nearly every departure follows a lateral push the driver didn't correct in time.
UBM's EEG signal is most likely the brain and muscle response to the push and the correction, which
the perturbation timestamps already encode. That's premortem item 4 and boring twin T6.

## Second dataset (ds004118 Calibration, trained on all 22 primary drivers)

HANDz 0.879; UBM-small + HANDz Δ +0.000 (CI −0.016 to +0.015, p 0.49); base Δ −0.007; N1 Δ +0.005
(p 0.14). The eye + EEG secondary repeated for small (+0.054, CI +0.005 to +0.103, p 0.023) and not
clearly for base (+0.028, p 0.19). Same pattern as the primary: no gain over HANDz, a modest gain over
eye + EEG features alone. Caveat: same consortium, sites and simulator, and 15-min drives with little
fatigue.

## Sleep probe

Trained on 20 BOAS people, 7,443 windows. Person-grouped N1-vs-rest AUC 0.820 (gate 0.70 passed),
macro AUC 0.905. Relative delta power rose W 0.41, N1 0.45, N2 0.62, N3 0.87 (REM 0.50), which confirms
the stage codes. Its N1 score didn't help predict departures (+0.001).

## Predictions vs outcome

| | predicted | observed |
|---|---|---|
| HANDz | 0.86 | 0.845 |
| STEER | 0.84 | 0.727 |
| time on task only | 0.52 | 0.511 |
| eye + EEG only | 0.60 | 0.582 |
| UBMz-small alone | 0.62 | 0.663 |
| Δ small / base | +0.003 / +0.005 | −0.012 / −0.011 |
| eye + EEG + UBM gain | +0.02 | +0.072 |
| verdict | NULL | NULL |

I overestimated steering and underestimated how much UBM finds when vehicle and context features are
absent. I didn't foresee that perturbation timing alone would carry the task.

## Things that could be silently wrong

- On the 256 cap the 19 channels are the nearest electrodes to 10-20 positions, fed to UBM with
  standard 10-20 coordinates (errors of 1-2 cm).
- Two T1 drivers (sub-13, sub-15) have slow, wide VEOG deflections, so their blink features are weak
  even after D1. HAND still beat UBM there.
- The sleep probe was trained on 6 channels with a 6-channel common average; on driving data the same 6
  channels come from a full-cap average reference.
- Control windows need 10 calm seconds after them, which makes them quieter by construction. That helps
  HAND and UBM equally and is part of why AUCs are high.
