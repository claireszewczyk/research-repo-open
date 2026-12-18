# W4 label efficiency: results

All numbers come from `results/` (`summary.json`, `all_contrasts.json`, `curves.csv`, `aulc.csv`, `per_draw_scores.csv`, `tables.md`). Plot: `results/learning_curves.png`. Pre-registration: `docs/preregistration.md` (SHA-256 in `docs/00_hashes.txt`). Deviations D0–D4 are in `docs/deviations.md`. D4 (the post-hoc exploratory arms) was added after the primary result was seen.

## Headline

**NULL, and the wrong way round.** With only 1, 2 or 4 labelled people, adding frozen UBM-base to level-free handcrafted features did not help. The pooled area under the small-N learning curve changed by **−0.007** (95% CI −0.016 to +0.004; one-sided p = 0.89, Holm p = 1.0). The shuffled-label null put the observed value at its 84th percentile (p = 0.84). UBM's added value **grows** with labelled people instead of shrinking. It is +0.019 at N = all (CI +0.006 to +0.033), and the pre-registered shape test S1, Δ(N ≤ 4) − Δ(N = all), is **−0.026 (CI −0.040 to −0.012)**. That is significantly the opposite of the foundation-model story. I predicted this direction before running (predicted pooled Δ +0.008, S1 ≤ 0, NULL most likely).

## Data actually used

| task | people | fixed test | pool (N = all) | windows | metric |
|---|---|---|---|---|---|
| Sleep staging, 5 class (ds005555 BOAS PSG) | 56 | 20 | 36 | 9,367 epochs | kappa |
| Eyes open vs closed (ds004148) | 60 | 20 | 40 | 2,400 | AUC |
| Motor imagery left/right (ds004362, OpenNeuro) | 105 | 35 | 70 | 4,725 | AUC |

Every person built without error (221 of 221). There were 40 draws per N for N ≤ 4 and 20 for N = 8 and 16. In total, 11,592 probe fits (72 curves × 161 draws) went into the main curves and 72,000 into the null.

## Learning curves (C = 0.1, mean over draws)

| task | arm | N=1 | N=2 | N=4 | N=8 | N=16 | N=all |
|---|---|---|---|---|---|---|---|
| Sleep κ | HAND (raw) | 0.375 | 0.478 | 0.562 | 0.626 | 0.679 | 0.728 |
| | HANDz | 0.495 | 0.555 | 0.621 | 0.661 | 0.697 | 0.724 |
| | UBM-base alone | 0.455 | 0.546 | 0.626 | 0.672 | 0.714 | 0.760 |
| | **UBM-base+HANDz** | 0.479 | 0.568 | 0.642 | 0.683 | 0.731 | 0.769 |
| | PERM-base+HANDz | 0.424 | 0.510 | 0.588 | 0.621 | 0.657 | 0.689 |
| | RF-HANDz | 0.460 | 0.533 | 0.603 | 0.639 | 0.679 | 0.711 |
| EO/EC AUC | HAND (raw) | 0.886 | 0.918 | 0.939 | 0.967 | 0.978 | 0.987 |
| | HANDz | 0.966 | 0.979 | 0.990 | 0.996 | 0.999 | 1.000 |
| | UBM-base alone | 0.936 | 0.945 | 0.952 | 0.965 | 0.973 | 0.986 |
| | **UBM-base+HANDz** | 0.962 | 0.976 | 0.985 | 0.992 | 0.997 | 0.999 |
| | PERM-base+HANDz | 0.949 | 0.974 | 0.987 | 0.995 | 0.998 | 0.999 |
| | RF-HANDz | 0.955 | 0.978 | 0.990 | 0.996 | 0.999 | 1.000 |
| MI AUC | HAND (raw) | 0.519 | 0.533 | 0.550 | 0.583 | 0.596 | 0.622 |
| | HANDz | 0.538 | 0.557 | 0.576 | 0.608 | 0.614 | 0.648 |
| | UBM-base alone | 0.507 | 0.513 | 0.527 | 0.550 | 0.578 | 0.625 |
| | **UBM-base+HANDz** | 0.519 | 0.530 | 0.550 | 0.586 | 0.608 | 0.662 |
| | PERM-base+HANDz | 0.524 | 0.541 | 0.558 | 0.590 | 0.601 | 0.661 |
| | RF-HANDz | 0.528 | 0.547 | 0.565 | 0.594 | 0.599 | 0.637 |

Every arm, with CIs and AULCs, is in `results/tables.md`.

## Confirmatory family (Δ AULC for N ≤ 4; Holm over 6)

| test | Δ [95% CI] | p | Holm p | pass |
|---|---|---|---|---|
| **H1 pooled UBM-b+HANDz − HANDz** | **−0.007 [−0.016, +0.004]** | 0.890 | 1.000 | no |
| H2 sleep | +0.008 [−0.016, +0.032] | 0.258 | 1.000 | no |
| H3 eyes open/closed | −0.004 [−0.019, +0.011] | 0.609 | 1.000 | no |
| H4 motor imagery | −0.024 [−0.035, −0.014] | 1.000 | 1.000 | no (significantly negative) |
| H5 pooled UBM-b+HANDz − PERM-b+HANDz | +0.017 [+0.010, +0.025] | 0.0005 | 0.003 | yes |
| H6 pooled UBM-b+HANDz − RF-HANDz | +0.006 [−0.005, +0.017] | 0.131 | 0.655 | no |

Shuffled-label null (200 reps, first 20 draws): observed pooled Δ −0.0060, null mean +0.0005, null 95th percentile +0.0097, p = 0.84. The null sits at zero, as it should, so the pipeline does not manufacture a gain.

Because H1 failed, the kill tests do not apply. For the record: K1 (PERM) would not fire, K2 (dimension twin) would fire (H6 is not significant), and K3 (single task) would fire (dropping sleep leaves −0.014).

## Secondary results

- **S1, the label-efficiency shape:** −0.026 [−0.040, −0.012]. The UBM gain is larger with many labels than with few.
- **S2, catch-up N:** HANDz never "catches up" because it is never behind at small N. In sleep, the UBM-b+HANDz − HANDz gap goes −0.015, +0.013, +0.021, +0.022, +0.034, +0.045 for N = 1, 2, 4, 8, 16 and all. In MI, it is negative up to N = 16 (−0.019 to −0.026) and only turns positive at N = 70 (+0.014). In EO/EC, it is within ±0.005 at every N (HANDz is at ceiling by N = 4).
- **S3, UBM-small:** UBM-s+HANDz − HANDz = −0.008 [−0.016, +0.001]. Same picture as base.
- **S4, arms alone:** UBM beats its scrambled twin by about +0.09 on sleep and EO/EC (base and small alike), but not on MI. UBM-base alone is below HANDz at small N (−0.030 pooled) and level with it at N = all.
- **S5, C sensitivity:** Δ AULC(UBM-b+HANDz − HANDz) = +0.000 [−0.009, +0.010] at C = 0.01 and +0.002 [−0.009, +0.013] at C = 1. The null does not depend on the fixed regularisation strength.
- **S6, sleep balanced accuracy:** see `tables.md`. It follows kappa.
- **S7, attention pooling:** helps sleep only (+0.028 over token mean at N ≤ 4); see the section below.

## Why: wider probes pay a price at small N

At N ≤ 4, appending any block of extra columns to HANDz lowers the score. Scrambled UBM costs −0.024, random features of HANDz itself cost −0.012, and real UBM costs −0.007 (all pooled Δ AULC at C = 0.1). Real UBM is clearly better than scrambled UBM (H5) and roughly matches a same-width random expansion (H6, n.s.). So the information UBM carries about pays for the extra width at small N, and no more. Only with dozens of labelled people does the information win: +0.045 kappa in sleep at N = 36, which reproduces the home-turf scorecard's +0.041.

## Level-free HAND matters most at small N

Z-scoring HAND per person (HANDz − HAND) is worth +0.056 pooled AULC at N ≤ 4 (sleep +0.083, EO/EC +0.063, MI +0.023), but only +0.011 at N = all. Against raw HAND, UBM looks like a label-efficiency win: HAND+UBM-b − HAND = +0.031 at small N. That "win" disappears against HANDz, which is the W3 mouse lesson again: UBM's processor rescales every recording, so it partly stands in for normalisation that HAND lacks. **This is the most useful practical finding: at small N, normalise per person before anything else.**

## Exploratory and post hoc: UBM z-scored per person (not confirmatory)

UBMz-base+HANDz (UBM embeddings also z-scored per person) was a pre-registered exploratory arm. Its scrambled twin (PERMz) was added post hoc (D4) after I had seen the results.

| contrast (Δ AULC N ≤ 4) | pooled | sleep | EO/EC | MI | pooled at N = all |
|---|---|---|---|---|---|
| UBMz-b+HANDz − HANDz | +0.016 [+0.009, +0.024] | +0.049 [+0.033, +0.068] | +0.014 [+0.007, +0.024] | −0.015 [−0.025, −0.006] | +0.030 [+0.018, +0.042] |
| PERMz-b+HANDz − HANDz (post hoc) | −0.017 [−0.023, −0.011] | −0.037 | −0.000 | −0.015 | −0.017 |
| UBMz-b+HANDz − PERMz-b+HANDz (post hoc) | +0.033 [+0.028, +0.038] | +0.086 | +0.014 | −0.000 | +0.047 |
| UBMz-b − UBM-b (post hoc) | +0.038 [+0.026, +0.051] | +0.056 | +0.049 | +0.010 | +0.021 |

Per-person normalisation of UBM's embeddings helps at every N in sleep: kappa at N = 1 rises from 0.479 to 0.544, against HANDz at 0.495. Scrambled weights do not get the same benefit. But three things keep this from being a label-efficiency result. It is still larger at N = all (+0.030) than at N ≤ 4 (+0.016). It is negative in MI. And EO/EC is so close to ceiling (0.99+) that its +0.014 is tiny in practice. It is a readout-setup finding, chosen after seeing the data, so it needs its own pre-registered test before anyone relies on it.

## S7 attention pooling (pre-registered secondary, descriptive)

On the first 10 draws, attention pooling over UBM-base tokens (CHECK readout recipe, unchanged) beat token-mean UBM-base in sleep: Δ AULC +0.028 [+0.011, +0.047]. It was level in EO/EC (+0.008 [−0.000, +0.016]) and worse in MI (−0.010 [−0.017, −0.003]). Its scrambled twin (ATT-pb) was far behind on sleep and EO/EC (+0.19 and +0.23), but not on MI, where ATT-b lost to ATT-pb (−0.017).

| task | readout | N=1 | N=2 | N=4 | N=all |
|---|---|---|---|---|---|
| Sleep κ | ATT-base | 0.484 | 0.616 | 0.678 | 0.746 |
| | UBM-base token mean | 0.472 | 0.580 | 0.649 | 0.760 |
| | HANDz (same 10 draws) | 0.499 | 0.599 | 0.637 | 0.724 |
| | ATT-PERM-base | 0.314 | 0.422 | 0.458 | 0.562 |
| EO/EC AUC | ATT-base | 0.959 | 0.952 | 0.956 | 0.987 |
| | HANDz (same 10 draws) | 0.975 | 0.969 | 0.994 | 1.000 |
| MI AUC | ATT-base | 0.504 | 0.505 | 0.506 | 0.667 |
| | HANDz (same 10 draws) | 0.535 | 0.567 | 0.569 | 0.648 |

Attention alone edges HANDz in sleep at small N: AULC 0.599 vs 0.583 on the same 10 draws, a +0.016 difference that is descriptive with no CI. The margin at N = all is similar (+0.022), so this is also not a label-efficiency shape. In EO/EC and MI it stays below HANDz at small N. This matches the CHECK readout finding that attention helps sleep. It does not change the verdict.

## Caveats

- One fixed test set per task (20, 20 and 35 people). The hierarchical bootstrap resamples those people, but a different test set would shift absolute scores somewhat.
- Kappa and AUC are pooled as if they were the same unit, as in past runs. The per-task results tell the same story, so the conclusion doesn't depend on that choice.
- EO and EC are separate files in ds004148. HANDz and UBMz are normalised per person (both files pooled), never per file, so per-file normalisation could not erase or leak the label. UBM's processor still scales each file on its own (official usage, as in the scorecard).
- Z-scoring uses each test person's own unlabelled windows (transductive, label-free). It is applied identically to every z-scored arm.
- Single dataset per task, so nothing here speaks to transfer across labs. That question belongs to the W3 cross-lab sessions.
- Research use only. No diagnosis claims.
