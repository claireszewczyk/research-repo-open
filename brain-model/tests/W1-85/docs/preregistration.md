# Pre-registration: idea #85, propofol REM-like hysteresis in UBM space

Round 2 parallel session, written 2026-12-16 (UTC) **before any primary (ds004541) or second-dataset (ds005620) signal file was downloaded**. At the time of hashing, only S3 listings, README, `dataset_description.json`, `participants.tsv`, `*_events.tsv`, `*_eeg.json` and `*_channels.tsv` metadata had been read for these two datasets, plus the probe-training set ds005207, which was downloading and is not primary data. The SHA-256 of this file is in `preregistration.md.sha256`. Anything changed after hashing goes in `deviations.md`.

## 0. What two hostile reviewers would insist on, folded in

**Skeptic of foundation-model transfer claims.** "A probe trained on sleep and pointed at anesthesia will output *something*. Induction and emergence obviously differ in many ways: drug level, time on drug, opioids, airway handling, movement. So almost any linear readout of any embedding will separate the two. 'REM-like' has to beat readouts that mean nothing, and it has to beat handcrafted spectra and scrambled weights. Otherwise it's just 'the EEG differs', which everyone already knows." Folded in as follows. (i) A shuffled-label null with 200 reps: each rep retrains the probe on stage labels permuted within each subject and recomputes the induction-vs-emergence statistic. The real effect must clear its 95th percentile. (ii) HAND and PERM go through the identical pipeline and must be beaten. (iii) The sleep probe never sees an anesthesia label. (iv) A domain-sanity check: awake baseline must read as Wake and maintenance as N2/N3. If it doesn't, the probe isn't reading these recordings as sleep-like states at all.

**Artifact-hunting signal engineer.** "Slow roving eye movements at sedation onset are textbook. Frontal F3/F4 under a mastoid reference pick them up, and a sleep probe calls them REM. At emergence, patients cough, grimace and move, so EMG makes the up-side look like wake. Per-recording robust scaling can differ between a down-crop and an up-crop. The flags in channels.tsv are erratic, so channel picks need a fixed rule." Folded in as follows. (i) EOG regression, using a frontal-pole proxy in ds004541 (no EOG channel) and true VEOG/HEOG in ds005620. (ii) A posterior-only probe (C3, C4, O1, O2) retrained from scratch. (iii) An unconscious-sides-only comparison plus EMG-window exclusion. (iv) Separate re-scaling of crops. (v) A fixed, pre-declared channel-selection rule.

## 1. Hypotheses

- **H1 (primary, hysteresis).** In ds004541, a frozen-UBM human sleep probe gives a higher REM score in the ±180 s window around loss of responsiveness (LOC) than in the ±180 s window around return of responsiveness (ROC). Measured by the per-subject AUC_DU (P(score_D > score_U)), averaged over subjects.
- **H1b (it really is a REM-like excursion on the way down).** The REM score in D is higher than in the pre-drug awake baseline B (AUC_DB > 0.5).
- **H2 (second dataset, partial replication).** In ds005620, the REM score is higher in propofol sedation rest (task-sed, acq-rest, runs 1-3) than in awake eyes-closed rest (AUC_SA > 0.5). ds005620 has **no** continuous induction/emergence, so it cannot test hysteresis (see §3). H2 tests only whether a REM-like reading under propofol survives true VEOG/HEOG regression, in a second lab on a second amplifier.

Holm correction at family-wise α = 0.05 over the three UBM tests {H1, H1b, H2}.

## 2. Data

| Role | Dataset | Use |
|---|---|---|
| Probe training | ds005207 Surrey PSG (20 nights, 128 Hz, F3/F4/C3/C4/O1/O2 referenced to contralateral mastoid, documented key: 1 W, 2 REM, 3 N1, 4 N2, 5 N3) | Probe training only; leave-subject-out validity gate |
| Primary | ds004541 (propofol, endoscopy patients, 58-ch, 1000 Hz, continuous, `loc`/`roc`/`start` markers) | H1, H1b, kill tests |
| Second | ds005620 (Oslo, propofol sedation, 65-ch EEG + VEOG/HEOG, 5 kHz, 5-min blocks) | H2, K1c, descriptive time-on-drug |

**Swaps and exclusions, all decided before any signal download.**
- **Probe training set: ds006695 → ds005207.** The forehead patch is maximally eye-contaminated (the boring twin itself), and its channels don't exist on a scalp cap. ds005207 has scalp positions matching the anesthesia caps, plus EOG.
- **Second dataset: ds005620 kept.** An S3 scan of 2,583 OpenNeuro dataset names found no other public human propofol EEG set (the only others are fMRI or animal). ds005620 is therefore the closest public alternative, and it runs as a partial replication. Hysteresis is not testable there.
- **ds004541 sub-11 excluded.** ses-01 and ses-02 are byte-identical (same ETag), and neither has `loc`/`roc` markers. That leaves 7 subjects: 02, 03, 04, 07, 08, 09, 10.
- **ds005620 sub-1037 excluded** (participants.tsv `excluded=True`). All other subjects with an awake-EC file and ≥1 sed-rest run are used.

## 3. Pipeline (identical for UBM, PERM, HAND)

1. **Channels.** Six targets: F3, F4, C3, C4, O1, O2.
   - ds005207: the PSG derivations as given.
   - ds005620: the same names, re-referenced to mean(TP9, TP10).
   - ds004541: per target, the first *usable* channel in this list:
     - F3: F3, F1, F5, FC3, AF3
     - F4: F4, F2, F6, FC4, AF4
     - C3: C3, C1, C5, CP3, FC3
     - C4: C4, C2, C6, CP4, FC4
     - O1: O1, PO3, PO7, P3, P5
     - O2: O2, PO4, PO8, P4, P6

     No channel is used twice. A channel is *usable* if channels.tsv says `good`, or if it passes QC in the pre-drug baseline (robust SD of 0.5-45 Hz signal between 2 and 150 µV, flat fraction < 1 %). If no candidate is usable, the first candidate is used and the recording is flagged. Reference: mean(M1, M2) if both are usable, else the usable one, else mean of the usable ones among TP7/TP8, else the average of all usable channels.
2. **Resampling.** Resample to 200 Hz with MNE, then use the UBM processor unchanged (0.1-75 Hz FIR, 50/60 Hz notch, per-recording RobustScaler, clamp ±20, 200 Hz). Its output `x` is the input to all three feature sets.
3. **Windows.** 8 s long.
   - ds005207: three per 30-s epoch, at offsets 3, 11 and 19 s, for stages 1-5 only.
   - Anesthesia sets: 4-s step.
4. **Feature sets.**
   - **UBM**: `load_encoder("small", device="eeg")`, frozen, mean over all output tokens (384-d).
   - **PERM**: the same architecture, with every parameter tensor's entries randomly permuted (seed 85), pooled the same way.
   - **HAND**: per channel, 16 features computed on the same `x`: log band power in 0.5-4, 4-8, 8-12, 12-16, 16-30 and 30-45 Hz; the same six as relative power; SEF95; Hjorth mobility and complexity; log line length. 96-d in total.
5. **Probe.** StandardScaler + multinomial logistic regression (C = 1, class_weight balanced, 5 classes W/N1/N2/N3/REM), trained on ds005207 windows subsampled to ≤ 400 per class per subject (seed 85). REM score s = logit P(REM).
6. **Validity gate S1.** 5-fold GroupKFold by subject on ds005207. REM-vs-rest AUC from P(REM). The gate is UBM ≥ 0.80.
7. **Windows of interest (ds004541, seconds from recording start).**
   - B = [start − 180, start] (pre-drug)
   - D = [LOC − 180, LOC + 180]
   - U = [ROC − 180, ROC + 180]
   - Maintenance M = [LOC + 180, ROC − 180]

   Windows are clipped to the recording. A window belongs to a segment if its centre lies inside it.
8. **Statistics.**
   - Per subject: AUC = Mann-Whitney AUC.
   - Group: mean AUC, tested against 0.5 by an exact sign-flip permutation of (AUC − 0.5). That is 2^7 = 128 sign patterns for ds004541 (minimum one-sided p = 0.0078) and 100,000 Monte-Carlo flips for ds005620. One-sided in the predicted direction. Wilcoxon signed-rank is also reported.
9. **Shuffled-label null.** 200 reps. Each rep permutes stage labels within each ds005207 subject, retrains the probe, and recomputes mean AUC_DU on ds004541. This runs for UBM, PERM and HAND.

## 4. Pass criteria and thresholds

- **H1 passes** if all three hold: UBM mean AUC_DU ≥ 0.60, Holm-adjusted p < 0.05, and it lies above the 95th percentile of UBM's own shuffled-label null.
- **H1b passes** if UBM mean AUC_DB ≥ 0.60 and Holm p < 0.05.
- **H2 passes** if UBM mean AUC_SA ≥ 0.55 and Holm p < 0.05.

## 5. Kill tests (one per premortem cause where buildable; see premortem.md)

| ID | Tests | Pass rule |
|---|---|---|
| K1 | EOG twin: OLS regression of the frontal-pole EOG proxy out of each target channel. The proxy is the mean of usable Fp1/Fpz/Fp2, else AF3/AF4, on the same reference, fitted over the whole recording. | UBM AUC_DU ≥ 0.60 and p < 0.05 |
| K1b | EOG twin: posterior-only input (C3, C4, O1, O2). The probe is retrained on ds005207 with the same four channels. | as K1 |
| K1c | EOG twin, second dataset: VEOG and HEOG regressed out in ds005620 | H2 keeps ≥ 50 % of (AUC_SA − 0.5) and p < 0.05 |
| K2 | Depth/concentration twin (no concentration is logged in ds004541). Within subject, windows from the descending phase [start, LOC + 180] and the ascending phase [ROC − 600, ROC + 180] are binned into deciles of SEF95 (median over the 6 channels, smoothed over 5 windows). Δ_matched = count-weighted mean over bins with ≥ 3 windows per phase of (mean s_down − mean s_up) / SD(s). | mean Δ_matched > 0 and sign-flip p < 0.05 |
| K2b | Time-on-drug, ds005620, descriptive only: sed run 1 vs runs 2-3 | reported, no pass rule |
| K3 | Specificity: UBM vs HAND and UBM vs PERM on AUC_DU, paired sign-flip | UBM − HAND ≥ 0.05 and p < 0.05; the same vs PERM |
| K4 | Domain sanity (UBM) | median over subjects of the fraction of B windows with argmax = W is ≥ 0.5, and the same for M windows with argmax ∈ {N2, N3} |
| K5 | One subject drives it | every drop-one-subject mean AUC_DU > 0.5, and ≥ 5 of 7 subjects have AUC_DU > 0.5 |
| K6 | Emergence movement/EMG twin: (a) unconscious sides only, [LOC, LOC + 180] vs [ROC − 180, ROC]; (b) H1 with windows dropped where 30-45 Hz log power (mean over channels) exceeds the subject's 95th percentile in B | both AUC ≥ 0.60 and p < 0.05 |
| K7 | Per-recording scaling | D-crop [LOC − 600, LOC + 600] and U-crop [ROC − 600, ROC + 600] processed as separate recordings (separate scalers); AUC_DU ≥ 0.60 |

## 6. Verdict rules (fixed now)

- **BLOCKED**: S1 fails, or fewer than 5 usable primary subjects.
- **NULL**: H1 fails.
- **WEAK**: H1 passes, but at least one of H1b, H2, K1, K1b, K2, K3, K4, K5, K6, K7 fails.
- **STRONG**: H1 passes, and all of H1b, H2, K1, K1b, K2, K3, K4, K5, K6 and K7 pass.

## 7. Predicted numbers (written before data)

| Quantity | UBM | HAND | PERM |
|---|---|---|---|
| S1 REM-vs-rest AUC (LOSO) | 0.88 | 0.86 | 0.78 |
| H1 mean AUC_DU | 0.62 | 0.63 | 0.57 |
| Shuffled-null 95th percentile of mean AUC_DU | ≈ 0.78 (random readouts separate D from U easily) | | |
| K1 after EOG regression | 0.56 | | |
| H2 mean AUC_SA | 0.60 | | |

**Predicted verdict:** NULL 55 %, WEAK 30 %, BLOCKED 10 %, STRONG 5 %. I expect a REM-ish bump around induction, driven mostly by slow eye movements and alpha/theta changes that HAND also sees, and not enough to clear the shuffled-label null.

## 8. Ethics and scope

Public, de-identified, consented data only (CC0 or CC-BY). No re-identification, no diagnosis, no claims about dreams or anyone's private experience. REM-like is a probe output, not a statement about mental content. UBM weights are CC BY-NC 4.0, and this is non-commercial research. CPU only.
