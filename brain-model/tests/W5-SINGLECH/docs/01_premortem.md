# W5 single-channel sleep: skeptic's demands, boring twins, premortem, kill tests

Written 2026-12-17, 09:40–09:46 UTC, before any fit on real features (see preregistration.md for exactly what had been touched).

## The claim under test

In "W4 UBMz sleep confirmation", per-night z-scored UBM-base embeddings (UBMz) added little to level-free handcrafted features (HANDz) on a 6-channel montage. When EOG/EMG features were added, the gain went away (K4 fired in both labs). One reading: UBM is mostly re-discovering eye and chin information that a full PSG hands you for free. If so, UBM should help *most* when that information is missing, i.e. on a single frontal EEG channel with no EOG or EMG, as on a sleep headband. That is the claim: **gain(UBMz-b+HANDz over HANDz) is positive in condition A (one channel), and larger in A than in C (full montage + EOG/EMG).**

## Skeptic's demands (what would make me believe it)

1. **Same context for every arm.** A single-channel stager needs neighbouring epochs. If UBM got context and HAND didn't (or the reverse), the comparison is meaningless. Fixed in advance: every block, for every arm, is the concatenation of epochs t−2 … t+2 (edge-replicated at the record boundaries). No sequence model.
2. **No label-chosen normalisation.** W4 found that z-statistics from the label-balanced scored sample inflate kappa by +0.013 to +0.022. Here every z-score uses label-free statistics: 100 epochs evenly spaced over the whole scored record of that night.
3. **A strong HAND, not a strawman.** HAND per channel = the W4 / CHECK home-turf per-channel block (band powers, relative powers, 1/f slope and offset, Hjorth, line length, spectral entropy, SEF90, peak alpha frequency, skew, kurtosis) plus sleep-specific features: δ/β, θ/α, σ/rest, δ/θ, α/δ ratios, SEF50, SEF95, spindle density and duration, slow-wave density and amplitude, K-complex count, permutation entropy (orders 3 and 5), zero-crossing rate, σ-envelope variability, and 0.5–2 Hz power. HAND sees the full 30-s epoch. UBM sees W4's two 8-s windows (7–23 s), so the setup favours HAND, not UBM.
4. **Subjects held out, within one lab at a time.** 5-fold night-held-out CV (each night is a different person in both primary datasets). Datasets are never pooled.
5. **Two labs, both must pass, Holm-corrected, and a shuffled-label null.**
6. **Scrambled weights must not get the gain.** PERM-base (every parameter tensor permuted, seed 7) and PERMz-base run in every condition.
7. **Not eye movements in disguise.** F4 is frontal and picks up eye movements. The same primary contrast is run on C4-M1 alone. If the gain is only frontal, the verdict says UBM is reading eye movements.
8. **Not the clock.** Sleep stage depends strongly on time of night (N3 early, REM late), and per-night drifts (electrode impedance, temperature) are also time-locked. A TIME model (hours since record start, fraction of night, its square) is run alone and added to both sides of the primary contrast.
9. **Not one or two people.** Drop the two nights with the largest per-night gain and recompute.

## Boring twins (cheaper explanations that would produce the same numbers)

| boring twin | how it would show up | test |
|---|---|---|
| Any 768 extra dims help a single-channel probe (width, not knowledge) | PERMz-b+HANDz gains as much as UBMz-b+HANDz | K1, S3 |
| Per-night normalisation, not UBM, does the work | HANDz already gets it; UBMz adds nothing | primary is vs HANDz (already z-scored) |
| Eye-movement leakage on the frontal channel | gain on F4, none on C4 | K3 (C4-only rerun) |
| Time-of-night / drift | TIME alone is strong; gain disappears with TIME in both arms | K4 |
| One or two odd nights | gain collapses when the top 2 nights are dropped | K2 |
| UBM simply re-encodes EOG/EMG | gain is large in A, absent in C | S1 (the key mechanism claim) |
| Label-chosen z-stats | — | ruled out by design (label-free night stats) |
| Lab fingerprint | — | ruled out by design (never across labs) |

## Premortem: "it is three hours from now and the result is wrong or useless. Why?"

1. **Surrey is underpowered again.** 19 nights; MDE ≈ 0.033 kappa and the W4 shuffled-null 95th percentile was +0.037. A real +0.02 would be called NULL. Mitigation: say so in the headline if it happens, and report ds007181 on its own terms.
2. **Context blows up the dimension** (UBM 768 × 5 = 3840) and the fixed C = 0.1 probe over-fits or under-fits. Every arm gets the same probe, and HAND (41 × 5) is small, so this hurts UBM more than HAND. If the UBM-alone arms collapse below HAND-alone, I will report it as a readout limitation, not as evidence that UBM lacks information. No re-tuning after seeing results.
3. **F4 is not Fpz.** Headbands sit at Fp/AF, closer to the eyes. F4 picks up less eye movement than a headband. So the A condition is "one frontal PSG channel", not a true headband. Mitigation: the ds007181 Fp2-M1 arm (descriptive) and the BOAS headband (AF7, bonus) bracket it.
4. **Single-channel UBM may be out of distribution** (it was trained on multi-channel recordings). That is part of the question, not a bug. It would show as UBM-b alone ≪ HAND alone in A.
5. **The build may crash on memory** (ds007181 at 1024 Hz with two workers). Mitigation: one retry per night, then drop and log. If ds007181 ends below 30 nights or Surrey below 15, that primary is BLOCKED.
6. **Stage-balanced test sets.** As in W4, kappa is on ≤ 40 epochs per stage per night, not on natural nights. Fine for comparing arms; not a clinical accuracy figure.
7. **I see a nice number and start "fixing" things.** Every analysis choice is in this file and the preregistration before any fit. Changes go into deviations.md with a timestamp before the affected result is seen.

## Kill tests (only decide the verdict if the primary passes; reported regardless)

- **K1 PERMz matches UBMz:** Δκ(PERMz-b+HANDz − HANDz) in A ≥ 50% of the primary Δ, or S3 unadjusted p ≥ 0.05.
- **K2 one or two subjects:** drop the 2 nights with the largest per-night Δκ; fires if the 95% CI lower bound ≤ 0.
- **K3 eye/muscle leakage into the frontal channel:** the primary contrast on C4-M1 alone. Fires if its CI lower bound ≤ 0 or its point estimate < 50% of the F4 gain in that dataset. If it fires, the write-up says: UBM is reading eye movements, not brain sleep.
- **K4 time of night:** Δκ(UBMz-b+HANDz+TIME − HANDz+TIME) in A. Fires if its CI lower bound ≤ 0 or point < 50% of the primary Δ. TIME-only kappa is reported alongside.

A kill fires if it fires in either primary dataset.
