# Pre-registration: idea #87, "Psychedelic brain sits closer to infant than adult wake in UBM space"

Written 2026-12-16 (UTC), before any EEG signal data was downloaded. Only S3 listings, BIDS sidecars (README, json, tsv, .vhdr headers, one .set header) were read. Hashed with SHA-256 (`docs/preregistration.md.sha256`). Anything changed after this point goes in `docs/deviations.md`.

Parallel session of "UBM discovery round 2". Lane: #87 only. Round 2's pick #38 and its mouse kill tests (#139, #82, #147, #83, #104, #96, #101) are not touched.

## 0. Dataset check against S3 (done before writing this)

| Round 2 said | What S3 actually holds | Decision |
|---|---|---|
| ds003059 = psychedelic MEG/EEG | **fMRI only** (LSD vs placebo BOLD NIfTI volumes, 20 subjects, no `meg/` or `eeg/` folder anywhere in 1,000+ keys) | Not usable as EEG/MEG. |
| ds006072 = second dataset (fMRI) | Psilocybin vs methylphenidate, raw multi-echo NIfTI, 7 people | Not usable: the UBM fMRI processor only reads **CIFTI dtseries in fsLR space** (`processor.py`: `space="fsLR"`). Neither psychedelic set ships fsLR CIFTI, and making it (fMRIPrep + surface projection) is not feasible on 4 CPUs overnight. There's also no infant fMRI in fsLR on a reachable host, so the infant anchor couldn't be built in fMRI either. |
| "closest public psychedelic-vs-placebo EEG/MEG" | I scanned all 2,583 OpenNeuro dataset names on S3 for psilo/LSD/DMT/ayahuasca/ketamine/psychedelic/nitrous/MDMA/drug/pharmac/placebo. Hits that involve psychedelics: ds003059, ds006072, ds006644 (DMT+harmine, fMRI only), ds007768 (DMT, FDG-PET), ds005917 (ketamine, fMRI only), ds001725/ds002154 (mouse fMRI). **None has EEG or MEG.** Hugging Face dataset search for DMT/psilocybin/LSD/ketamine/psychedelic/ayahuasca found no brain recordings. | The only public psychedelic EEG I found is the inhaled-DMT EEG set (35 people, eyes open/closed) on **zenodo.org (record 3992359)**, and the proxy returns 403 for zenodo.org. |
| ds004577 infants | Real: 103 infants in their first year, UNAM Mexico, 21-ch at 200 Hz, hardware 0.5-30 Hz. Events mark `eyes_closed` (most of each file) then `eyes_open`. **Danger:** this lab's papers describe infant quiet-sleep EEG, so `eyes_closed` segments may be sleep. | Use only `eyes_open` segments as "infant wake". Eyes-closed is probed separately as an exploratory sleep-contamination check. |
| ds005106 infants | Real: 42 infants (34 not excluded), 5-12 months, awake on a caregiver's lap watching 5 Hz RSVP, BrainVision R-net 32-ch, 500 Hz, Western Sydney University. Ages in participants.tsv. | Use it. |

**Consequence: the drug half of #87 (H4 below) is BLOCKED tonight for lack of reachable data.** What can run is everything the drug test would depend on: the infant-vs-adult axis, whether it survives the device twin, and whether it's just alpha. If the axis turns out to be "just less alpha", #87 is dead whatever the drug data shows. That question is answerable now and is the main business of this run.

Adult wake comparators (chosen from headers only, to match each infant set):
- **Pair A (same lab, same paradigm family):** infants ds005106 vs adults **ds003825** (Grootswagers lab, Western Sydney Univ., 10 Hz RSVP, BrainVision actiCap 63-ch, 1000 Hz). Only a 300 s slice of each adult file is fetched with an HTTP Range request (the .eeg is multiplexed float32, so a byte range is a time range).
- **Pair B (rest):** infants ds004577 `eyes_open` vs adults **ds004148** session 1 `eyes-open` rest (Southwest Univ. Chongqing, 61-ch, 500 Hz, 5 min). ds004148 `eyes-closed` is used for the natural-alpha control K4.

## 1. What two hostile reviewers would insist on, folded in

**Skeptical reviewer of foundation-model transfer claims:**
- "Closer to infant" must be a probe trained on independent infant/adult data and applied zero-shot. No tuning on drug data, and the decision threshold is fixed before the drug data. → The probe is a logistic regression on frozen mean-pooled tokens. C is fixed at 1.0 and the threshold is not used (AUC and mean score only).
- Compare against scrambled weights (PERM) and handcrafted features (HAND), with the same probe. → Done for every number.
- Test at subject level, not window level. → Subject AUC on the per-subject mean score. Leave-subject-out within a pair, never pooling windows across the train/test split.
- Show the transfer generalises across sites. → The headline is the cross-pair test (train on A, test on B, and B on A).

**Artefact-hunting signal engineer:**
- Infant vs adult is perfectly confounded with dataset, cap, amplifier, sampling rate, reference and paradigm. → All data are harmonised (same 18 channels, average reference, 0.5-30 Hz band-pass, resampled to 200 Hz, then UBM's own per-recording robust scaling). The cross-pair test and a **within-infant age gradient on one device** (ds005106, ages 5-12 months, probe trained only on pair B) are the device-free checks.
- Infant amplitude is several times adult amplitude. → Per-recording robust scaling removes overall scale. HAND uses relative band powers only.
- Alpha is the obvious twin. → Alpha-only HAND model, alpha-matched windows, synthetic alpha removal, natural eyes-closed vs eyes-open shift.
- Paradigm SSVEPs: adult RSVP is 10 Hz (inside alpha) and infant RSVP is 5 Hz (theta). → Pair A has a known spectral confound. Pair B (rest) doesn't, which is why both cross-pair directions must pass.
- Infant "rest" may be sleep. → Eyes-open only, with eyes-closed checked separately.
- Movement and EMG artefact is greater in infants. → Windows where more than 1% of samples hit UBM's ±20 clamp are dropped (both groups). Band-pass at 30 Hz removes most EMG. A HAND high-frequency feature (20-30 Hz relative power) is included so HAND can exploit it too.

## 2. Boring twins and how the design rules them out

| Twin | Why it would fake the result | Ruled out by |
|---|---|---|
| T1 **Reduced alpha** (psychedelics and infants both have low posterior alpha) | Any detector that reads "low alpha = infant" would call psychedelic EEG infant-like | K1 alpha-only HAND model must lose to UBM by ≥0.05 AUC cross-pair. K2 alpha-matched windows must keep AUC ≥0.75. K3 synthetic band-stop 7-13 Hz on adult windows must move adults less than 50% of the infant-adult gap. K4 natural eyes-closed → eyes-open shift is reported as the real-world alpha drop. |
| T2 **Device / site / paradigm** | Infant and adult data come from different rigs. A probe could learn "R-net cap = infant" | Harmonisation. Cross-pair transfer in both directions (the rigs in pair B have nothing to do with pair A's). K5: within-infant age gradient on a single device, scored by a probe that never saw that device |
| T3 **Amplitude** | Infant EEG is bigger | Per-recording robust scaling. HAND uses only relative powers |
| T4 **Sleep contamination of infant data** | If infants are asleep, "infant" = "sleepy" and the probe is a sleep detector | Eyes-open only for ds004577. ds005106 is awake by design. Exploratory: eyes-closed ds004577 scores reported separately |
| T5 **Artefact / movement** | Infants move more | Clamp-based window rejection. Band-pass 0.5-30. HAND includes high-frequency power |
| T6 (drug half, future) **Global spectral slowing / drowsiness on placebo** | A drug-vs-placebo difference could be arousal | Pre-registered for when data exist: alpha-matched within-subject comparison plus a HAND twin |

## 3. Hypotheses, models, thresholds

Models, all with the same probe (standardise, then L2 logistic regression with C=1, balanced class weights):
- **UBM**: `universal_brain` "small" EEG encoder, frozen. Mean over all tokens of each 8 s window gives a 384-d vector.
- **PERM**: the same encoder with every weight tensor's entries randomly permuted (seed 0). Same pooling.
- **HAND**: per window, averaged over channels: log relative power in delta 1-4, theta 4-8, alpha 8-13, beta 13-20, high 20-30 Hz. Also 1/f slope (2-30 Hz log-log fit), alpha peak frequency (6-13 Hz), Hjorth mobility and complexity, line length, plus occipital (O1/O2) relative alpha. 15 features.
- **ALPHA** (alpha-only HAND): global relative alpha, O1/O2 relative alpha, and alpha peak frequency. 3 features.

Windows: 8 s non-overlapping. At most 30 per recording, evenly spaced across the usable segment. Drop a window if more than 1% of its samples hit UBM's ±20 clamp. A subject needs at least 3 windows.

Subject score = mean probe P(infant) over that subject's windows.

- **H1 (gate, within pair):** leave-one-subject-out-equivalent (10-fold grouped by subject) UBM subject AUC ≥ 0.90 in each pair. Failing this stops interpretation of H2/H3.
- **H2 (axis transfers across site/device/paradigm):** probe trained on all of pair A and scored on pair B gives UBM subject AUC ≥ 0.80. Same for B→A. Both directions needed.
- **H2-PERM:** UBM beats PERM by ≥ 0.05 AUC (mean of both directions).
- **H2-HAND:** UBM beats HAND by ≥ 0.03 AUC (mean of both directions).
- **H3 (not just alpha):** K1: UBM beats ALPHA by ≥ 0.05 (mean of both directions). K2: alpha-matched cross-pair UBM AUC ≥ 0.75 (both directions). K3: F_syn < 0.50.
- **K5 (device-free age gradient):** a probe trained on pair B only, scored on ds005106 infants, gives Spearman ρ(score, age_months) < 0 with one-sided p < 0.05. Reported for UBM and HAND.
- **H4 (the actual #87 test, BLOCKED tonight):** with the probe trained on pooled infant-vs-adult (A+B), within-subject mean P(infant) is higher on drug than placebo. Wilcoxon signed-rank one-sided p < 0.05, median paired difference ≥ 0.05, and the same holds in alpha-matched windows. The ALPHA model's paired difference must be smaller than UBM's. The code path is built and dry-run on synthetic subjects.

Definitions:
- **Alpha matching (K2):** in the test pair, pool windows. Bin global relative alpha into 10 quantile bins. In each bin, keep an equal number of infant and adult windows (random subsample, seed 0). Recompute subject scores from surviving windows (subjects need ≥3) and AUC.
- **F_syn (K3):** apply a zero-phase 7-13 Hz band-stop (FIR, MNE defaults) to adult test-pair recordings before windowing, re-embed with the pair-trained probe from the other pair, then F = (mean adult score after − mean adult score before) / (mean infant score − mean adult score before). Pre-registered pass is F < 0.50. Computed for UBM, HAND and ALPHA in both directions. The headline is the mean of the UBM directions.
- **F_eo (K4):** the same fraction for ds004148 adults, eyes-closed → eyes-open, scored by the probe trained on pair A (pair B contains ds004148 eyes-open, so pair A is the clean probe). Reported, no threshold. It's the natural "how much does an alpha drop look infant" yardstick that a future psychedelic effect must beat.

## 4. Statistics

- **Shuffled-label null (200 reps):** for each direction, permute subject labels in the training pair (subject-level, so all of a subject's windows move together), refit, score the test pair, and compute AUC. p = (1 + #null ≥ observed)/(1 + 200).
- **Paired model comparisons** (UBM vs PERM/HAND/ALPHA): subject-level bootstrap of the test pair (2,000 reps, stratified by class). One-sided p = fraction of reps with ΔAUC ≤ 0. The margin thresholds above are judged on the point estimate.
- **Holm correction** (α = 0.05) over this family of 7 p-values: null A→B, null B→A, UBM>PERM, UBM>HAND, UBM>ALPHA, alpha-matched AUC>0.5 (via the shuffled null on matched windows: 200 reps, mean of directions), K5 age ρ<0.
- A hypothesis passes only if its point-estimate threshold is met **and** its Holm-adjusted p < 0.05.

## 5. Holdouts

Leave-subject-out within a pair (grouped 10-fold). Leave-pair-out across pairs, which is also leave-site, leave-device and leave-paradigm out. K5 is leave-device-out by construction.

## 6. Subject lists (fixed now)

- ds005106: all participants with `exclude == 0` (34).
- ds003825: the first 34 participants in id order with `exclude == 0`. Adult slice: 60-360 s of each file.
- ds004577: first session of each subject that has an `eyes_open` event and at least 24 s of `eyes_open` before file end. Eyes-closed exploratory: the same subjects, the first 240 s after `eyes_closed` onset.
- ds004148: sub-01 … sub-40, session 1, eyes-open and eyes-closed.

Common channels (from headers; Cz is missing in ds003825): Fp1 Fp2 F3 F4 F7 F8 Fz C3 C4 T7 T8 P3 P4 P7 P8 Pz O1 O2 (ds004577's T3/T4/T5/T6 renamed to T7/T8/P7/P8).

## 7. Predictions (written before any data)

| Quantity | Predicted |
|---|---|
| H1 UBM within-pair AUC | A 0.99, B 0.97 |
| H2 UBM cross-pair AUC | A→B 0.80, B→A 0.75 |
| PERM cross-pair | 0.70 |
| HAND cross-pair | 0.78 |
| ALPHA cross-pair | 0.65 |
| Alpha-matched UBM cross-pair | 0.72 |
| F_syn (UBM) | 0.25 |
| F_eo (UBM) | 0.15 |
| K5 ρ(score, age) | −0.25 |
| Overall | The axis exists but HAND ties UBM (round 1's fate). Readiness grade FRAGILE. #87 itself BLOCKED. |

## 8. Readiness grade for the infant axis (since H4 can't run)

- **READY**: H1, H2 (both directions), H2-PERM, K1, K2, K3 and K5 all pass. A round 3 drug test would be interpretable.
- **FRAGILE**: H1 and H2 pass but one or more of K1, K2, K3, K5 or H2-PERM fail. A drug result could be alpha or device.
- **BROKEN**: H1 or H2 fails. There's no transferable infant axis to apply.
H2-HAND is reported but not part of the grade: tying HAND doesn't make the axis unusable, it only makes UBM unnecessary for it.

Verdict word for #87 as a whole is **BLOCKED** unless psychedelic EEG/MEG data becomes reachable during the run.
