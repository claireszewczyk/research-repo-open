# W5 single-channel sleep: results

All numbers come from `results/`: `summary.json`, `all_contrasts.json`, `scores.csv`, `per_night_kappa.csv`, `null_reps.csv`, `tables.md` and `boas/`.

The pre-registration is `docs/preregistration.md`. It was hashed at 09:47:57 UTC and uploaded to Drive at 09:48, before any fit. Deviations:
- D0–D2 were logged before any result.
- D3 and D5 are operational (fit order, an out-of-memory restart).
- **D4 matters:** the ds007181 shuffled-label null was stopped at 11 of 200 reps for compute, after its primary point estimate came out negative.

Kappa is always pooled over held-out scored windows (≤ 40 per stage per night, the W4 rule) with 5-fold night-held-out CV. Every block in every arm has ±2-epoch context, and every "z" uses label-free whole-night statistics. CIs come from a night bootstrap (B = 2000).

## Headline

**NULL. The mechanism claim is reversed.**

On a single frontal channel with no EOG/EMG, frozen UBM-base (z-scored per night) does not add to expert single-channel sleep features:
- **ds007181** (59 nights): −0.031 [−0.048, −0.014].
- **ds005207 Surrey** (19 nights): +0.001 [−0.028, +0.030].

UBM's added value is *larger* in the full montage with EOG/EMG than on one channel, in both labs (S1: −0.042 and −0.055, both CIs below 0). On a real wearable headband channel (BOAS, AF7, 60 people) the gain is +0.002 [−0.021, +0.026].

## Data actually used

| | ds007181 | ds005207 (Surrey) | ds005555 BOAS headband (bonus) |
|---|---|---|---|
| nights built / analysed | 59 / 59 | 19 / 19 | 60 / 60 (one per person) |
| scored windows | 11,800 | 3,800 | 10,323 |
| build failures | none | none | none |
| epochs embedded per night (scored ±2 + 100 z-epochs) | ~600–650 of ~900 | ~700–760 of ~1,430 | ~500–650 of ~1,000 |

## Primary (condition A = F4-M1 only; Holm over 2; both must pass)

| dataset | κ HANDz | κ UBMz-b+HANDz | Δ [95% CI] | p | Holm p | shuffled null p | pass |
|---|---|---|---|---|---|---|---|
| ds007181 | 0.622 | 0.591 | **−0.031 [−0.048, −0.014]** | 1.00 | 1.00 | 1.00 (11 reps, D4) | no |
| ds005207 | 0.653 | 0.654 | **+0.001 [−0.028, +0.030]** | 0.45 | 0.91 | 0.45 (200 reps) | no |

**Per night:**
- ds007181: 27% of nights improved; the median night lost −0.028.
- Surrey: 47% improved; the median night changed by 0.000.

**Shuffled-label null:**
- Surrey: mean −0.001, SD 0.022, 95th percentile +0.029.
- ds007181: 11 reps, mean −0.001, SD 0.010, 95th percentile +0.014. All 11 lie above the observed −0.031, so p = 1.0.

**My predictions vs results:**
- Primary Δ: predicted +0.015 / +0.030; got −0.031 / +0.001.
- S1: predicted +0.015 / +0.020; got −0.042 / −0.055.
- Verdict: predicted NULL 55%, WEAK 20%, KILLED 17%, STRONG 8%. It came out NULL, but for a stronger reason than power: the direction is wrong in the larger lab.

## Secondary family (Holm over 8)

| test | ds007181 Δ [CI] (Holm p) | ds005207 Δ [CI] (Holm p) |
|---|---|---|
| **S1 mechanism: gain in A > gain in C** | **−0.042 [−0.065, −0.021] (1.0)** | **−0.055 [−0.082, −0.031] (1.0)** |
| S2 N1 F1 (A) | −0.024 [−0.052, +0.004] (1.0) | +0.011 [−0.039, +0.058] (1.0) |
| S2 REM F1 (A) | −0.011 [−0.034, +0.012] (1.0) | −0.004 [−0.043, +0.037] (1.0) |
| S3 learned weights: UBMz-b+HANDz vs PERMz-b+HANDz (A) | **+0.068 [+0.053, +0.083] (0.004)** | **+0.088 [+0.067, +0.112] (0.004)** |

**S1 (the key mechanism claim) is significantly the wrong way in both labs.** The UBMz gain in each condition:

| condition | ds007181 | ds005207 |
|---|---|---|
| A: F4 only | −0.031 | +0.001 |
| A: C4 only | −0.038 | −0.017 |
| A: Fp2 only (ds007181) | −0.020 | — |
| B: F4 + C4 | −0.018 | +0.022 |
| **C: full montage + EOG/EMG** | **+0.011 [+0.001, +0.022]** | **+0.057 [+0.028, +0.092]** |

UBM's added value rises with the number of EEG channels it sees.

**How much of the C gain is UBM-specific?** In Surrey, scrambled weights also gain in C: PERMz-b+HANDz − HANDz = +0.030 [+0.012, +0.051], and UBMz beats PERMz there by only +0.027. In ds007181, PERMz gets nothing in C (−0.005), and UBMz beats it by +0.016 [+0.004, +0.027]. So part of the full-montage gain is generic (random features of six channels), and a small part is learned.

**S3 holds everywhere.** Real weights beat scrambled weights by large margins. Alone in A: UBMz-b 0.581 vs PERMz-b 0.454 (ds007181), and 0.634 vs 0.503 (Surrey). UBM's embedding carries real sleep information on one channel; it just isn't *additional* to HANDz.

## Kill tests

They do not decide the verdict, because the primary failed. They are reported as pre-registered.

| kill | ds007181 | ds005207 | fires? |
|---|---|---|---|
| K1 PERMz matches UBMz | PERMz-b+HANDz − HANDz = −0.099; S3 p = 0.0005 | −0.087; S3 p = 0.0005 | no |
| K2 one or two subjects | drop sub-61, sub-63 → −0.036 [−0.053, −0.020] | drop sub-028, sub-013 → −0.011 [−0.041, +0.015] | yes (trivially: no gain to begin with) |
| K3 C4 only (eye-movement leakage) | −0.038 [−0.054, −0.020] | −0.017 [−0.047, +0.016] | yes (trivially) |
| K4 time of night | with TIME on both sides −0.032 [−0.050, −0.015]; TIME alone κ = 0.109 | −0.000 [−0.027, +0.027]; TIME alone κ = 0.191 | yes (trivially) |

**K3 reading.** The user's rule was: "if the gain exists only on frontal channels and vanishes on central ones, say UBM is reading eye movements." There is no frontal gain to explain. F4 vs C4 differ by +0.007 [−0.012, +0.024] (ds007181) and +0.018 [−0.008, +0.045] (Surrey): slightly better on the frontal channel, as eye-movement pickup would predict, but not significant. Fp2, the most eye-contaminated channel available, gives −0.020.

**K4 reading.** Time of night carries almost nothing once HANDz is in (HANDz+TIME − HANDz = +0.004 and −0.004).

## What the missing channels are worth to HAND itself

- **EOG/EMG features added to single-channel HANDz:** +0.074 [+0.049, +0.101] (ds007181) and +0.045 [+0.015, +0.077] (Surrey). With EOG/EMG present, UBMz again subtracts: −0.047 and −0.012.
- **Full montage + EOG/EMG vs F4 alone, for HANDz:** +0.042 and +0.037.

So the information a single channel lacks is real and large, and handcrafted EOG/EMG features recover it. UBM on the remaining channel does not.

## Per-stage F1 (UBMz-b+HANDz − HANDz)

| condition | dataset | W | N1 | N2 | N3 | REM |
|---|---|---|---|---|---|---|
| A (F4) | ds007181 | −0.017 | −0.024 | **−0.041** | −0.011 | −0.011 |
| A (F4) | ds005207 | **+0.051** | +0.011 | **−0.046** | −0.003 | −0.004 |
| C | ds007181 | **+0.025** | +0.006 | −0.000 | −0.000 | **+0.014** |
| C | ds005207 | **+0.090** | **+0.079** | +0.022 | +0.003 | +0.029 |

On one channel UBM costs N2 in both labs and buys some Wake in Surrey. In C its gains are in Wake, N1 and REM, the stages where eye movements and muscle tone help most. That fits UBM picking up arousal and eye-movement texture when several channels give it a spatial view.

## Raw vs z and UBM-small (descriptive)

- **z-scoring helps UBM alone in every condition** (A: +0.020 and +0.029; C: +0.033 and +0.039). This replicates W4.
- **UBM-small is no better than base.** UBMz-s+HANDz − HANDz in A is −0.024 (ds007181) and −0.021 (Surrey).
- **HANDz vs HAND in A:** +0.012 (ds007181) and +0.037 (Surrey).

## Bonus: BOAS wearable headband (ds005555, AF7 alone, 60 people, human PSG consensus labels)

| | κ |
|---|---|
| HAND | 0.675 |
| HANDz | 0.673 |
| UBMz-b alone | 0.667 |
| UBMz-b+HANDz | 0.676 (Δ +0.002 [−0.021, +0.026]) |
| PERMz-b+HANDz | 0.593 (Δ −0.080) |
| UBMz-s+HANDz | 0.666 (Δ −0.008) |
| TIME alone | 0.237 |

- **Time of night:** with TIME on both sides the gain is −0.007 [−0.030, +0.017].
- **Per night:** 57% of nights improved; the median gain was +0.013.
- **Per-stage F1:** W +0.031 [+0.002, +0.064]; nothing else moves.
- **Scrambled weights:** UBMz beats PERMz by +0.083.
- **What this means:** on a real forehead headband, UBM alone is about as good as 41 expert features, but the two are redundant.
- **Not run:** a BOAS shuffled null (same cost problem as D4). With Δ = +0.002 it would not matter. Full numbers: `results/boas/`.

**A post-hoc footnote, not a finding.** On the headband, the *raw* (not z-scored) UBM arms do a little better than the z-scored ones:
- UBM-b+HANDz − HANDz = **+0.021 [−0.002, +0.044]** (uncorrected p = 0.038).
- UBM-s+HANDz − HANDz = +0.022 [−0.001, +0.045].
- UBM-b+HANDz − UBMz-b+HANDz = +0.019 [+0.004, +0.034].

Both CIs on the gain over HANDz include 0. This is one of about 20 uncorrected descriptive BOAS contrasts. And the same raw arms were *negative* on the PSG single channels (UBM-b+HANDz in A: −0.032 ds007181, −0.018 Surrey; UBM-s+HANDz: −0.015, −0.032). I don't count it as a lead. If anyone retests the headband, raw UBM-small+HANDz is the arm to pre-register.

## Caveats

- Two labs; Surrey is small (MDE ≈ 0.033). ds007181 is well powered and shows a significant *negative* effect, which a power argument cannot rescue.
- **The ds007181 shuffled null has 11 reps, not 200 (D4).** It cannot change the verdict.
- **Stage-balanced test sets** (≤ 40 epochs per stage per night), as in W4. This is not natural-night clinical accuracy.
- **The probe is fixed, L2 logistic regression with C = 0.1, on 5 × 768 UBM columns.**
  - A probe with more regularisation, PCA, or a small sequence model might extract UBM's single-channel information better.
  - But the same probe let UBM add in C. And on one channel UBMz alone stayed below HANDz alone in both labs (−0.041 and −0.019), so the shortfall is not only in the combination.
- **The readout covers part of each epoch.** UBM sees 7–23 s of each 30-s epoch (W4 readout); HAND sees all 30 s. Context covers neighbours for both.
- **F4 is not Fpz.** The Fp2 arm (ds007181) and the AF7 headband bracket it, and neither shows a gain.
- ds007181 includes 27 zoster-associated neuralgia patients. Group was never used. Research use only; no diagnosis claims.
