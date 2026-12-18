# P-C recording-setup detector: results

**Verdict: NULL.**

On the primary target, amplifier manufacturer on held-out datasets, frozen UBM-base scored 0.267 balanced accuracy. The best handcrafted QC set scored 0.194 and the scrambled-weight network 0.174. None of these beat a shuffled-label null (UBM-base p = 0.28). The Holm-corrected comparisons were not significant (UBM vs HAND p = 0.21, UBM+HAND vs HAND p = 0.20).

Every arm recognises a dataset it has already seen (0.72 to 0.86). None of them carries "this is a BioSemi / Brain Products / EGI / Neuroscan recording" over to a dataset it hasn't seen. The one lead is post-hoc. On reference scheme (T4), UBM beat HAND and its own null, but the signal looks like "BioSemi active electrodes with CMS/DRL", and it rests on 3 BioSemi datasets.

N = 120 recordings: 10 OpenNeuro datasets × 12 people, one recording each, up to 180 s. Every split holds people out. Full tables are in `results/results_tables.md`; raw numbers are in `results/results.json`, `main_table.csv` and `ladder.csv`.

## How to read the numbers

When whole datasets are held out and the label belongs to the dataset, random features score *below* the nominal chance. The held-out class is under-represented in training, so the classifier leans away from it. The smoke test on random features (deviation D1) showed this, and so does the real null. The UBM-base null averaged 0.20 and HAND's 0.15, against a nominal 0.25 for four classes. **Compare each score with its null, not with 1/classes.**

## Primary: T2, manufacturer on held-out datasets (4 classes)

| arm | LR | GBM |
|---|---|---|
| HAND-QC | 0.188 | 0.194 |
| HAND-QCz | 0.184 | 0.184 |
| UBM-small | 0.302 | 0.191 |
| UBM-base | **0.267** | 0.153 |
| PERM-small | 0.208 | 0.177 |
| PERM-base | 0.174 | 0.135 |
| UBM+HAND-QC | 0.288 | 0.247 |

- **Δ1**, UBM-base (LR) minus best HAND (HAND-QC, GBM): +0.073, 95% cluster-bootstrap CI [−0.073, +0.250], Holm p 0.207.
- **Δ2**, UBM+HAND-QC minus HAND-QC (both GBM): +0.052 [−0.019, +0.135], Holm p 0.198.
- **UBM-base minus PERM-base:** +0.094 [−0.026, +0.253]. UBM-small minus PERM-small: +0.094 [−0.010, +0.225].

Shuffled-label null (manufacturer labels permuted across datasets, 200 reps):

| arm | observed | null mean | null 95th | p |
|---|---|---|---|---|
| UBM-base (LR) | 0.267 | 0.204 | 0.368 | 0.28 |
| UBM+HAND-QC (GBM) | 0.247 | 0.138 | 0.260 | 0.07 |
| HAND-QC (GBM) | 0.194 | 0.146 | 0.281 | 0.27 |

No criterion for STRONG or WEAK was met. K1 also fired, since the UBM−PERM CI includes zero. That doesn't matter once the result is NULL.

**Per held-out dataset (UBM-base, LR):**
- **Correct most of the time:** ds002778 (BioSemi) 10 of 12, ds006839 (Neuroscan) 8 of 12, ds004444 (EGI) 6 of 12.
- **Wrong every time:** both Brain Products datasets and two of the three Neuroscan sets. ds004626 was called Brain Products 10 times and ds005815 was called BioSemi 11 times.

HAND-QC GBM's misses are spread differently, but just as badly. With 10 datasets, one or two that happen to land right move the score by 0.1.

## Kill tests and diagnostics

**K4, datasets held out vs seen.** T2 was re-run with people held out but every dataset present in training:

| arm | held out | seen | gap |
|---|---|---|---|
| HAND-QC (GBM) | 0.194 | 0.736 | +0.54 |
| UBM-base (LR) | 0.267 | 0.806 | +0.54 |
| UBM+HAND (LR) | 0.288 | 0.858 | +0.57 |
| PERM-base (LR) | 0.174 | 0.420 | +0.25 |

Everything that works here works by recognising the dataset. That matches the earlier sleep findings (lab identification 0.81 to 0.97). UBM is slightly better than HAND at it. Neither generalises to an unseen dataset.

**K3, harmonisation ladder.** Balanced accuracy (LR) as steps are added:

| target, arm | L0 none | +CAR | +CAR+filter | FULL (+z) | FULL without CAR | FULL without filter |
|---|---|---|---|---|---|---|
| T1 UBM-base | 0.925 | 0.783 | 0.725 | 0.725 | 0.883 | 0.783 |
| T1 HAND-QC | 0.833 | 0.775 | 0.700 | 0.667 | 0.733 | 0.742 |
| T1 PERM-base | 0.567 | 0.550 | 0.425 | 0.425 | 0.425 | 0.550 |
| T2 UBM-base | 0.219 | 0.281 | 0.267 | 0.267 | 0.240 | 0.281 |
| T2 HAND-QC | 0.080 | 0.163 | 0.170 | 0.188 | 0.215 | 0.059 |
| T2 PERM-base | 0.278 | 0.125 | 0.174 | 0.174 | 0.194 | 0.125 |

What the ladder shows:
- **UBM keys mostly on reference and spatial structure.** Re-referencing to the common average is the step that costs UBM the most dataset identity (T1: 0.93 to 0.78, and leaving CAR out of FULL restores 0.88). The band-pass/notch step matters more for HAND.
- **The z-score step is a no-op for UBM**, as expected, because the processor rescales every recording anyway.
- **On T2, harmonisation helps HAND** (0.08 at L0, where it learns dataset quirks that point the wrong way on a new dataset, up to 0.19 at FULL). It barely moves UBM. Neither gets above its null.

**K2, task vs rest.** Scored on the 6 rest datasets only, Δ1 was +0.083, about the same as overall, so task/rest is not what UBM uses. A rest-vs-task classifier with datasets held out reached only 0.54 to 0.65 for any arm, so task status leaks little after harmonisation.

## Secondary targets

| target | UBM-base (LR) | best HAND | Δ [95% CI] | UBM − PERM [95% CI] |
|---|---|---|---|---|
| T1 dataset, people held out (10 classes) | 0.725 | 0.675 (HAND-QCz, LR) | +0.050 [−0.083, +0.200] | +0.300 [+0.150, +0.458] |
| T3 mains 50 vs 60 Hz, datasets held out | 0.597 | 0.462 (HAND-QCz, GBM) | +0.135 [−0.092, +0.355] | −0.007 [−0.161, +0.165] |
| T4 reference class, datasets held out (3 classes, 9 datasets) | 0.539 | 0.342 (HAND-QCz, LR) | +0.197 [+0.042, +0.389] | +0.253 [+0.042, +0.425] |

- **T1.** UBM and HAND are about equal after harmonisation (UBM+HAND 0.758), and both are well above PERM. UBM's training matters for recognising a dataset again.
- **T3, mains frequency.** UBM-base and PERM-base score the same (0.60 each), so whatever UBM picks up here is a filter-response effect, not learned. After identical 50 and 60 Hz notches, nobody recovers the mains frequency of an unseen dataset reliably.
- **T4, reference (post-hoc null, deviation H1).** UBM-base p = 0.025 and UBM-small p = 0.015 against a dataset-level shuffled null (null mean about 0.24). PERM-base (p = 0.38) and HAND-QCz (p = 0.19) don't beat theirs.

The per-dataset view (H2) shows where T4 comes from. UBM gets both CMS/DRL datasets right (ds002778 0.83, ds005662 0.92). It calls ds003775 "CMS/DRL" 9 times out of 12. ds003775 is also a BioSemi recording; its sidecar says "average", which is probably a reference applied afterwards. It misses ds007609 (the other "average" set). So the T4 signal is most plausibly "this came from a BioSemi active-electrode CMS/DRL system". It survives CAR, filtering and z-scoring, and PERM doesn't have it. But it rests on 3 BioSemi datasets, it wasn't pre-registered with a null, and on the pre-registered manufacturer task, UBM got only 1 of the 3 BioSemi datasets mostly right.

## Mismatch flag demo (exploratory)

The setup planted wrong labels and scored each recording by how unlikely the model found its stated label. Mean over 20 plantings:

| setting | UBM-base (LR) | HAND-QC (LR) | HAND-QC (GBM) | UBM+HAND (GBM) | PERM-base (LR) |
|---|---|---|---|---|---|
| wrong *dataset* label, dataset known (T1); AUROC / precision@k | 0.958 / 0.65 | 0.939 / 0.63 | 0.936 / 0.62 | 0.956 / 0.66 | 0.816 / 0.38 |
| wrong *manufacturer* label, unseen dataset (T2); AUROC / precision@k | 0.534 / 0.20 | 0.463 / 0.11 | 0.441 / 0.16 | 0.503 / 0.13 | 0.431 / 0.14 |

A "this recording doesn't belong to this dataset" flag works when the dataset is in the training pool, with AUROC about 0.95 for UBM and HAND alike. A "the metadata says Neuroscan but this looks like BioSemi" flag for a new dataset is at chance for everyone.

## Predictions vs outcome

I predicted NULL, with T2 near 0.35 to 0.40 and a memorisation gap of 0.5 to 0.6. The gap was right (0.54). T2 came in lower for everyone than I predicted, because of the below-chance baseline for held-out datasets. T1 also came in lower (0.73 vs 0.90 predicted), because the harmonisation removed more dataset identity than I expected.

## Limits

- Ten datasets is the binding constraint. With dataset-level labels, the effective sample size for T2-T4 is 10 (or 9), not 120. The CIs are correspondingly wide.
- Manufacturer is tangled up with lab practice (caps, gel, electrode type, lab software filters). Even a T2 win would have meant "setup family", not "amplifier circuit".
- ds007609 was shared already preprocessed (CleanLine, 50 Hz low-pass, average reference). ds005815 gives only 77 s per recording.
- EGI channels are mapped to 10-20 positions approximately (published equivalents for 129 channels, nearest electrode for 256).
- No people were identified, matched or linked. The only targets are setup labels taken from the BIDS sidecars.
