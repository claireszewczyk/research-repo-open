# S2 label-free retrieval confirmation: results

Pre-registered (hash `docs/00_hashes.txt`, written 01:54:41 UTC and uploaded to Drive before any retrieval metric).
Primary metric: macro precision@5 of other-subject nearest neighbours (cosine), no training. UBM\* = UBM-base,
per-channel pooled, z per recording (frozen from W6). HAND\* = oracle best of raw/z/zw per lab (HANDz won every time).
Full tables: `results/tables.md`; everything: `results/results.json`.

## Headline
**STRONG by the pre-registered rule: 3 of 3 new labs pass, the no-Wake condition holds, and no pre-registered kill
fires.** UBM beats the best handcrafted features by +0.042 (BOAS), +0.047 (Surrey) and +0.062 (Arizona eyes), still
leads by +0.062 to +0.074 when both arms are residualised on amplitude and line noise, and leads without Wake by
+0.025 (BOAS) and +0.028 (Surrey). Every primary test sits at the permutation floor (Holm p ≈ 0.008).

**But a post-hoc break attempt dents one lab.** When the artifact features are *added* to HAND (one label-free
HAND+ART arm) instead of residualised out, BOAS's lead drops to +0.028 (below the 0.03 bar) and its no-Wake lead to
+0.017 (CI includes 0). Surrey (+0.042; no-Wake +0.021, CI > 0) and eyes (+0.059) hold. So the confirmed claim is
"2 to 3 labs", and the no-Wake part rests mainly on Surrey. This is post hoc and does not change the verdict, but it
is the first thing the next round must pre-register.

## Primary table (macro P@5)
| lab | subj | HAND\* | UBM\* | PERM\* | Δ1 [95% CI] | Δ3 AMP-resid both [CI] | UBM−PERM [CI] | Holm P1 / P3 | pass → after kills |
|---|---|---|---|---|---|---|---|---|---|
| BOAS ds005555 | 25 | 0.604 | 0.645 | 0.499 | **+0.042** [+0.022, +0.061] | +0.065 [+0.042, +0.085] | +0.146 [+0.120, +0.169] | 0.008 / 0.008 | yes → yes |
| SURREY ds005207 | 19 | 0.626 | 0.673 | 0.518 | **+0.047** [+0.033, +0.063] | +0.074 [+0.060, +0.087] | +0.154 [+0.142, +0.166] | 0.008 / 0.008 | yes → yes |
| EYES ds003478 | 40 | 0.885 | 0.947 | 0.777 | **+0.062** [+0.044, +0.084] | +0.062 [+0.040, +0.082] | +0.170 [+0.142, +0.200] | 0.008 / 0.008 | yes → yes |
Chance: 0.20 (sleep), 0.50 (eyes); 200-shuffle chance means were at those values. mAP Δ: +0.065 (BOAS), +0.085
(Surrey), +0.099 (eyes). Per-subject Δ > 0 in 20/25, 18/19 and 35/40 subjects.

## P2: sleep without Wake (queries and pile N1/N2/N3/REM)
| lab | HAND\* | UBM\* | Δ2 [CI] | Holm | Δ2 after ART-resid both (reported) | Δ2 vs HAND+ART concat (post hoc) |
|---|---|---|---|---|---|---|
| BOAS | 0.632 | 0.657 | **+0.025** [+0.003, +0.048] | 0.0135 | +0.042 [+0.020, +0.065] | +0.017 [−0.009, +0.043] |
| SURREY | 0.633 | 0.661 | **+0.028** [+0.020, +0.036] | 0.008 | +0.020 [−0.005, +0.043] | +0.021 [+0.014, +0.029] |
W6 found only +0.014 without Wake on ds007181. Here it is about +0.025 in both new labs and passes Holm, but it is
about half the all-stage gain, and each of the two artifact checks pulls one of the two labs' CI down to 0.

## Kill tests (all pre-registered; none fired)
| lab | ART\* P@5 (UBM\* − 0.01 bar) | Δ after ART-resid both | TIME\* | CSLS Δ | mutual-NN Δ | min leave-one-class-out Δ | equal-count Δ | LOSO min Δ |
|---|---|---|---|---|---|---|---|---|
| BOAS | 0.524 (0.635) | +0.065 [+0.045, +0.086] | 0.235 | +0.051 | +0.056 | **+0.016** (drop Wake; bar 0.01) | +0.049 | +0.037 |
| SURREY | 0.540 (0.663) | +0.064 [+0.049, +0.076] | 0.239 | +0.057 | +0.057 | +0.038 | +0.048 | +0.043 |
| EYES | 0.862 (0.937) | +0.044 [+0.024, +0.065] | 0.505 | +0.068 | +0.030 | +0.045 | +0.069 | +0.058 |
Per-class Δ: BOAS W +0.147, N1 +0.014, N2 +0.019, N3 +0.001, REM +0.027. Surrey W +0.083, N1 +0.046, N2 +0.008,
N3 +0.077, REM +0.021. Eyes EC +0.079, EO +0.045. Hubness again higher for UBM (skew 2.8-3.6 vs 2.3-2.4), but CSLS
and mutual-NN keep the gain (mutual-NN covers fewer UBM queries: 47-55% vs 62-67%).

## Post hoc break attempts (`results/posthoc_breaks.json`, deviation D-4)
| lab | set | HAND+ART | HAND+ART+AMP | HAND+ART+AMP+TIME | UBM\* | Δ vs best concat [CI] |
|---|---|---|---|---|---|---|
| BOAS | P1 | 0.617 | 0.620 | 0.622 | 0.645 | +0.023 [+0.006, +0.041] |
| BOAS | P2 | 0.640 | 0.641 | 0.644 | 0.657 | +0.012 [−0.014, +0.038] |
| SURREY | P1 | 0.631 | 0.632 | 0.632 | 0.673 | +0.040 [+0.025, +0.058] |
| SURREY | P2 | 0.639 | 0.638 | 0.636 | 0.661 | +0.021 [+0.014, +0.029] |
| EYES | P1 | 0.888 | 0.890 | 0.890 | 0.947 | +0.057 [+0.038, +0.079] |

## Secondary
- **Cross-lab retrieval (sleep):** Surrey → BOAS: UBM 0.608 vs HAND 0.549, **Δ +0.058** [+0.041, +0.079]; BOAS →
  Surrey: 0.613 vs 0.595, Δ +0.017 [+0.003, +0.033]. PERM 0.48-0.49. Asymmetric, as in W6 (+0.073 / +0.037).
  ART was not compared across labs (EOG count differs; D-3). Eyes ↔ ds004148 was not run (time).
- **Auto-labelling a new recording** (leave-one-subject-out, kNN-10 vote vs supervised classifiers on HANDz):
  | lab | kNN-UBM κ | kNN-HAND κ | LR-HANDz κ | GBM-HANDz κ |
  |---|---|---|---|---|
  | BOAS | **0.685** | 0.643 | 0.626 | 0.673 |
  | SURREY | 0.717 | 0.682 | 0.655 | **0.722** |
  | EYES | 0.922 | 0.791 | **0.933** | 0.899 |
  Zero-training kNN in UBM space matches a supervised GBM/LR trained on the same pile (κ within ±0.01-0.03). It
  does not beat the best supervised baseline in 2 of 3 labs. Cross-lab: kNN-UBM κ 0.686 vs LR-HANDz 0.532
  (Surrey → BOAS) and 0.505 vs 0.488 (BOAS → Surrey).
- **Cluster purity / ARI (k-means):** UBM 0.725 / 0.35 (BOAS), 0.735 / 0.43 (Surrey), 0.938 / 0.77 (eyes) vs HANDz
  0.661 / 0.21, 0.627 / 0.23, 0.878 / 0.57. PERM lowest of the embeddings.

## Predictions vs outcome
I predicted WEAK (BOAS pass, Surrey borderline, eyes killed by ART, P2 not significant). All three went the other way:
Δ1 +0.04 / +0.05 / +0.06 vs predicted +0.04 / +0.03 / +0.02; P2 +0.025 / +0.028 vs +0.01 / +0.005; ART on eyes
0.862 vs predicted 0.80, still well under UBM.

## Things that could be silently wrong, ranked by danger
1. **BOAS's lead is partly artifact information.** Adding ART features to HAND cuts BOAS to +0.023 (P1) and +0.012
   (P2, n.s.). BOAS's leave-Wake-out Δ (+0.016) sits just above the 0.01 kill bar. Treat BOAS as a partial pass.
2. **The no-Wake gain is small and fragile.** +0.025 / +0.028, and each artifact check (residualise or concatenate)
   puts one of the two labs' CI at 0. "UBM understands sleep stages better than handcrafted features" is supported
   mainly by Surrey's N1 and N3 (+0.046, +0.077).
3. **Holm p-values sit at the permutation floor** (1/1001 × 8). The evidence is the CIs and the replication, not the
   p-values.
4. **The HAND baseline is EEG-only, 35 Hz capped and unsupervised.** A supervised GBM on HANDz reaches the same
   labelling accuracy as kNN-UBM. The claim is about label-free similarity, not about beating trained classifiers.
5. **ds003478 eye state comes from trigger codes** (odd = closed), read from the dataset's own code and task file, not
   from the EEG. Block order is counterbalanced, and TIME sits at chance (0.505).
6. **Hubness.** UBM's neighbour graph is more hub-dominated. CSLS and mutual-NN keep the gain, but mutual-NN covers
   fewer UBM queries.
7. BOAS per-subject Δ correlates negatively with recording length (ρ = −0.51); equal-count subsampling keeps +0.049.
8. The cross-lab step crashed once (D-3) and was fixed before results were read. Primary numbers were not recomputed.
