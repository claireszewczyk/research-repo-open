# Results for idea #30: lithium cell voltage curves read as EEG

**Headline: NULL.** Read as EEG by frozen UBM, a cell's charging curve tells you nothing about its state of health beyond what scrambled weights, handcrafted features or the cycle count already tell you. Across labs it's worse than nothing. Trained on 76 HUST cells, the UBM probe ranks the 3 Aalborg cells' checkups in the wrong order (Spearman ρ = −0.48), while the boring twin it was meant to beat ranks them almost perfectly (ρ = 0.98). That twin is the raw length in seconds of each charge.

Everything below follows docs/preregistration.md (SHA-256 `e087ccb7…b73`, committed before any primary download). Deviations D1–D5 are in docs/deviations.md. D2 (an Aalborg label parser fix) and D4 (an engineering speed-up) were both logged before any result was computed. Raw numbers are in results/primary.json, results/null.json and results/kills.json.

## Data actually used

| | HUST (train, within-lab test) | Aalborg (cross-lab test only) |
|---|---|---|
| Cells | 76 (1-1 excluded as the structure pilot) | 3 |
| Windows | 13,566 charge curves (every 10th cycle, main band) | 161 checkups (C/2 charge) |
| SOH range | 0.73–1.02 | 0.78–1.00 |
| Charge rate in window | 5C | C/2 (K1 also uses C/4) |
| Logging | every 5 s | every 1 s |

Each window is the voltage over the fixed band q ∈ [0.10, 0.60] of the cell's initial capacity. It's resampled to 64 points, spline-upsampled to 8 s at 200 Hz on Cz, and passed through the official UBM processor. Every window has the same length whatever the cell's capacity.

## Primary results (Spearman ρ, with cluster-bootstrap 95% CI)

| Representation | HUST within-lab ρ (by-cell 5-fold) | Aalborg cross-lab ρ | Aalborg MAE (SOH units) |
|---|---|---|---|
| **UBM** | **0.957** [0.951, 0.964] | **−0.475** [−0.687, −0.178] | 1.97 |
| PERM0 / PERM1 / PERM2 | 0.964 / **0.965** / 0.964 | **0.657** / −0.034 / 0.512 | 28.7 / 2.25 / 33.8 |
| HAND (15 features incl. DUR) | 0.984 [0.978, 0.989] | 0.939 [0.867, 0.983] | 0.85 |
| LIN-RAW (ridge on 64 raw volts) | 0.950 | 0.597 [0.261, 0.801] | 0.40 |
| DUR only (charge length, raw seconds) | 0.870 | **0.980** | 1.33 |
| LEVEL2 (mean V, V end − start) | 0.761 | 0.765 | 0.27 |
| CYC (cycle index only) | 0.957 | n/a | n/a |

Per Aalborg cell, UBM's ρ is −0.82, −0.26 and +0.08. HAND's is 0.91, 0.93 and 0.89. AUC for SOH < 0.90 on Aalborg is 0.33 for UBM, 0.97 for HAND and 1.00 for DUR alone.

Absolute predictions are off scale for every learned representation. UBM's cross-lab MAE is about 2 SOH units, and PERM0 predicts SOH around 30. Only rank metrics mean anything across labs, and the pre-registration used Spearman for that reason.

### Confirmatory tests (one-sided, Holm over 4)

| Test | ρ difference [95% CI] | p | Holm p | Result |
|---|---|---|---|---|
| H1 within: UBM > best PERM (PERM1) | −0.008 [−0.011, −0.005] | 1.00 | 1.00 | fails, PERM is slightly better |
| H2 within: UBM > HAND | −0.027 [−0.033, −0.020] | 1.00 | 1.00 | fails |
| H3 cross: UBM > best PERM (PERM0) | −1.13 [−1.49, −0.62] | 1.00 | 1.00 | fails |
| H4 cross: UBM > HAND | −1.42 [−1.61, −1.12] | 1.00 | 1.00 | fails |

The best PERM seed was chosen on the test set, as pre-registered, and that flatters PERM. It makes no difference here. The median PERM seed (0.51) also beats UBM across labs.

### Shuffled-label null (200 refits)
- **Cross-lab.** UBM's ρ of −0.475 sits against a null with mean −0.002 and SD 0.247, so p = 0.995. That's no better than chance, and the sign is wrong.
- **Within HUST.** UBM's 0.957 against a null mean of −0.01 gives p = 0.005, the smallest value 200 reps can give. Within-lab SOH tracking is real, and every method has it.

**Gate S1 passed** (within-HUST ρ ≥ 0.60), so the battery-as-EEG representation is interpretable, and this is a true null rather than a broken pipeline.

## Kill tests

| Kill test | Result | Reading |
|---|---|---|
| K1, rate check (Aalborg C/4 charge) | UBM −0.58, best PERM 0.79, HAND 0.92, DUR 0.996 | Passes the letter of the test (same sign as C/2), but only because UBM is wrong in the same direction at both rates |
| K2, band shift to [0.05, 0.45] plus duration partial | UBM cross-lab **+0.54** against best PERM −0.32, HAND 0.58, LIN-RAW 0.59. HUST partial ρ of UBM with SOH given DUR is 0.92, and given DUR and cycle 0.77 | Passes as written. But UBM's cross-lab sign flips between two bands of the same curve, so this +0.54 is not a finding (danger item 1) |
| K3, voltage level (LEVEL2) | Within HUST, UBM 0.957 against LEVEL2 0.761 | Passes. UBM sees more than level within a lab |
| K4, cycle-count confound | CYC alone 0.957, the same as UBM. Median within-cell partial ρ of UBM given cycle is 0.02 (64% of cells positive, 7 undefined). Pooled partial is 0.69 | Inside a single cell, UBM adds essentially nothing beyond "how far through life" this cycle is |
| K5, 32-point grid | UBM cross-lab +0.06 against −0.48 at 64 points | **Fails.** The sign depends on interpolation detail |

## Exploratory (not pre-registered): why cross-lab goes haywire
results/exploratory_domain_shift.json compares the two labs in each feature space.

- A logistic classifier tells HUST windows from Aalborg windows with AUC 1.00 in UBM, PERM and HAND space (0.99 on raw curves).
- Aalborg's UBM embeddings sit a median 4.1 SD away from the HUST cloud. PERM's sit 6.3 SD away and HAND's 2.7 SD.
- So every cross-lab prediction is an extrapolation, and ranks inside the extrapolated region are close to arbitrary.
- HAND survives because its strongest feature, charge duration, is monotone in capacity in any lab, so a positive weight learned in HUST still ranks Aalborg correctly. That's the boring twin, working as designed.

## Predicted against actual

| | Predicted | Actual |
|---|---|---|
| HUST ρ, UBM / PERM / HAND / LIN-RAW | 0.85 / 0.80 / 0.95 / 0.95 | 0.957 / 0.965 / 0.984 / 0.950 |
| Aalborg ρ, UBM / PERM / HAND / LIN-RAW | 0.30 / 0.20 / 0.60 / 0.30 | −0.475 / 0.657 / 0.939 / 0.597 |
| Verdict | NULL | NULL |

I underestimated how easy within-lab SOH is for everything, and how much the duration twin would carry HAND across labs.

## Weird things, ranked by danger (silently wrong first)

1. **K2's +0.54 looks like a positive result and isn't.** In one pre-registered variant, the band [0.05, 0.45], UBM beats all three scrambled-weight models across labs (0.54 against −0.32). The same model gives −0.48 on the main band and +0.06 on the 32-point grid. With domain AUC at 1.0, the cross-lab sign is noise from extrapolation. Anyone reporting only that variant would be publishing a fluke.
2. **The boring twin wins outright.** Charge length in raw seconds, learned in another lab at a 10x different rate, ranks Aalborg checkups at ρ = 0.98 (0.996 with the C/4 charge). Any model fed whole, variable-length files would "transfer" through file length. The fixed-band window kept that away from UBM, and without it this test would have produced a false positive.
3. **The first Aalborg label was silently wrong (fixed before results, D2).** Taking the first C/4 discharge of each checkup gave SOH 0.55–0.75 with mid-sequence jumps, because that discharge starts from whatever charge the cell arrived with. A smooth-looking but wrong label set would have flowed straight into the probes. A smaller residual oddity remains. In Aalborg Cell1, rounds 38–48, the C/2 charge is shorter than the capacity label implies (duration ratio 0.77 against SOH 0.82), perhaps a protocol change. It touches DUR and those windows only.
4. **Within-lab numbers mean nothing here.** Cycle count alone gives the same ρ as UBM (0.957), and inside a cell UBM's partial ρ given cycle is about 0.02. A paper reporting only within-dataset SOH from a foundation model on HUST would look like success.
5. **Absolute predictions are absurd across labs** (UBM MAE about 2, PERM up to 34 SOH units). Any cross-lab SOH claim that reports R² or MAE without checking for this would hide the domain gap. Every cross-lab R² here is hugely negative.
6. **Selection in the training band.** The main band drops 48% of HUST cycles below SOH 0.80, because the 5C step stops before q = 0.60. Aalborg's floor (0.78) is inside the kept range, so this doesn't drive the null, but it would matter for weaker test cells.
7. **Pretrained weights lose to scrambled ones within a lab**, by a small but consistent margin (−0.008, CI excludes 0). Human-EEG pretraining doesn't help on this signal at all.

## Compute
About 1.5 hours wall clock on 4 CPUs. Downloads took 1 minute (HUST zip 1.19 GB, Aalborg's 161 checkup files by ranged reads). Window building took 2 minutes, embeddings about 15, and the analysis with its 200-rep null 7.5. $0 GPU. No blocked hosts were needed and no registration forms came up.
