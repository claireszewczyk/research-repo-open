# Results: idea #87

Run 2026-12-16, 02:10 to 04:10 UTC, CPU only, $0 GPU. All numbers come from `results/main_results.json`. Per-subject scores are in `results/subject_scores_cross_pair.json`. Synthetic dry-run outputs sit in `results/dryrun_synthetic/` and aren't real data.

## Headline

**The drug test didn't run.** No psychedelic EEG or MEG is reachable from this environment (details in the pre-registration, section 0). What did run was everything the drug test depends on, and it came back **BROKEN** under the pre-registered grade.

The reason isn't that infants and adults are hard to tell apart. They're too easy. UBM, scrambled-weight UBM (PERM), the 15-feature HAND model and a 3-feature alpha-only model all separate infant from adult subjects at AUC 0.94 to 1.00, across sites and devices. Even probes trained on shuffled labels separate them often enough to put the cross-pair result inside the null after Holm correction. So the "infant direction" in UBM space isn't specific: almost any direction separates the groups. Removing alpha alone moved resting adults 71% of the way to "infant" in one of the two directions. A psychedelic result on this axis wouldn't be interpretable.

## Data actually used

| Role | Dataset | Who | Device | Subjects / windows kept |
|---|---|---|---|---|
| Pair A infants | ds005106 | awake, 5-12 months, 5 Hz picture stream (Sydney) | BrainVision R-net 32, 500 Hz | 34 / 938 (71 windows rejected) |
| Pair A adults | ds003825 | 10 Hz picture stream, same lab | BrainVision actiCap 63, 1000 Hz, 60-360 s slice | 34 / 1004 (16 rejected) |
| Pair B infants | ds004635 (swapped in, D4) | awake, 5-10 months, watching calm videos (Duke) | EGI HydroCel 128, 1000 Hz | 34 / 993 (27 rejected) |
| Pair B adults | ds004148 | eyes-open rest (Chongqing) | 61-ch, 500 Hz | 40 / 1200 (0 rejected) |
| K4 | ds004148 eyes-closed | same 40 adults | same | 40 |
| Exploratory | ds004577 eyes-closed | 79 infants, likely asleep | Medicid-style 21-ch, 200 Hz | 79 |

All signals went through the same steps: 18 common 10-20 channels, average reference, 0.5-30 Hz, 200 Hz, then UBM's own per-recording robust scaling. Windows are 8 s long, with at most 30 per subject.

## Pre-registered tests

| Test | Threshold | UBM | PERM | HAND | ALPHA | Pass? |
|---|---|---|---|---|---|---|
| H1 within-pair AUC, A / B | ≥0.90 | 1.000 / 1.000 | 0.985 / 1.000 | 1.000 / 1.000 | 0.978 / 0.999 | yes |
| H2 cross-pair AUC, A→B / B→A | ≥0.80, and both beat shuffled null after Holm | 0.999 / 0.992 | 1.000 / 0.944 | 1.000 / 0.998 | 1.000 / 0.974 | **no** (Holm p = 0.030 and 0.199) |
| H2-PERM, UBM minus PERM | ≥0.05 | +0.024 (CI 0.006 to 0.048), Holm p 0.014 | | | | **no** (margin too small) |
| H2-HAND, UBM minus HAND | ≥0.03 | −0.003, Holm p 0.88 | | | | **no** |
| K1, UBM minus ALPHA | ≥0.05 | +0.009, Holm p 0.26 | | | | **no** |
| K2 alpha-matched cross-pair AUC, A→B / B→A | ≥0.75, null p after Holm | 0.934 / 0.986 | 1.000 / 0.911 | 0.992 / 0.952 | 0.711 / 0.787 | **no** (Holm p 0.26; A→B kept only 11 vs 11 subjects) |
| K3 synthetic alpha removal, F mean of UBM directions | <0.50 | 0.454 (A→B 0.715, B→A 0.194) | 0.03 / 0.13 | 0.09 / 1.02 | 0.72 / 1.02 | yes, narrowly, and the two directions disagree |
| K5 age gradient in ds005106, probe trained on pair B | ρ<0 after Holm | ρ = −0.38, raw p 0.014, Holm p 0.069 | −0.06 | −0.19 | −0.47 (p 0.003) | **no** |
| H4 drug vs placebo | see pre-registration | not run | | | | **BLOCKED** |

Shuffled-label null (200 reps per direction): A→B observed 0.999, null mean 0.45, null 95th percentile 0.965, p 0.005. B→A observed 0.992, null mean 0.50, null 95th percentile 0.987, p 0.050.

**Readiness grade: BROKEN** (H2 fails on the Holm-corrected null).

Predictions against outcomes: I predicted cross-pair AUC of 0.80 and 0.75 and got 0.999 and 0.992. I predicted F_syn of 0.25 and got 0.45. I predicted HAND would tie UBM, and it did. I predicted a FRAGILE grade and it came out BROKEN. I expected the separation to be the hard part. It was the easy part, and its ease is what sinks it.

## Reported without thresholds

- **K4, natural eyes-closed to eyes-open** (ds004148 adults, probe A). UBM F = −0.05 (no movement, Wilcoxon p 0.61). ALPHA F = 0.08. Opening the eyes doesn't push adults toward "infant" on UBM, but band-stopping alpha does (K3, A→B 0.71). The probe reacts to an artificial alpha hole much more than to a real alpha drop. That makes "less alpha" twin effects depend on how the alpha goes away, which is hard to predict for a drug.
- **Calibration.** The pair-A probe gives resting adults a median P(infant) of 0.50, while scoring infants at 0.999. Ranking is near perfect but the absolute level shifts by site. "Closer to infant" in absolute terms means nothing across sites. Only within-subject differences could work.
- **Exploratory sleep check.** Likely-asleep ds004577 infants score 0.9997 on UBM, against 0.998 for awake ds004635 infants. UBM's infant axis doesn't tell infant sleep from infant wake. HAND does: 0.57 against 0.86.
- **Exploratory K5b** (ds004635 ages, probe A). UBM ρ −0.22 (p 0.10), PERM ρ −0.46 (p 0.003). The scrambled-weights model tracks infant age as well as or better than UBM here.

## Weird things, ranked by danger (silent-wrong first)

1. **Random probes find the infant axis.** In the shuffled-label null, about 1 rep in 20 gets AUC above 0.96 cross-pair. The infant/adult difference is the biggest axis of variance in UBM embeddings, so almost any direction picks it up. A round 3 that projects psychedelic EEG onto "the infant direction" could get a confident, wrong yes from any drug effect that moves embeddings along that big axis: a spectral change, a device change, or a different preprocessing step. This one could be silently wrong, so it's first.
2. **An artificial alpha hole reads as 71% infant** (UBM, probe A, scoring resting adults), while a natural alpha drop reads as 0%. The pass on K3 (mean 0.45) is luck of averaging two directions that disagree (0.71 and 0.19).
3. **Site shifts the absolute score.** Resting adults sit at P(infant) 0.50 under the pair-A probe. Any between-dataset "closer to infant" comparison would be mostly site.
4. **Scrambled weights do as well.** PERM is within 0.06 AUC of UBM everywhere and wins the alpha-matched A→B test (1.00 against 0.93). Mean-pooled tokens from a random network still carry the spectrum, and the spectrum is enough.
5. **Round 2's dataset notes were wrong twice.** ds003059 is fMRI, not MEG/EEG. ds004577 is mostly eyes-closed or labelled sleep, not infant wake. Any round 3 has to re-read the event files.
6. **Rejection is unequal.** 7% of infant windows hit UBM's clamp against 0-1.6% of adult windows. Small, but in the wrong direction for a clean comparison.
7. **Paradigms differ inside each pair.** Pair A compares 5 Hz with 10 Hz picture streams, and the 10 Hz stream sits inside the alpha band. Pair B compares videos with fixation. Cross-pair transfer still worked, so this probably isn't driving anything, but it isn't excluded.

## What it means for #87

The question "does a psychedelic brain sit closer to an infant brain in UBM space" needs an infant axis that's specific to development and that alpha or site doesn't move. Tonight's data say UBM doesn't offer one beyond what a 3-number alpha model gives. Infant vs adult is too big a difference to anchor a subtle claim: every model, including random weights, nails it, and an alpha hole moves adults far along it. Even with DMT EEG in hand, a positive answer would be indistinguishable from "the drug lowered alpha".
