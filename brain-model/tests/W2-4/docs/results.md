# Results — W2 #4, orca ecotypes through a human brain model

All numbers come from `results/summary.json` (pre-registered analyses) and `results/exploratory_posthoc.json` (post-hoc, flagged). Pre-registration hash: `docs/00_hashes.txt`.

**Data actually used.** DCLDE 2027 cuts: 9,128 clips (R 5,075, T 3,083, O 970) from 9 providers, 24 sites, 400 provider/site/day groups, all resampled to 16 kHz. DORI-Orcasound: 1,100 human-labelled segments (resident 578, background 406, other species 100, transient 16) from 1,085 files, cut into 6,109 two-second windows. Zero download failures and zero feature errors.

## Headline (primary metric = mean within-site pairwise AUC, provider held out, 18 site×pair cells)

| Arm | Within-site AUC | 95% CI (sites bootstrapped) | Shuffled null (200 reps): p | Predicted |
|---|---|---|---|---|
| **HAND** (bioacoustic, PCA-64) | **0.638** | 0.589–0.703 | 0.005 | 0.79 |
| HAND_full (no PCA) | 0.635 | 0.586–0.697 | – | – |
| UBM+HAND | 0.608 | 0.552–0.681 | – | 0.80 |
| **UBM** | **0.606** | 0.556–0.672 | 0.005 | 0.72 |
| UBM, time-scrambled calls (K5) | 0.595 | 0.544–0.667 | – | – |
| TWIN-FD (duration + 2 pitch medians) | 0.594 | 0.535–0.675 | – | 0.68 |
| UBM_full (no PCA) | 0.591 | 0.534–0.669 | – | – |
| PERM seed 8 | 0.559 | 0.509–0.613 | – | – |
| **PERM seed 7** | **0.552** | 0.507–0.607 | 0.015 | 0.68 |
| PERM seed 9 | 0.529 | 0.484–0.585 | – | – |

Null distributions: mean ≈ 0.50, 95th percentile 0.549 (UBM), 0.540 (PERM7), 0.568 (HAND). Every pre-registered arm I nulled is above chance, including scrambled weights.

**Pooled 3-class macro AUC (provider held out, sites pooled):** UBM 0.50, HAND 0.55, PERM7 0.46, TWIN 0.43. Once you leave a whole provider out and don't condition on site, nobody decodes ecotype from a single call much better than chance.

## Pre-registered tests (Holm over five)

| Test | Difference | 95% CI | p (one-sided) | Holm p | Pass? |
|---|---|---|---|---|---|
| H1 UBM > PERM7 (and null p 0.005) | +0.053 | +0.015 to +0.104 | 0.001 | 0.005 | **yes** |
| H2 UBM > HAND_best (primary) | −0.032 | −0.089 to +0.022 | 0.884 | 1.0 | **no** |
| H2 non-inferiority (lower CI > −0.02) | | lower CI −0.089 | | | **no** |
| H3 UBM+HAND > HAND_best | −0.030 | −0.079 to +0.020 | 0.877 | 1.0 | no |
| H4 DORI T1: UBM > PERM7 | +0.076 | −0.006 to +0.146 | 0.035 | 0.14 | no |
| H5 DORI T1: UBM > HAND | −0.257 | −0.370 to −0.122 | 0.9995 | 1.0 | no |

UBM also beats PERM seeds 8 (+0.047, p 0.006) and 9 (+0.076, p < 0.001). So K6 does not fire: the pretrained weights carry something a scrambled copy doesn't.

## Kill tests

| Kill | Result | Threshold | Fires? |
|---|---|---|---|
| **K1** frequency + duration twin | TWIN-FD 0.594 vs UBM 0.606 (Δ 0.012, CI −0.066 to +0.075) | TWIN ≥ UBM − 0.02 | **FIRES** |
| K2 within-day (2 usable days) | UBM 0.71 (0.97 on NorthBc 2014-01-09, 0.46 on StrGeoS2 2021-09-10); HAND 0.79; TWIN 0.78 | UBM < 0.55 | no (2 days only) |
| K3 site decoding, transients only (9 sites, day-grouped) | balanced accuracy UBM 0.59, PERM 0.49, HAND 0.77, TWIN 0.36 (chance 0.11); macro AUC 0.90 / 0.85 / 0.97 / 0.81 | flag if UBM ≥ 1.5× HAND above chance | no (HAND fingerprints sites *more* than UBM) |
| K4 duration-matched cells (3,488 clips kept) | UBM 0.588 (−0.018), HAND 0.623, TWIN 0.558 | UBM drop > 0.08 | no |
| K5 time scramble inside the call | UBM 0.595 vs 0.606 (−0.011, p 0.051) | drop < 0.02 ⇒ "bag of spectra" | yes (interpretive): UBM barely uses contour order |
| K6 PERM seeds | 0.552 / 0.559 / 0.529, all below UBM | any PERM ≥ UBM | no |
| **K7** original sample rate, inside mixed-rate sites | Strait of Georgia: HAND 0.998, UBM 0.66, PERM 0.68. UAF Field: HAND 0.95, UBM 0.73, PERM 0.75. Orcasound lab: not estimable (rate constant within day) | UBM or HAND > 0.75 | **FIRES** (HAND) |

Duration alone, within site: |AUC| 0.63 on average (signed 0.43 — transients' calls are longer).

## Second dataset: DORI-Orcasound (DCLDE-trained, OrcaSound provider excluded, 8,828 training clips)

| Test | UBM | PERM7 | HAND | UBM+HAND | TWIN-FD |
|---|---|---|---|---|---|
| T1 one-class resident detector, resident vs background (pre-registered, pooled) | 0.555 | 0.479 | **0.812** | 0.624 | 0.694 |
| T1, resident vs humpback/gray/minke | 0.611 | 0.495 | 0.381 | 0.590 | 0.273 |
| T1b discriminative P(resident), vs background | 0.557 | 0.543 | 0.412 | 0.587 | 0.400 |
| T2 resident vs transient (only 16 transient segments) | 0.588 | 0.490 | 0.345 | 0.593 | 0.341 |
| *Exploratory:* T1 within hydrophone, mean of 3 | 0.571 | 0.393 | 0.548 | 0.584 | 0.442 |

T1 by hydrophone (resident vs background): bush point UBM 0.46 / HAND 0.40; orcasound lab 0.57 / 0.48; port townsend 0.69 / 0.77.

**Why the pooled T1 can't be trusted (see danger list):** 95% of DORI background segments come from bush point and port townsend, while 74% of resident segments come from the orcasound-lab hydrophone (including the 2019 "OS" files). The pooled AUC therefore rewards any feature that tells hydrophones apart. HAND's 0.81 collapses to 0.40–0.77 inside each hydrophone.

## Secondary and exploratory

- Leave-one-*site*-out instead of provider (pre-registered secondary, fixed C): UBM 0.663, HAND 0.650, PERM7 0.592. The one place UBM edges HAND is when the held-out site's provider (and gear) is in training.
- *Exploratory (post hoc):* without the Strait of Georgia cell, where the instrument change is confounded with ecotype: UBM 0.597, HAND 0.633, TWIN 0.598, PERM7 0.541. Resident vs transient cells only: UBM 0.649, HAND 0.684, PERM7 0.602, TWIN 0.616. Offshore vs transient cells only: UBM 0.565, HAND 0.564, TWIN 0.632.
- UBM beats HAND in 8 of 18 cells and PERM7 in 13 of 18.

## Against the predictions (written before data)

I predicted UBM 0.72 / PERM 0.68 / HAND 0.79 / TWIN 0.68 and a NULL. The ordering came out as predicted (HAND > UBM > PERM), but every number is about 0.1 lower: ecotype from one short call, with the provider held out, is much harder than I assumed. That matches the DORI paper's own 33.6% top-1 on DCLDE ecotypes.

## Weird things, ranked by danger (most likely to be silently wrong first)

1. **The pooled DORI transfer number measures hydrophone, not orca.** Background and resident segments come from different hydrophones (above). Any pooled T1/T1b/T2 number, including HAND's striking 0.81, is mostly a site discriminator. H4 and H5 are uninformative, not negative. A fair transfer test needs resident and background segments balanced within each hydrophone-day.
2. **Within-site ≠ within-gear.** In the Strait of Georgia, 128-kHz recordings are mostly transient days and 64-kHz recordings mostly resident days, and HAND decodes that recorder rate at AUC 0.998 after resampling. So at least one primary cell partly rewards instrument identity, and HAND benefits more than UBM. Other sites could have unrecorded gear changes, which the metric can't see. Removing that cell (post hoc) doesn't change the ordering.
3. **DORI "background" is an assumption.** The labels come from a positive-unlabelled curation. "Human-reviewed, no species" may still contain faint calls.
4. **UBM is a bag of spectra here.** Scrambling frame order inside the call costs UBM only 0.011. The band-envelope route plus the 0.5-s token may simply not give UBM the pitch contour. That is a property of this input route, not proof that UBM can't read contours.
5. **K2 rests on two days.** One day gives UBM 0.97 and the other 0.46. That is not evidence either way.
6. **SAR = Southern Alaska Resident** is my reading of the DCLDE code. SAR sits only in a single-ecotype site, so it never enters the within-site metric, only training.
7. Inner C selection used PCA fitted on the outer training fold, not inside each inner fold. This is label-free and the same for every arm.
