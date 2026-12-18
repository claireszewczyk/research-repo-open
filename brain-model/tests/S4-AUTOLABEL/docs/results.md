# S4 cross-lab auto-labelling of sleep: results

Pre-registered (`docs/preregistration.md`, SHA-256 `b6ae4c12…bdf5` in `docs/00_hashes.txt`, written 04:02:39 UTC and
uploaded to Drive at 04:03 UTC, before any κ existed). Deviations D-0 to D-4 are in `docs/deviations.md`. None touches
a primary number. Every table: `results/tables.md`. Everything: `results/results.json`. Post hoc: `results/posthoc.json`.

Data: 67 nights, 24,011 scored epochs (every 3rd 30-s epoch). BOAS ds005555: 16 nights, 5,065 epochs. Surrey
ds005207: 19 nights, 8,891. ZAN ds007181: 16 nights, 4,928. HMC (HF mirror, CC BY 4.0): 16 nights, 5,127.
Channels F4, C3, C4 and O2. Archive = the other three labs (leave-one-lab-out). Target = all nights of the held-out
lab, with no target label used.

## Headline: NULL by the pre-registered rule
**kNN labelling in frozen UBM space does not beat supervised handcrafted classifiers on a new lab.** It wins clearly
in 1 of 4 target labs (Surrey, +0.087 κ), ties in one (HMC, +0.005) and loses in two (BOAS −0.050, ZAN −0.086).
Surrey's win then dies on the pre-registered no-Wake kill: without Wake, kNN-UBM\* is −0.013 κ [−0.048, +0.028].
That leaves 1 lab passing before kills and 0 after (3 were needed). Post hoc, a kNN-UBM\* lead on a given night is
predicted by how much Wake that night has (Spearman ρ = 0.61 across 67 nights, p = 5·10⁻⁸). The S2 hint (Surrey →
BOAS κ 0.69 vs 0.53) does not reproduce on a different set of BOAS people: 0.454 vs 0.467 with S2's exact recipe.

## Pretraining exposure: seen vs unseen labs (post hoc, D-4; reported prominently as the parent asked)
**HMC is in UBM's EEG pretraining set** (`universal_brain/configs/eeg.yaml` line 106: `Alvarez2022Haaglanden`, no
holdout). BOAS, Surrey and ZAN appear in no universal_brain config. The warning reached this session only after the
results were read, so this split is post hoc and the hashed primary is unchanged (`results/posthoc_unseen.json`).

| target | archive | Δκ kNN-UBM\* − best supervised [CI] | Holm (of 3) | no-Wake Δ [CI] | passes after kills |
|---|---|---|---|---|---|
| BOAS (unseen) | Surrey + ZAN | −0.064 [−0.107, −0.027] | 1 | −0.082 [−0.117, −0.045] | no |
| Surrey (unseen) | BOAS + ZAN | **+0.105** [+0.071, +0.140] | 0.003 | −0.026 [−0.060, +0.004] | no (no-Wake kill) |
| ZAN (unseen) | BOAS + Surrey | −0.068 [−0.102, −0.036] | 1 | −0.027 [−0.060, +0.004] | no |
| HMC (seen; primary LOLO) | other 3 | +0.005 [−0.020, +0.029] | — | +0.025 [−0.010, +0.057] | no |

**Verdict on unseen labs only: NULL** (1 of 3 passes before kills, 0 after). Pretraining exposure did not produce an
advantage: the one seen lab (HMC) is a tie, and removing HMC from the archive changes the unseen-target Δs by at most
±0.02 (BOAS −0.050 → −0.064, Surrey +0.087 → +0.105, ZAN −0.086 → −0.068).

## Primary: L0 leave-one-lab-out, target-lab Cohen's κ
| target lab | kNN-UBM\* | kNN-PERM\* | kNN-HANDz | LR-HANDz | GBM-HANDz | LR+CORAL | GBM+CORAL | BEST_SUP | **Δ** [95% CI, night bootstrap] | p / Holm | pass |
|---|---|---|---|---|---|---|---|---|---|---|---|
| BOAS | 0.512 | 0.325 | 0.501 | 0.447 | 0.537 | 0.458 | **0.562** | GBM+CORAL | **−0.050** [−0.091, −0.011] | 0.99 / 1 | no |
| SURREY | **0.641** | 0.497 | 0.576 | **0.554** | 0.530 | 0.524 | 0.545 | LR | **+0.087** [+0.052, +0.124] | 0.001 / 0.004 | yes → killed (K-WAKE) |
| ZAN | 0.479 | 0.335 | 0.508 | 0.482 | **0.565** | 0.503 | 0.555 | GBM | **−0.086** [−0.115, −0.058] | 1 / 1 | no |
| HMC | 0.557 | 0.478 | 0.521 | 0.541 | 0.537 | 0.545 | **0.553** | GBM+CORAL | **+0.005** [−0.020, +0.029] | 0.36 / 1 | no |

- kNN-UBM\* beats kNN-PERM\* in every lab (+0.08 to +0.19, all CIs > 0), and the label-permutation null is at its
  floor everywhere (p = 0.001; null κ means −0.04 to −0.01). UBM space does carry stage information that transfers
  across labs. It just carries no more of it than a trained handcrafted classifier.
- kNN-UBM\* vs kNN-HANDz (same vote, different space): +0.011 (BOAS), +0.065 (Surrey), −0.029 (ZAN), +0.036 (HMC).
  So UBM is a modestly better neighbour space than HANDz in 3 of 4 labs, consistent with S2. Supervised training on
  HANDz, though, recovers or exceeds that edge in 3 of 4 labs.
- LR on UBM\* (0.43-0.47) is worse than kNN on UBM\* in every lab, and LR on HANDz+UBM\* (0.42-0.49) is worse than
  GBM on HANDz alone. Whatever UBM\* offers here is better used by a neighbour vote than by a linear classifier.
- CORAL helped GBM in BOAS (+0.025), Surrey (+0.015) and HMC (+0.016) and slightly hurt it in ZAN (−0.010). It
  helped LR in BOAS, ZAN and HMC and hurt it in Surrey (−0.030). It is a modest lever, not a decisive one.

## Kill tests (pre-registered)
| lab | K-PRIOR (EM-adapted sup) | K-ART (sup on HAND+ART+AMP) | K-WAKE (4-class Δ) | K-HUB (CSLS Δ) | K-SOURCE (drop one source lab) | K-CHANNEL (C4 only Δ) | fired |
|---|---|---|---|---|---|---|---|
| BOAS | −0.109 [−0.158, −0.061] | −0.065 [−0.100, −0.033] | −0.049 [−0.076, −0.025] | −0.101 | −0.022 / −0.064 / −0.064 | −0.001 | all six |
| SURREY | +0.113 [+0.075, +0.153] | +0.096 [+0.050, +0.141] | **−0.013 [−0.048, +0.028]** | +0.059 | +0.098 / +0.093 / +0.105 | +0.078 | **K-WAKE** |
| ZAN | −0.061 [−0.112, −0.010] | −0.113 [−0.148, −0.077] | −0.037 [−0.078, +0.002] | −0.140 | −0.084 / −0.082 / −0.068 | −0.061 | all six |
| HMC | +0.070 [+0.028, +0.110] | −0.009 [−0.037, +0.019] | +0.025 [−0.010, +0.057] | −0.006 | −0.007 / +0.026 / +0.013 | −0.018 | K-ART, K-WAKE, K-HUB, K-CHANNEL |

- Source-prior classifier κ ≈ 0.000 in every lab (part (a) of K-PRIOR never fires).
- **EM prior adaptation cuts both ways.** It lifts the supervised arms a lot in BOAS (GBM+CORAL 0.562 → 0.621) and ZAN
  (LR+CORAL 0.503 → 0.540). It drags them down in Surrey (LR 0.554 → 0.528) and HMC (GBM+CORAL 0.553 → 0.457).
  Label-shift correction is a strong, cheap lever in this setting, in both directions.
- Pairs condition: Δ > 0 in 7/12 ordered single-lab pairs (just meets the bar). It is irrelevant to the verdict
  because the primary failed.
- Hubness: kNN-UBM\* k-occurrence skew is 4.2-6.9. The top 1% of archive epochs take 13-18% of all neighbour slots.
  CSLS re-ranking lowers kNN-UBM\* κ by 0.01-0.05 in every lab, so it does not rescue anything.

## Where kNN-UBM\* wins and loses (per-stage F1, L0 LOLO)
| lab | arm | W | N1 | N2 | N3 | REM |
|---|---|---|---|---|---|---|
| BOAS | kNN-UBM\* | 0.753 | 0.108 | 0.696 | 0.330 | 0.709 |
| BOAS | GBM+CORAL | 0.781 | 0.155 | 0.786 | 0.410 | 0.703 |
| SURREY | kNN-UBM\* | **0.846** | 0.158 | 0.782 | 0.790 | 0.580 |
| SURREY | LR | 0.685 | 0.198 | 0.767 | 0.762 | 0.593 |
| ZAN | kNN-UBM\* | 0.468 | 0.130 | 0.748 | 0.666 | 0.635 |
| ZAN | GBM | 0.569 | 0.250 | 0.816 | 0.698 | 0.708 |
| HMC | kNN-UBM\* | 0.699 | 0.110 | 0.727 | **0.717** | 0.688 |
| HMC | GBM+CORAL | 0.740 | 0.241 | 0.733 | 0.575 | 0.735 |

kNN-UBM\* is worst on N1 everywhere (F1 0.11-0.16 vs 0.16-0.25). It predicts Wake for 25-30% of epochs in every lab
whatever the truth (true Wake: BOAS 16%, Surrey 32%, ZAN 9%, HMC 15%). That helps where Wake is common (Surrey) and
hurts where it is rare (ZAN). Its one clear non-Wake strength is N3 in HMC (+0.14 F1) and Surrey (+0.03).

## Secondary: L1 / L3 / L10 curves (labelled target nights added to the archive; 10 draws each)
| target | level | kNN-UBM\* | kNN-HANDz | BEST_SUP | mean Δ (SD over draws) | draws with kNN-UBM\* ahead |
|---|---|---|---|---|---|---|
| BOAS | L0 / L1 / L3 / L10 | 0.512 / 0.524 / 0.543 / **0.600** | 0.501 / 0.506 / 0.517 / 0.548 | 0.562 / 0.564 / 0.568 / 0.588 | −0.050 / −0.040 (0.010) / −0.025 (0.013) / **+0.011** (0.045) | — / 0/10 / 0/10 / 7/10 |
| SURREY | L0 / L1 / L3 / L10 | 0.641 / 0.668 / 0.684 / 0.724 | 0.576 / 0.595 / 0.613 / 0.662 | 0.554 / 0.564 / 0.597 / 0.658 | +0.087 / +0.104 (0.012) / +0.087 (0.021) / +0.067 (0.022) | — / 10/10 / 10/10 / 10/10 |
| ZAN | L0 / L1 / L3 / L10 | 0.479 / 0.483 / 0.485 / 0.520 | 0.508 / 0.510 / 0.511 / 0.516 | 0.565 / 0.567 / 0.567 / 0.592 | −0.086 / −0.085 (0.011) / −0.082 (0.013) / −0.072 (0.025) | — / 0/10 / 0/10 / 0/10 |
| HMC | L0 / L1 / L3 / L10 | 0.557 / 0.566 / 0.565 / 0.579 | 0.521 / 0.527 / 0.519 / 0.533 | 0.553 / 0.562 / 0.569 / 0.597 | +0.005 / +0.004 (0.007) / −0.004 (0.014) / −0.019 (0.020) | — / 7/10 / 6/10 / 2/10 |

The pre-registered question was "how fast do supervised methods catch up?" The answer is that there is nothing to
catch up on in 2 labs (supervised already leads in BOAS and ZAN), and the ordering barely moves with 1 or 3 labelled
target nights. One target night adds +0.00 to +0.03 κ to any arm. kNN-UBM\* stays ahead in Surrey at every level,
and that is the same Wake-driven gap as at L0. With 10 target nights, the arms move differently: kNN-UBM\* gains more
from same-lab neighbours (BOAS +0.088, Surrey +0.083) than BEST_SUP does (+0.026, +0.104). Same-lab exemplars help a
neighbour vote a lot, as expected when the lab's own quirks are in the pile. L10 scores only the 6-9 remaining target
nights, so its SDs are 2-4 times larger.

## Other secondary results
- **12 ordered single-lab pairs (L0):** Δ ranges from −0.086 to +0.154. Every pair INTO Surrey favours kNN-UBM\*
  (+0.154 from BOAS, +0.149 from ZAN, +0.050 from HMC), and every pair OUT OF Surrey favours supervised (−0.086,
  −0.055, −0.026). Surrey is the Wake-heavy lab (32% Wake). The other six pairs are mixed (3 up, 3 down).
- **k and vote variants (reported only):** k = 20 differs from k = 10 by −0.003 to +0.017. k = 5 is worse in every lab.
  Distance-weighting changes κ by −0.014 to +0.010. None changes any lab's sign.
- **With EOG** (EOG1 block added to every arm): kNN-UBM\*+EOG vs best supervised HANDz+EOG: −0.035 (BOAS), +0.044
  (Surrey), −0.068 (ZAN), −0.047 (HMC). Adding EOG does not help UBM's case.
- **Lab fingerprint after per-night z:** a 4-fold-by-night linear lab-ID probe gives balanced accuracy 0.283 (UBM\*),
  0.251 (PERM\*) and 0.238 (HANDz), where chance is 0.25. With per-night z-scoring, these representations barely
  identify the lab linearly. The 0.78-0.97 lab-ID figures from W3/W5 were on non-z-scored features. So "UBM
  fingerprints labs" is not the reason kNN-UBM\* fails here.

## Post hoc (D-2; cannot change the verdict)
- **Wake drives the per-night advantage.** Across all 67 target nights, Δκ(kNN-UBM\* − BEST_SUP) vs the night's true
  Wake fraction: Spearman ρ = **+0.61** (p = 5·10⁻⁸). kNN-UBM\*'s own κ tracks Wake fraction (ρ = 0.61). The
  supervised κ barely does (ρ = 0.16). The distance between a night's stage mix and the archive's does not predict Δ
  (ρ = 0.09), and both arms degrade with it (ρ −0.37 kNN, −0.53 supervised). kNN-UBM\* is ahead on 33 of 67 nights.
- **The S2 pair does not replicate on new BOAS people.** With S2's exact cross-lab recipe (global standardisation
  fitted on the union, S2 vote, LR-HANDz C = 1 balanced), Surrey → BOAS(persons 26-41) gives kNN-UBM\* 0.454 vs
  LR-HANDz 0.467 (S2 on persons 1-25: 0.686 vs 0.532). BOAS → Surrey gives 0.638 vs 0.456 (S2: 0.505 vs 0.488). The
  S2 gap depended on which nights were in the target and pile. The likeliest reason is their Wake content.
- Night-to-night SD of Δ is 0.05-0.08 per lab, in line with the power assumption (§8 of the pre-registration).

## Predictions vs outcome
I predicted NULL, with Δ in [−0.03, +0.04] in most labs and K-WAKE removing any gain. The verdict matched. The spread
was wider than predicted: −0.086 to +0.087 rather than −0.02 to +0.02. Supervised κ was lower than predicted
(0.55-0.57 vs 0.62-0.64), and so was kNN-UBM\* (0.48-0.64 vs 0.60-0.66). Everything is harder across labs than within
one: S2's within-lab kNN-UBM\* κ was 0.69-0.72.

## Things that could be silently wrong, ranked by danger
1. **κ depends on the target's stage mix, and so does the verdict's direction per lab.** With only 4 target labs, a
   different set of labs (more or less Wake) could tip 1-2 labs either way. That does not rescue a 3-of-4 claim,
   because the no-Wake kill removes the mechanism behind the wins.
2. **kNN-UBM\* uses S2's tie rule (ties → Wake).** This is part of the Wake over-prediction. The distance-weighted
   vote (no ties) gives almost the same κ (−0.014 to +0.010), so it is not the main cause.
3. **BEST_SUP is an oracle pick among 4 variants on the test lab.** That favours HAND by maybe +0.01-0.02. Against
   the single fixed comparator GBM+CORAL, Δ would be −0.050 (BOAS), +0.096 (Surrey), −0.076 (ZAN), +0.004 (HMC).
   The verdict is the same.
4. **HMC was the W6 development lab for the UBM\* recipe** and ZAN a W6 test lab. If anything, that should favour UBM\*.
5. **Every 3rd epoch only** (frozen stride). A real auto-labeller would score every epoch and could add temporal
   smoothing. Neither arm used sequence context, so the comparison is fair, but absolute κ is below the state of the
   art.
6. **HMC is hardware low-passed at 35 Hz**, so its ART 30-45 Hz features are noise floor. K-ART still compares like
   with like inside each target lab.
7. The two pre-flight units were built by a separate process (D-0), and one Surrey night was built twice at once
   (D-1). Both are deterministic and atomic, with no effect.
