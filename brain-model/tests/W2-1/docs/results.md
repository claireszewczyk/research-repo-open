# W2-1 results: reef soundscapes through a human brain model

Every number below is in `results/`. The pre-registration (`docs/preregistration.md`) was hashed at 13:38:50 UTC before any primary download (`docs/00_hashes.txt`). Deviations D1-D10 are in `docs/deviations.md`. Analysis run: 16:40 UTC (first run); 16:54 UTC (deterministic rerun after the D9 bug fix; every main-arm number was identical).

**Headline: NULL for the brain model.** On held-out countries, frozen UBM features don't beat chance (within-country site AUC 0.695, p = 0.089). They score **0.20 below** the handcrafted set (95% CI −0.42 to −0.02) and **exactly tie** the scrambled-weight model (0.695 vs 0.695). With the same design, the reef acousticians' standard indices **do** separate healthy from degraded reefs in countries they never saw (HAND-ECO 0.898, p = 0.003; HAND-MAX 0.898, p = 0.002).

## Data actually used

- MARRS: 70 shards (49 GB, streamed, audio deleted), 15,620 one-minute clips extracted. **Primary set: 10,177 clips from 31 H/D sites plus 8 R sites.** Australia 900 H / 900 D / 200 R; Indonesia 1,800 / 1,800 / 1,200 (hour-only matched, D1); Kenya 600 / 600; Maldives 294 / 203; Mexico 900 / 600 / 200. Strict (date, hour) matching applies in Australia, Kenya, Maldives and Mexico; Indonesia fell back to hour-only matching under the pre-registered rule.
- SurfPerch: the provided 1280-d embeddings for every selected clip (mean of 12 five-second windows; 100% of clips found).
- Moreton Bay: 19 WAVs at 48 kHz, which gave 68 whole-minute clips (11 healthy files, 8 degraded).
- K-int passed: 0 site/config/prefix mismatches and 0 duplicate filenames across 15,631 selected clips. All HAND rows were finite. Every arm has the same 10,177 primary clips.

## P0 and P1: held-out-country H vs D (within-country site AUC; 59 H-D pairs; null = 1,000 within-country label permutations)

| Arm | WC-AUC | p (null) | Pooled AUC (R3-1 metric) | Australia (9 pairs) | Indonesia (36) | Kenya (4) | Maldives (4) | Mexico (6) |
|---|---|---|---|---|---|---|---|---|
| **UBM** (route B) | **0.695** | 0.089 | 0.558 | 0.33 | 0.81 | 0.50 | 1.00 | 0.50 |
| PERM (scrambled weights) | 0.695 | 0.117 | 0.638 | 0.44 | 0.67 | 0.75 | 1.00 | 1.00 |
| HAND-ECO (13 indices) | **0.898** | **0.003** | 0.579 | 1.00 | 0.92 | 0.25 | 1.00 | 1.00 |
| **HAND-MAX** (108) | **0.898** | **0.002** | 0.700 | 0.89 | 0.94 | 0.25 | 1.00 | 1.00 |
| UBM+HAND-MAX | 0.780 | 0.027 | 0.600 | 0.33 | 0.92 | 0.00 | 1.00 | 1.00 |
| LEVEL (band RMS + snap rate) | 0.847 | 0.006 | 0.625 | 0.89 | 0.83 | 0.50 | 1.00 | 1.00 |
| SURF (SurfPerch, reef model) | 0.797 | 0.026 | 0.633 | 0.44 | 0.86 | 0.75 | 1.00 | 0.83 |
| ROUTE-A (×100 slow-down) | 0.763 | 0.036 | 0.633 | 0.67 | 0.75 | 0.50 | 1.00 | 1.00 |
| UBM-PR (phase-randomised envelopes) | 0.390 | 0.766 | 0.454 | 0.00 | 0.36 | 0.50 | 0.75 | 0.83 |

The null's 99th percentile is 0.81 for UBM: this design can only reach p < 0.01 at WC-AUC ≥ ~0.82 (pre-registered expectation ≈ 0.80).

**Holm family (one-sided, site bootstrap 2,000):**

| Test | Δ | 95% CI | p (one-sided) | p (Holm) | Threshold | Pass |
|---|---|---|---|---|---|---|
| P1 UBM − HAND-MAX | **−0.203** | −0.424 to −0.017 | 0.985 | 1.0 | ≥ +0.05 | **no** (significantly worse) |
| P1b UBM+HAND-MAX − HAND-MAX | −0.119 | −0.305 to +0.051 | 0.950 | 1.0 | ≥ +0.03 | **no** (adding UBM hurts) |
| P1c UBM − PERM | 0.000 | −0.136 to +0.169 | 0.564 | 1.0 | ≥ +0.05 | **no** |

Secondary differences: UBM − HAND-ECO −0.203 (−0.42 to +0.02); SURF − HAND-MAX −0.102 (−0.34 to +0.08); SURF − UBM +0.102 (−0.10 to +0.31); UBM − LEVEL −0.153 (−0.41 to +0.12); UBM − UBM-PR +0.305 (+0.10 to +0.51); HAND-MAX − HAND-ECO 0.000.

## P2: Moreton Bay transfer (train on all 31 MARRS sites; file-level AUC, 11 H vs 8 D; 10,000 label shuffles)

| Arm | AUC | p |
|---|---|---|
| UBM | 0.716 | 0.064 |
| PERM | 0.420 | 0.73 |
| HAND-ECO | **0.000** | 1.0 |
| HAND-MAX | **0.000** | 1.0 |
| LEVEL | **0.000** | 1.0 |
| UBM+HAND-MAX | 0.557 | 0.36 |
| ROUTE-A | 0.750 | 0.038 |
| UBM-PR | 0.614 | 0.22 |

On the letter of the pre-registration, P2 "passes" (UBM 0.716 > 0.65 and > HAND-MAX). Read it with care (danger #1 below). Moreton is **one healthy site vs one degraded site** on new gear. Healthy Myora is 0.2-0.5 log10 units (≈ 4-10 dB) **quieter** than degraded Goat Island in every band (mean band log-RMS, H vs D: −2.94/−2.44, −3.26/−2.81, −3.01/−2.78, −2.54/−2.33, −2.56/−2.33), with a higher snap rate (73 vs 69 /s). Every level-carrying model learned "louder = healthy" from MARRS, so it ranks all 19 files exactly backwards. UBM never sees level, so it escapes that inversion, but its 0.72 is a single site-pair comparison at p = 0.064.

## P3 (#2): restored sites between H and D? (LOCO model of their country)

Fails for every arm. Under UBM, the R mean is between in 0 of 3 countries; R sits on the H side in all three (Australia, Indonesia, Mexico). UBM puts 4 of 6 Indonesian R sites between. HAND-MAX and HAND-ECO put all 6 Indonesian R sites between, but not Australia's or Mexico's (1 R site each), so they're between in 1 of 3 countries. SurfPerch: R on the H side in all 3 (Australia's and Mexico's R score above their country's H mean). Same direction as R3-1 and the MARRS team's own finding ("restored reefs sound healthy"). `results/restored_placement.csv`.

## Kill tests and twins

| Test | Result | Fires? |
|---|---|---|
| K-int integrity | 0 mismatches, 0 duplicates | no |
| **K0 positive control** (day vs night, LOCO, clip AUC; mean over countries with both classes, D9) | UBM **0.893** (AU 0.96, ID 0.91, KE 0.92, MX 0.78). HAND-MAX 0.906, SURF 0.888, ROUTE-A 0.861, HAND-ECO 0.858, PERM 0.728, UBM-PR 0.711 | no: the pipeline works, and UBM reads reef time-of-day clearly better than PERM |
| **K1** HAND-MAX ≥ UBM | 0.898 vs 0.695 | **yes** |
| K2 Moreton UBM < 0.6 or < HAND-MAX | 0.716 vs 0.000 | no (but see danger #1) |
| K3 site-ID decodability (normalised; AU/ID/KE only, D10) | UBM 0.82, HAND-MAX 0.92, SURF 0.95, HAND-ECO 0.70, PERM 0.26. UBM/HAND-MAX ratio 0.89 | no. UBM fingerprints sites well, but not better than HAND |
| K4 drop one country (UBM − HAND-MAX) | drop AU +0.06; ID −0.17; KE −0.20; MV −0.44; MX −0.17 | n/a (no positive effect to remove) |
| K4b hour-only matching everywhere | UBM 0.644 (p 0.21); HAND-MAX **0.644** (p 0.13); HAND-ECO **0.898** (p 0.005); SURF 0.576 | no for UBM. **HAND-MAX is fragile to the clip set**; HAND-ECO is stable |
| K5 route A vs route B sign | 0.763 vs 0.695, same side | no |
| K6 UBM − UBM-PR | +0.305 (CI +0.10 to +0.51) | no: UBM does use envelope temporal structure (moot, since UBM has no effect to defend) |
| T1 LEVEL ≥ UBM | 0.847 vs 0.695 | **yes**: loudness/snap rate alone beats the brain model |
| T6 boat-noise clips dropped | UBM 0.746 (p 0.07); HAND-MAX 0.881 (p 0.005); PERM 0.712; SURF 0.797 | the picture is unchanged |

## Exploratory (not pre-registered; written after the main results; `code/explore_level.py`)

Is UBM losing only because robust scaling throws away loudness?
- **HAND-SHAPE** (level-free handcrafted: indices, snap rate, third-octave *shape* with mean level removed, envelope CV/skew/kurtosis, modulation spectra, correlations, spectral shape): **0.864, p = 0.004**.
- **UBM+LEVEL** (UBM plus the 6 level features): 0.712, p = 0.094.

No. Level-free handcrafted features still beat UBM by ~0.17, and giving UBM the level features barely helps.

## Audit of R3-1 (same idea, run earlier today)

1. **The metric explains most of the disagreement.** R3-1 used pooled cross-country site AUC. On my data, HAND-ECO's pooled AUC is 0.579 (R3-1: 0.637), but its within-country AUC is 0.898. Countries differ in baseline loudness and index levels, and pooling lets those offsets swamp the within-country H/D ordering. R3-1's "no feature set separates H from D" is a property of the pooled metric. Within-country pairing (pre-registered here) shows reef indices separate H from D in held-out countries.
2. **Date matching matters less than expected for HAND-ECO** (0.898 with and without it, K4b). It matters a lot for HAND-MAX (0.898 vs 0.644), so the richer feature set is the less stable one.
3. **R3-1's harness smeared filter ringing across clips**: up to 200 clips concatenated into one Raw before the processor's notch/low-pass. I measured ~8% embedding perturbation from this on a test file. It's within-site, so it adds noise rather than a label leak.
4. R3-1's UBM-vs-PERM pattern replicates: the brain weights add nothing for health (0.695 = 0.695 here; R3-1 0.650 vs 0.688). They do add a lot for time of day (K0 0.89 vs 0.73) and site identity (0.82 vs 0.26).

## Danger-ranked oddities (the ones that could be silently wrong come first)

1. **Moreton "pass" for UBM (0.716) next to HAND = 0.000.** Most likely to be misread. It's one site pair. The two sites differ in loudness in the opposite direction to MARRS's H/D (plausibly gain, distance to the reef or turbidity, not health), and any feature that ignores level gets the sign "right" by default. p = 0.064 (UBM), 0.038 (route A). This is not evidence that UBM transfers. It's evidence that absolute level doesn't transfer across hydrophones.
2. **The handcrafted win rests on 31 sites, with Indonesia carrying 36 of 59 pairs**, and Indonesia was only hour-matched (D1). Dropping Indonesia takes HAND-MAX to 0.696. HAND-MAX also falls to 0.644 under hour-only matching. HAND-ECO (0.898, stable under K4b; 0.92 in Indonesia, 1.0 in AU/MV/MX, 0.25 in Kenya) is the more trustworthy index result. Even so, it's a 31-site result.
3. **Level could partly be recorder gain.** MARRS recorders aren't documented here as calibrated. If gain differed systematically by H/D across countries, LEVEL would look like "health". The level-free HAND-SHAPE (0.864, p = 0.004, exploratory) argues against level being the whole story.
4. **Ridge α hit the top of the grid (1000) in most UBM and all HAND-MAX folds.** As α → ∞, ridge tends toward a mean-difference direction, so a larger grid would barely change the AUCs. But it does mean the probes are maximally shrunk, which is a sign that site-level signal is thin relative to 25 training sites.
5. **K0 needed a bug fix after the first run** (D9; NaN from Maldives, where no day/night contrast exists). The verdict-relevant number (UBM ≥ 0.80) was already visible per country before the fix.
6. **Strict date matching is weaker than the pre-registration intended** (Indonesia's fallback; Maldives has only 10 shared date-hour cells and 203-294 clips per class).
7. **UBM-PR sits below chance (0.39)**, but inside the null (p = 0.77). Read it as noise, not anti-signal.

## Predictions vs outcome

| Arm | Predicted | Observed |
|---|---|---|
| UBM | 0.62 | 0.695 |
| PERM | 0.62 | 0.695 |
| HAND-ECO | 0.62 | **0.898** |
| HAND-MAX | 0.66 | **0.898** |
| UBM+HAND-MAX | 0.65 | 0.780 |
| SURF | 0.70 | 0.797 |
| LEVEL | 0.60 | **0.847** |
| ROUTE-A | 0.58 | 0.763 |
| Verdict | NULL | NULL (for UBM) |

I underestimated the handcrafted features by ~0.25. The predicted verdict (NULL) held.
