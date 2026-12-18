# W5 single-channel sleep: pre-registration

Date: 2026-12-17, written 09:40–09:48 UTC. **No fit or score has been computed on real features.**

Before writing this I opened only the following:
- the W4 UBMz sleep confirmation code and write-ups;
- S3 listings, dataset_description.json, README, participants.tsv and channels.tsv of ds007181, ds005207 and ds005555;
- one ds005555 headband and PSG events.tsv (header lines only);
- one Surrey EDF header (channel names).

Real EEG has been touched in two ways, and neither compares features with labels:
- **Smoke build** of ds005207 sub-001, about 09:28–09:37 UTC. I checked array shapes, finiteness and that night's stage counts (682 W, 110 N1, 402 N2, 142 N3, 99 REM).
- **Full feature build**, started at 09:39 UTC, before this file was hashed (deviation D0). It computes features only.

Before the hash, every analysis step was run only on synthetic data (`analyze.py --dry`).

The SHA-256 of this file and of the code is in `docs/00_hashes.txt`. Any later change goes in `docs/deviations.md`, timestamped, before the affected result is seen.

## 1. Question

When an expert's best sleep channels (EOG, EMG, the rest of the montage) are missing, does frozen UBM-base, z-scored per night with label-free statistics (UBMz-b), add to equally z-scored handcrafted single-channel sleep features (HANDz)? And is that added value larger with one channel than with the full montage plus EOG/EMG? Each test runs within one lab at a time, with subjects held out.

## 2. Data (OpenNeuro, CC0, from s3.amazonaws.com/openneuro.org only)

| | ds007181 (Chongqing PSG) | ds005207 (Surrey PSG) | ds005555 BOAS headband (bonus) |
|---|---|---|---|
| nights / people | 59 / 59 (32 healthy, 27 zoster-associated neuralgia; group never used) | 19 / 19 healthy (sub-007 has no PSG EDF) | first night of each of the first 60 people by sub number (pid from participants.tsv) |
| labels | `stage` W/N1/N2/N3/REM, majority of 3 AASM scorers | `Sleep profile_psg.txt`, timestamp-aligned (W4 loader incl. its D1/D2 fixes) | `stage_hum` (3-scorer consensus on the simultaneous PSG; 8 = disconnected → unscored). Headband and PSG epoch grids are asserted identical. |
| A frontal (primary) | F4-M1 | F4:A1 | AF7 (HB_1, ref. M1) |
| A central (kill K3) | C4-M1 | C4:A1 | — |
| A Fp2 (descriptive) | Fp2-M1 | — (no Fp channel) | — |
| B, two channels | F4-M1 + C4-M1 | F4:A1 + C4:A1 | AF7 + AF8 |
| C, reference | F3 F4 C3 C4 O1 O2 + E1-M2, E2-M2, Chin1-Chin2 | F3 F4 C3 C4 O1 O2 + EOG1:A2, EOG2:A1, EMG1:EMG3 | — |

**Excluded datasets:**
- **HMC** (Hugging Face): not used. Two labs suffice, and its filter-setting trap (known_bad_v3) adds risk.
- **ds005555 PSG:** not a primary dataset. It already produced the W4 lead, and its PSG has only one bipolar EOG.

## 3. Epochs, readout, normalisation, context (fixed)

- **Scored windows:** ≤ 40 epochs per stage per night, rng = crc32("ds/unit") (the W4 rule). Only these windows are scored and used for training. Kappa is therefore on stage-balanced test sets.
- **UBM** (W4 readout, unchanged): `load_processor(size, device="eeg")` over the whole night for that channel set; two 8-s windows at onset+7 s and onset+15 s; token mean; the two windows averaged. Encoders: UBM-base (768-d), PERM-base (every parameter tensor permuted, torch.Generator seed 7), UBM-small (384-d). Channel positions come from standard_1005 (F4, C4, Fp2, AF7, AF8 …).
- **HAND** (single channel, 41 features per channel, full 30-s epoch): the W4 per-channel block (23) plus 18 sleep-specific features. The list is in 01_premortem.md and in `lib.sleep_extra`. Every threshold is fixed and relative to the window itself, so nothing is learned. B adds F4–C4 coherence in 6 bands. C adds W4-style coherence (all-pair mean + F3F4, C3C4, O1O2, F4C4, C4O2 per band) and the EXG block (W4 per-channel features on 2 EOG + 1 chin EMG). So HAND in C is the full-montage expert set with EOG/EMG.
- **Condition A has no EOG or EMG anywhere,** HAND included. The EXG block is used in A only in two descriptive arms (HANDz+EXGz, UBMz-b+HANDz+EXGz), which are labelled as such.
- **z-score ("z"):** for each night and block, subtract the mean and divide by the SD (floor 1e-6). The statistics come from 100 epochs evenly spaced over the whole scored record of that night, which is label-free. Raw arms are not z-scored.
- **Context:** every block, in every arm, is the concatenation of that block at epochs t−2, t−1, t, t+1, t+2 of the same night. Indices are clipped at the record edges. z-scoring is applied before concatenation. TIME is not given context.
- **TIME block** (kill K4): hours since the start of the scored record, the fraction of the record, and that fraction squared.

## 4. Arms (per condition)

| arm | A_F (F4) | A_C (C4) | B | C | A_P (Fp2, ds007181) | H1 / H2 (BOAS) |
|---|---|---|---|---|---|---|
| HAND, HANDz | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| UBM-b, UBMz-b, alone and +HANDz | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| PERM-b, PERMz-b, alone and +HANDz | ✓ | ✓ | ✓ | ✓ | — | ✓ |
| UBM-s, UBMz-s, alone and +HANDz | ✓ | ✓ | — | — | — | H1 only |
| TIME, HANDz+TIME, UBMz-b+HANDz+TIME | ✓ | ✓ | — | — | — | H1 |
| HANDz+EXGz, UBMz-b+HANDz+EXGz (descriptive) | ✓ | — | — | — | — | — |

UBM-small is dropped from B and C, and PERM from A_P, for compute (a ~3 h build budget on 4 CPUs). This was decided before any result and is logged as D1.

## 5. Probe and validation (W4, unchanged)

- **Probe:** `StandardScaler` fitted on the training windows, then `LogisticRegression(C=0.1, class_weight="balanced", lbfgs, max_iter=3000)`. No tuning. A class missing from training gets probability 0.
- **CV:** 5-fold night-held-out CV within each dataset, with folds = `default_rng(2026).permutation(n_nights)[f::5]`. In BOAS each night is a different person by construction.
- **Metric:** Cohen's kappa from the pooled confusion matrix over all held-out scored windows of the dataset. Also reported: balanced accuracy and per-stage F1.
- **Uncertainty:** night-level bootstrap with B = 2000 (multinomial weights over nights, rng 7), paired across arms and conditions. 95% percentile CI; one-sided p = (1 + #{Δ* ≤ 0}) / (B + 1).

## 6. Hypotheses and tests

**Primary family (Holm over 2, α = 0.05; both must pass):**
- P1: ds007181, condition A (F4-M1), Δκ(UBMz-b+HANDz − HANDz) > 0.
- P2: ds005207, the same.

**Shuffled-label null on the primary:** 200 reps per dataset. Labels are permuted within each training night (keeping its stage mix), and both arms are refit. p_null = (1 + #{null Δ ≥ observed}) / (reps + 1). It must be < 0.05 in both datasets.

**Secondary family (Holm over 8):**
- S1 (key mechanism claim): is the gain bigger in A than in C? [Δκ(UBMz-b+HANDz − HANDz) in A] − [same in C] > 0, paired night bootstrap. ×2 datasets.
- S2: per-stage F1 of UBMz-b+HANDz vs HANDz in A, for N1 and for REM. ×2 datasets.
- S3: UBMz-b+HANDz vs PERMz-b+HANDz in A. ×2 datasets.

**Descriptive (no Holm):**
- every arm × condition (scores.csv);
- the gain in B, and its difference from A and from C;
- what the extra channels are worth to HANDz itself (C vs A, B vs A);
- Fp2-M1 (ds007181);
- UBM-small;
- raw vs z;
- EXG absorption inside A;
- TIME alone;
- per-stage F1 in every condition;
- the BOAS headband bonus.

## 7. Kill tests

The definitions are in 01_premortem.md: K1 PERMz, K2 one or two subjects, K3 central channel (eye-movement leakage), K4 time of night. Each is computed in both primary datasets, and a kill fires if it fires in either. **If K3 fires, the write-up states that UBM is reading eye movements, not brain sleep.**

## 8. Verdict rules (mechanical)

- **BLOCKED:** data or compute prevents the primary in either dataset (ds007181 < 30 nights or Surrey < 15 nights built).
- **NULL:** P1 or P2 fails Holm, or either shuffled null has p ≥ 0.05, or the primary Δ < +0.010 in either dataset.
- **KILLED:** the primary passes, but any of K1–K4 fires.
- **STRONG:** the primary passes, no kill fires, Δ ≥ +0.020 in both datasets, and S1 (A > C) has a CI above 0 in both.
- **WEAK:** the primary passes and no kill fires, but STRONG is not met.

## 9. Bonus (descriptive): BOAS wearable headband

ds005555 headband channels HB_1/HB_2 (≈ AF7/AF8, referenced to the left mastoid) are scored against human consensus labels from the simultaneous PSG. It is the closest thing here to a real headband. It is built only after both primary datasets, and only if time allows. Conditions:
- H1: AF7 alone, every A arm (including TIME).
- H2: AF7 + AF8.

Primary-style contrast, K2/K4 analogues, and a shuffled null with up to 200 reps if time allows. It never enters the verdict. The headband has no EOG/EMG, so there is no C condition.

## 10. Power

From W4's paired per-night SD of the kappa difference (≈ 0.057 ds007181, ≈ 0.052 Surrey), the pooled-kappa SE is ≈ 0.0074 and ≈ 0.0119. With Holm's worst case (one-sided α 0.025) and 80% power, the minimum detectable Δ is ≈ 0.021 (ds007181) and ≈ 0.033 (Surrey). W4's shuffled-null 95th percentiles were +0.027 and +0.037, so in practice Surrey needs Δ ≳ +0.04 to pass both bars.

The S1 difference-of-differences has an SE roughly √2 larger, so its MDE is ≈ 0.03 / 0.047. **Surrey is again the weak link.** A Surrey miss with a positive point estimate is a power failure, not evidence against UBM.

## 11. Predicted numbers (written before running)

| | ds007181 | ds005207 |
|---|---|---|
| HANDz κ, A (F4) | 0.60 | 0.62 |
| HANDz κ, C (full + EOG/EMG) | 0.70 | 0.72 |
| **primary Δ (A)** | **+0.015** | **+0.030** |
| gain in C | +0.000 | +0.010 |
| S1 (A − C) | +0.015 | +0.020 |
| gain on C4 alone (K3) | +0.010 | +0.020 |
| PERMz-b+HANDz − HANDz (A) | −0.03 | −0.04 |
| TIME-only κ | 0.20 | 0.20 |
| N1 / REM F1 change (A) | +0.02 / +0.04 | +0.03 / +0.05 |

My main expectation: the A gain is small and positive in both labs, and bigger than in C. It is probably too small to pass both Holm and the null in Surrey. Predicted verdict: NULL 55%, WEAK 20%, KILLED 17% (mostly K3), STRONG 8%.

## 12. Housekeeping

- One fresh process per night (2 workers × 2 threads). Writes are atomic and the build is resumable. Each night is retried once, then dropped and logged. Downloads are deleted after each night.
- **Public, consented, de-identified CC0 data only.** No re-identification and no diagnosis claims (ds007181's patient group is never used). UBM weights are CC BY-NC 4.0, so this is non-commercial research. CPU only, $0 GPU.
