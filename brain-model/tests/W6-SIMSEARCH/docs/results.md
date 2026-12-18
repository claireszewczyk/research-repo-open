# W6 label-free similarity search — results

Primary metric: macro precision@5 of other-subject nearest neighbours (cosine), no training anywhere.
UBM* chosen on D1 by the pre-registered rule: **UBM-base, per-channel pooling (CH), z-scored per unit** (`ubm_base_ch|z`).
The best HAND variant on every dataset was HANDz. Full tables: `results/tables.md`, `results/all_arms.csv`, `results/primary.csv`.

## Headline (pre-registered)
**NULL by the pre-registered rule.** 2 of 4 held-out datasets (D2 ds007181 sleep, D3 eyes closed/open) cleared the primary bar
(Δ ≥ +0.03, Holm p < 0.05, UBM > PERM). The pre-registered amplitude kill test (K2) then removed both, so 0 of 4 pass after kills.
Motor imagery (D4) was at chance for every arm. Cognitive state (D5) gave +0.014 (n.s.).

Post hoc (not pre-registered, so it can't change the verdict): K2 turns out to be mis-specified. It residualised only UBM on amplitude
and compared the result with *un*-residualised HAND. When HAND is residualised in the same way, UBM keeps its +0.05 to +0.065 lead.
This is the most positive result the project has produced, and it deserves a confirmation round.

## Primary table (macro P@5)
| dataset | subj | HAND* (z) | UBM* | PERM* | AMP* | Δ UBM−HAND [95% CI] | p_boot / p_perm | p_Holm | UBM−PERM [CI] | pass → after kills |
|---|---|---|---|---|---|---|---|---|---|---|
| D1 HMC (selection) | 24 | 0.567 | 0.614 | 0.499 | 0.357 | +0.047 [+0.032, +0.063] | <0.0005 / 0.005 | — | +0.115 [+0.098, +0.132] | (not counted) |
| D2 ds007181 sleep | 20 | 0.565 | 0.628 | 0.503 | 0.438 | **+0.063 [+0.048, +0.080]** | <0.0005 / 0.005 | 0.020 | +0.124 [+0.105, +0.144] | pass → killed (K2) |
| D3 eyes EC/EO | 40 | 0.904 | 0.950 | 0.621 | 0.802 | **+0.046 [+0.028, +0.066]** | <0.0005 / 0.005 | 0.020 | +0.329 [+0.297, +0.358] | pass → killed (K2) |
| D4 MI left/right | 50 | 0.515 | 0.510 | 0.513 | 0.512 | −0.005 [−0.019, +0.009] | 0.73 / 0.73 | 0.73 | −0.004 [−0.019, +0.011] | fail |
| D5 rest/maths/memory/music | 40 | 0.510 | 0.524 | 0.304 | 0.419 | +0.014 [−0.005, +0.033] | 0.077 / 0.005 | 0.15 | +0.220 [+0.195, +0.242] | fail |

Chance (global label shuffle, 200 reps): 0.200 for sleep, 0.500 for D3/D4, 0.250 for D5. Every permutation max sat within 0.02 of chance.
Within-subject permutation null of Δ: mean ≈ 0.000, SD 0.003–0.008. p_perm = 0.005 is the floor for 200 reps.
Observed bootstrap SEs of Δ were 0.008 (D2), 0.010 (D3), 0.007 (D4) and 0.010 (D5), close to the pre-registered assumption.

Predictions vs outcome: I predicted NULL with Δ ≈ +0.01 on sleep and −0.02 on eyes. The verdict came out NULL, but only through the kill
test: the Δs were +0.05 to +0.06, well above my predictions.

## Kill tests
| dataset | K1 PERM | K2 AMP*≥UBM*? | K2 resid-UBM vs HAND | K3 min leave-one-class-out Δ | K4 CSLS Δ | mutual-NN Δ | hub skew UBM / HAND |
|---|---|---|---|---|---|---|---|
| D1 | ok | no (0.357) | −0.030 | +0.020 | +0.050 | +0.061 | 2.8 / 2.1 |
| D2 | ok | no (0.438) | **−0.030 → kill** | +0.014 (bar 0.01) | +0.060 | +0.069 | 3.2 / 2.2 |
| D3 | ok | no (0.802) | **−0.261 → kill** | +0.046 | +0.043 | +0.029 | 5.5 / 2.9 |
| D4 | fails | no | −0.002 | −0.010 | −0.003 | −0.003 | 2.3 / 2.1 |
| D5 | ok | no | −0.114 | −0.001 | +0.010 | −0.004 | 4.5 / 3.2 |

Hubness is real: UBM's 5-NN occurrence counts are about twice as skewed. But CSLS re-scoring and mutual-NN keep the advantage on D1–D3.

## Post hoc 1: symmetric amplitude residualisation (`results/posthoc_symmetric_resid.json`)
| dataset | UBM resid on AMP | HAND resid on AMP | Δ (both residualised) | Δ (RMS-only residual) | HAND+AMP concatenated |
|---|---|---|---|---|---|
| D1 | 0.537 | 0.472 | **+0.065** | +0.051 | 0.565 |
| D2 | 0.534 | 0.479 | **+0.055** | +0.037 | 0.570 |
| D3 | 0.643 | 0.590 | **+0.053** | +0.052 | 0.900 |
| D4 | 0.513 | 0.515 | −0.002 | −0.007 | 0.514 |
| D5 | 0.395 | 0.347 | +0.049 | +0.026 | 0.506 |
Amplitude carries real state information: alpha makes eyes-closed louder, and N3 slow waves are large. Residualising it out hurts both
representations, by about the same amount. Adding AMP to HAND doesn't close the gap. So amplitude doesn't explain the UBM lead.

## Post hoc 2: cross-lab sleep retrieval with subject bootstrap (`results/posthoc_crosslab_boot.json`)
Queries from one lab, pile from the other, z per night:
* HMC → ds007181: UBM* 0.578, HAND 0.505, PERM 0.486. **Δ +0.073 [+0.054, +0.090]**
* ds007181 → HMC: UBM* 0.607, HAND 0.570, PERM 0.499. **Δ +0.037 [+0.024, +0.051]**

This contradicts the project's earlier cross-lab classification results, where UBM lost or tied. Label-free retrieval with
per-night z apparently avoids the lab fingerprint that a trained classifier latches onto. Two labs only; needs confirmation.

## Effect of z-scoring and whitening (all arms, `results/tables.md`)
* Per-unit z helped almost every arm on every dataset (largest on eyes: HAND 0.804 → 0.904, UBM-base-CH 0.878 → 0.950).
* PCA-whitening to 32 components hurt nearly everything. It is the worst transform for UBM and for HAND (e.g. D1 UBM 0.614 → 0.545).
* Token-mean and per-channel pooling were close; base > small throughout; PERM was 0.1–0.33 below UBM everywhere except MI.

## Find odd recordings
Not applicable. None of the five datasets has bad-recording or bad-channel flags (there is no status column in channels.tsv, no
scans.tsv flags, and none in the HMC mirror).

## Things that could be silently wrong, ranked by danger
1. **Wake drives most of the sleep gain.** Per-class Δ for Wake is +0.16 (HMC) and +0.26 (ds007181). Without Wake the D2 gain is only
   +0.014, just above the K3 bar of 0.01 (the N1/N2/N3/REM deltas are mixed). Wake on EEG-only channels carries eye-movement and muscle
   artifacts. UBM may be better at recognising *artifact texture* than HAND (both are low-passed at 35 Hz). This is the likeliest boring
   explanation that hasn't been ruled out. Next round: an artifact twin (frontal low-frequency/EOG-like and 20–35 Hz power) and a
   non-Wake-only primary.
2. **D3 and D5 share subjects and lab**, so the eyes result is one lab, and a fixed task order could leave drift in the data. z is per
   subject, and the AMP twin is far below UBM, but session-position effects aren't excluded.
3. **Subject-level z on datasets with one class per file** (D3/D5) is "protocol-balanced": every subject has the same amount of each
   task. This doesn't use per-window labels, and HAND got the identical z, but it's a different situation from per-night z on sleep.
4. **UBM* was selected on D1** among 12 variants. It wasn't counted, but its D1 Δ (+0.047) is optimistic. The same variant was also the
   best or near-best UBM on D2–D5, so selection didn't matter much there.
5. **Hubness** is twice as high for UBM. CSLS and mutual-NN keep the gain, but mutual-NN covers fewer UBM queries (46–48% vs 53–66%).
6. The memory fix to analyze.py (deviation D-5) happened after a crash at D5. No primary numbers had been printed or read at that point.
