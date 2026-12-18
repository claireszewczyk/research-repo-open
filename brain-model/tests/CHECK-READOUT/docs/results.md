# Results: CHECK readout and model setup

Every number here comes from `results/all_results.json` (built by `code/summarize.py` from the per-cell JSONs in `results/chaos`, `results/orca`, `results/hyp`, copied verbatim into `results/cells_raw.json`). Auto-generated tables: `results/tables.md`, `results/flip_table.csv`, `results/readout_table.csv`. Pre-registration SHA-256: `docs/00_hashes.txt`. Deviations: `docs/deviations.md` (D1-D18).

## 0. Reproduction: readout (a) matches every original number

| Run | Quantity | Original | Rebuilt here |
|---|---|---|---|
| Chaos | ds003029 channel-windows / windows / patients | 16,578 / 2,027 / 28 | 16,578 / 2,027 / 28 (build log identical) |
| Chaos | S1 AUC: UBM / HAND / PERM0 | 0.8845 / 0.8899 / 0.8575 | 0.8846 / 0.8899 / – |
| Chaos | H1 UBM − HAND | −0.005, p 0.63 | −0.005, p 0.63 |
| Chaos | H3 chaos Δ (orig − IAAFT), null p | +0.001, 0.38 | +0.003, 0.48 |
| Orca | within-site AUC: UBM / HAND / HAND_full / PERM7 | 0.606 / 0.638 / 0.635 / 0.552 | 0.6057 / 0.6381 / 0.6353 / 0.5523 |
| Orca | H2 UBM − HAND (CI, p) | −0.032 (−0.089, +0.022), 0.884 | −0.032 (−0.089, +0.022), 0.884 |
| Hypnosis | S1 macro / N1 AUC: UBM / PERM0 / HAND | 0.9206/0.8183, 0.8453/0.7279, 0.8670/0.7352 | identical to 4 decimals |
| Hypnosis | P1 b, p (UBM) / P3 p | 0.0048, 0.307 / 0.062 | 0.0048, 0.302 / 0.066 |
| Hypnosis | P1, P3 (HAND); P1 (θ/α) | p 0.910, 0.140; p 0.999 | p 0.907, 0.144; p 0.999 |

Small p-value differences are permutation/null Monte-Carlo noise. So the rebuild is faithful and any difference below comes from the readout or the encoder.

## 1. The flip family (pre-registered: 20 tests, Holm)

| run | test | cell | encoder | readout | effect | p | p_holm | passes_holm | perm_p | perm_also_passes_uncorrected | FLIP |
|---|---|---|---|---|---|---|---|---|---|---|---|
| chaos | H3 chaos orig-IAAFT | b | small | b | 0.0828 | 0.0011 | 0.0193 | True | 0.0266 | True | False |
| chaos | H3 chaos orig-IAAFT | c | small | c | 0.009 | 0.098 | 1 | False | 0.6101 | False | False |
| chaos | H3 chaos orig-IAAFT | d | small | d | 0.1023 | 0.0049 | 0.083 | False | 0.9216 | False | False |
| chaos | H3 chaos orig-IAAFT | e-a | base | a | 0.1673 | 0.0004998 | 0.01 | True | 0.0742 | False | True |
| chaos | H3 chaos orig-IAAFT | e-best | base | b | 0.2611 | 0.0004998 | 0.01 | True | 0.005 | True | False |
| orca | H2 UBM > HAND_best | b | small | b | -0.0315 | 0.8835 | 1 | False | 1 | False | False |
| orca | H2 UBM > HAND_best | c | small | c | -0.0282 | 0.836 | 1 | False | 1 | False | False |
| orca | H2 UBM > HAND_best | d | small | d | -0.0415 | 0.947 | 1 | False | 1 | False | False |
| orca | H2 UBM > HAND_best | e-a | base | a | -0.038 | 0.9065 | 1 | False | 1 | False | False |
| orca | H2 UBM > HAND_best | e-best | base | c | -0.0096 | 0.6505 | 1 | False | 1 | False | False |
| hypnosis | P1 true>sham | b | small | b | 0.0067 | 0.2307 | 1 | False | 0.0889 | False | False |
| hypnosis | P1 true>sham | c | small | c | 0.0012 | 0.4399 | 1 | False | – | False | False |
| hypnosis | P1 true>sham | d | small | d | -0.0019 | 0.6017 | 1 | False | 0.1012 | False | False |
| hypnosis | P1 true>sham | e-a | base | a | 0.0039 | 0.3583 | 1 | False | – | False | False |
| hypnosis | P1 true>sham | e-best | base | b | 0.0004329 | 0.4783 | 1 | False | – | False | False |
| hypnosis | P3 label hyp>control | b | small | b | 0.0151 | 0.0536 | 0.7664 | False | 0.0194 | True | False |
| hypnosis | P3 label hyp>control | c | small | c | 0.0105 | 0.1035 | 1 | False | – | False | False |
| hypnosis | P3 label hyp>control | d | small | d | 0.0117 | 0.0554 | 0.7664 | False | 0.1381 | False | False |
| hypnosis | P3 label hyp>control | e-a | base | a | 0.0186 | 0.0511 | 0.7664 | False | – | False | False |
| hypnosis | P3 label hyp>control | e-best | base | b | 0.0182 | 0.0409 | 0.6543 | False | – | False | False |

A **flip** needs Holm-adjusted p < 0.05 **and** scrambled weights (PERM, same readout) not passing the same test at uncorrected p < 0.05.

## 2. Chaos vs seizure (W2 70)

| encoder | readout | ubm_metric | ubm | perm | hand | test | effect | p | wilcoxon_p | null_p | n_null | perm_effect | perm_p | H1_diff_vs_hand | H1_p |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| small | a | S1 AUC | 0.8846 | – | 0.8899 | H3 chaos orig-IAAFT | 0.003 | 0.4776 | 0.0109 | 0.4776 | 200 | – | – | -0.0053 | 0.6305 |
| small | b | S1 AUC | 0.8847 | 0.8637 | 0.8899 | H3 chaos orig-IAAFT | 0.0828 | 0.0011 | 0.0011 | 0.0004998 | 2000 | 0.124 | 0.0266 | -0.0052 | 0.624 |
| small | c | S1 AUC | 0.8846 | 0.8528 | 0.8899 | H3 chaos orig-IAAFT | 0.009 | 0.098 | 0.0435 | 0.098 | 50 | 0.041 | 0.6101 | -0.0053 | 0.6045 |
| small | d | S1 AUC | 0.8818 | 0.8633 | 0.8899 | H3 chaos orig-IAAFT | 0.1023 | 0.0049 | 0.0049 | 0.0004998 | 2000 | -0.0145 | 0.9216 | -0.0081 | 0.7235 |
| base | a | S1 AUC | 0.8919 | 0.8641 | 0.8899 | H3 chaos orig-IAAFT | 0.1673 | 0.0004998 | 1.766e-07 | 0.0004998 | 2000 | 0.0738 | 0.0742 | 0.002 | 0.4405 |
| base | b | S1 AUC | 0.8926 | 0.8702 | 0.8899 | H3 chaos orig-IAAFT | 0.2611 | 0.0004998 | 1.406e-13 | 0.0004998 | 2000 | 0.1821 | 0.005 | 0.0027 | 0.411 |

What it says:
- **Seizure detection (S1/H1) doesn't move.** Every readout gives held-out-patient AUC 0.882–0.893, and none beats HAND (0.890). The base encoder gives 0.892 (a) and 0.893 (b), a tie with HAND (+0.002, p 0.44; +0.003, p 0.41).
- **The chaos-vs-twin score (H3) does move.** With the original setup UBM saw no difference between chaos and its IAAFT twin (Δ +0.003). Three changes produce one: mean+std+max pooling (b) gives Δ +0.083 (p 0.0011), gradient boosting (d) gives Δ +0.102 (p 0.0049), and the base encoder with the plain mean gives Δ +0.167 (p 0.0005; 0 of 2,000 shuffled-label probes reach it). The attention head (c) gives nothing (p 0.098).
- **Scrambled weights say which of these is UBM.** With readout (b), scrambled weights show an even larger Δ (+0.124, p 0.027), so (b)'s effect comes from the readout (original kill test K4 fires). With (d) and with base-(a), scrambled weights stay below the bar (PERM-d Δ −0.015, p 0.92; base-PERM-a Δ +0.074, p 0.074), and base beats its own scrambled twin pairwise (H3b, p 0.002, post hoc).
- **Base-(a) is the one cell that meets the pre-registered flip rule.** Under W2 70's own verdict rules, though, a passing H3 goes on to the kill tests, and K1 fires in every case I checked (post hoc, D9/D10/D15). Spectrum-matched IAAFT surrogates of real seizure windows keep 98–100% of the seizure probe's AUC (retention: small-a 0.988 [original], small-b 0.987, small-d 0.988, base-a 0.982; PERM 0.998–1.003; kill threshold 0.95). So even the bigger encoder's seizure probe reads spectra on real seizures, and a synthetic Δ can't be read as seizure knowledge. The original rules would turn W2 70's verdict from NULL into KILLED, not into a pass.
- **HAND sees the chaos/twin difference about 18 times more strongly** (HAND with the original linear probe: Δ +3.06 logit, p 1.6e-38; post hoc). HAND features explain 97% of the variance of base's synthetic seizure score, and the part they don't explain has no chaos effect (H5 residual Δ −0.14, p 0.87, post hoc).
- **The direction isn't consistent across chaotic systems.** For base-(a), Lorenz is +0.61 and logistic +0.59, but Rössler is −0.71. The same sign pattern shows up for small-(b) and small-(c). "Chaos looks more seizure-like than its twin" holds for two of the three systems.
- Readout (d)'s Δ is stable across 5 HGB seeds (Δ 0.085–0.116, Wilcoxon p 0.0008–0.008; post hoc).

**Base with readout (b)** (the D7 'best' readout): S1 0.893 (H1 vs HAND +0.003, p 0.41); H3 Δ +0.261, Wilcoxon p 1.4e-13, null p 0.0005 (2,000 reps). But base-PERM0-(b) also passes (Δ +0.182, Wilcoxon p 0.0012, null p 0.005), so this cell is **not** a flip, and K1 fires (retention 0.987; PERM 0.997).

**Original W2 70 decision inputs for the flip cell, base-(a)** (post hoc, D15/D17): H3 passes (Holm-20 p 0.010); H3b base − base-PERM0 Δ +0.093, Wilcoxon p 0.0024 (passes); K4 (PERM Δ ≥ UBM Δ) does not fire (0.074 < 0.167); **K1 fires** (retention 0.982 ≥ 0.95); H5 beyond HAND fails (HAND explains 96.6% of the synthetic-logit variance; residual Δ −0.14, p 0.87). Under W2 70's pre-registered rules ("KILLED: H3 passes but a kill test (K1-K5) fires") the run would be **KILLED**, not WEAK or STRONG.

## 3. Orca ecotypes (W2 4)

| encoder | readout | ubm_metric | ubm | perm | hand | test | effect | p | perm_effect | perm_p | H1_diff_vs_perm | H1_p |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| small | a | within-site AUC | 0.6057 | 0.5523 | 0.6381 | H2 UBM > HAND_best | -0.0324 | 0.884 | -0.0858 | 1 | 0.0534 | 0.001 |
| small | b | within-site AUC | 0.6066 | 0.5564 | 0.6381 | H2 UBM > HAND_best | -0.0315 | 0.8835 | -0.0817 | 1 | 0.0502 | 0 |
| small | c | within-site AUC | 0.6099 | 0.5575 | 0.6381 | H2 UBM > HAND_best | -0.0282 | 0.836 | -0.0806 | 1 | 0.0524 | 0 |
| small | d | within-site AUC | 0.5966 | 0.5439 | 0.6381 | H2 UBM > HAND_best | -0.0415 | 0.947 | -0.0942 | 1 | 0.0527 | 0.002 |
| base | a | within-site AUC | 0.6001 | 0.544 | 0.6381 | H2 UBM > HAND_best | -0.038 | 0.9065 | -0.0941 | 1 | 0.0561 | 0.001 |
| base | c | within-site AUC | 0.6285 | 0.5555 | 0.6381 | H2 UBM > HAND_best | -0.0096 | 0.6505 | -0.0826 | 1 | 0.073 | 0 |

What it says:
- **No readout or encoder beats HAND.** Every UBM cell stays below HAND_best (0.638): small (a) 0.606, (b) 0.607, (c) 0.610, (d) 0.597; base (a) 0.600, base (c) 0.629. All H2 p ≥ 0.65.
- **The biggest gain came from base with attention pooling:** 0.629, which closes about two thirds of the gap to HAND (−0.010, CI −0.059 to +0.040). That still isn't a pass, and the original kill tests that fired (K1: a duration+pitch twin at 0.594; K7: recorder sample rate decodable inside sites) are about the data, not the readout.
- UBM keeps beating scrambled weights with every readout (H1, +0.050 to +0.073, p ≤ 0.002). That matches the original: UBM carries something PERM doesn't, just not more than HAND.
- The nonlinear probe hurts both sides: UBM-(d) 0.597, HAND-(d) 0.614.

## 4. Hypnosis (#89)

| encoder | readout | ubm_metric | ubm | ubm_macro | perm | hand | test | effect | dz | p | perm_effect | perm_p |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| small | a | S1 N1 AUC | 0.8183 | 0.9206 | 0.7279 | 0.7352 | P1 true>sham | 0.0048 | 0.069 | 0.3016 | 0.0065 | 0.1543 |
| small | a | S1 N1 AUC | 0.8183 | 0.9206 | 0.7279 | 0.7352 | P3 label hyp>control | 0.0143 | 0.2231 | 0.0661 | 0.0088 | 0.0871 |
| small | b | S1 N1 AUC | 0.8136 | 0.9218 | 0.7231 | 0.7352 | P1 true>sham | 0.0067 | 0.0941 | 0.2307 | 0.0082 | 0.0889 |
| small | b | S1 N1 AUC | 0.8136 | 0.9218 | 0.7231 | 0.7352 | P3 label hyp>control | 0.0151 | 0.2605 | 0.0536 | 0.0126 | 0.0194 |
| small | c | S1 N1 AUC | 0.8083 | 0.9197 | – | 0.7352 | P1 true>sham | 0.0012 | 0.021 | 0.4399 | – | – |
| small | c | S1 N1 AUC | 0.8083 | 0.9197 | – | 0.7352 | P3 label hyp>control | 0.0105 | 0.1864 | 0.1035 | – | – |
| small | d | S1 N1 AUC | 0.7974 | 0.9121 | 0.7217 | 0.7352 | P1 true>sham | -0.0019 | -0.0355 | 0.6017 | 0.0064 | 0.1012 |
| small | d | S1 N1 AUC | 0.7974 | 0.9121 | 0.7217 | 0.7352 | P3 label hyp>control | 0.0117 | 0.2377 | 0.0554 | 0.0055 | 0.1381 |
| base | a | S1 N1 AUC | 0.8547 | 0.935 | – | 0.7352 | P1 true>sham | 0.0039 | 0.0436 | 0.3583 | – | – |
| base | a | S1 N1 AUC | 0.8547 | 0.935 | – | 0.7352 | P3 label hyp>control | 0.0186 | 0.2524 | 0.0511 | – | – |
| base | b | S1 N1 AUC | 0.8532 | 0.9376 | – | 0.7352 | P1 true>sham | 0.0004329 | 0.0052 | 0.4783 | – | – |
| base | b | S1 N1 AUC | 0.8532 | 0.9376 | – | 0.7352 | P3 label hyp>control | 0.0182 | 0.2698 | 0.0409 | – | – |

What it says:
- **The sleep probe is already near its ceiling.** S1 N1 AUC is (a) 0.818, (b) 0.814, (c) 0.808, (d) 0.797. Mean pooling with a linear probe is the best small-encoder readout, and all beat HAND (0.735) and PERM (0.72–0.73) as before.
- **P1 (true vs sham hypnosis) stays null everywhere:** p 0.23–0.60 for small readouts.
- **P3 (hypnosis vs control label) hovers just above 0.05 for every readout** (0.054, 0.10, 0.055), as in the original (0.062). **Scrambled weights do at least as well:** PERM-(a) 0.087, PERM-(b) **0.019**, PERM-(d) 0.138. Whatever drives P3, a randomly-weighted network sees it as well as UBM does, so it isn't UBM knowledge (the original also found the eye-state imbalance between arms).

**Base encoder.** The sleep probe gets clearly better: S1 macro 0.935 / N1 0.855 with (a), 0.938 / 0.853 with (b), against 0.921 / 0.818 for small. That is the largest encoder effect in this check, and bigger than I predicted. The hypnosis tests don't follow: P1 p 0.36 (a) and 0.48 (b); P3 p 0.051 (a) and **0.041** (b). Base-(b) P3 passes uncorrected but not Holm (adjusted 0.65). Base-PERM0 wasn't run (D18), so whether scrambled base weights match it is unknown. With small, scrambled weights matched or beat UBM on P3 for every readout tried.

## 5. Against the predictions

| Prediction (pre-registered) | Outcome |
|---|---|
| No flip | **Partly wrong.** One cell (chaos H3, base-(a)) meets the pre-registered flip rule. Under the original run's own kill rule it is KILLED, so there is still no pass. |
| Chaos: abs(Δ) < 0.15 and null p > 0.2 for every readout | **Wrong.** (b) +0.083, (d) +0.102, base-(a) +0.167, base-(b) +0.261, all p ≤ 0.005. Only (c) was null. |
| Chaos: S1 rises 0.00-0.03, H1 fails | Right (0.882-0.893; H1 p ≥ 0.41). |
| Orca H2: (b) −0.03, (c) −0.02, (d) −0.04, (e-a) −0.03, (e-best) −0.02, all p > 0.3 | Right: −0.032, −0.028, −0.042, −0.038, −0.010; p 0.65-0.95. |
| Orca: PERM gains about as much as UBM | Right (PERM (b)/(c) +0.004/+0.005 vs UBM +0.001/+0.004 over (a)). |
| Hypnosis S1 N1: (a) 0.82, (b) 0.83, (c) 0.84, (d) 0.82, base 0.83 | Small right to ±0.03 (0.818, 0.814, 0.808, 0.797). **Base wrong** (0.855). |
| Hypnosis P1 p > 0.2, P3 p > 0.05 everywhere | P1 right (0.23-0.60). P3 right for small (0.054-0.10), **wrong for base-(b)** (0.041). |
| Base within ±0.02 of small on every primary metric | **Wrong** for chaos H3, hypnosis S1 (+0.037) and orca with attention (+0.019, borderline). |

## 6. Things that could be silently wrong (most dangerous first)

1. **The base-(a) chaos flip partly depends on the null-extension rule.** The 200-rep shuffled null could only reach p = 0.005, which can't pass Holm across 20 tests; the extension to 2,000 reps (D6/D12, decided after seeing early results) is what makes a pass possible. The extension is statistically valid (sequential Monte Carlo, applied identically to UBM and PERM), but the rule was written after seeing results. Base-(a)'s Wilcoxon p (1.8e-7) would pass Holm on its own.
2. **The K1/H3b/H5 numbers that decide "KILLED rather than pass" are post hoc** (D9, D10, D15, D17). They use the original run's pre-registered definitions and thresholds, but I chose to compute them after seeing the H3 results. K1 fires with a wide margin everywhere (0.98–1.00 vs 0.95).
3. **Single PERM seed for readouts (b)-(d) and base** (seed 0; seed 7 for orca). The originals used 3 seeds for some tests. One seed can be unlucky either way; PERM-(b) on chaos and on hypnosis P3 both beat UBM, so that verdict doesn't hinge on the seed.
4. **The attention head (c) had fixed hyperparameters** (30 epochs, lr 1e-3, no projection matrices, D2) and wasn't tuned. A better-tuned head might do more. On orca it gave the best small and base results; on chaos and hypnosis it did nothing.
5. **"Best of (b)-(d)" for base was chosen on the small encoder's flip statistic** (D7), which slightly favours finding a pass.
6. **Second datasets and other kill-test inputs weren't rebuilt** (ds004100, DORI, ds006437, EOG). The checks here are limited to each run's primary dataset.
