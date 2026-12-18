# W6 BCI calibration with few trials: pre-registration

Wave 6, new direction 1 (label starvation, different paradigms and labs). Written and hashed before any model is fitted on real data.

**Question.** With only k = 2, 5, 10 (and 20) labelled trials per class from a new person, does frozen UBM (alone, or added to standard features) beat the standard BCI calibration pipelines?

## 0. What the reviewers insist on, folded in

**Skeptical foundation-model reviewer**
- Compare against strong BCI baselines: CSP, filter-bank CSP, Riemannian tangent space, MDM, xDAWN+Riemann and windowed-means sLDA. Give HAND the same label-free per-subject normalisation as UBM (HANDz = Riemannian re-centring for covariance pipelines, per-subject z-scoring for feature pipelines).
- Choose the UBM arm on held-out selection data (odd-numbered ds004362 subjects), freeze it, and confirm on different subjects, a different lab and a different paradigm.
- Run PERM for every UBM arm under identical preprocessing.
- Hold out within subject by time (early runs or inquiries for training, later ones for testing), never by random windows.
- Run a shuffled-label null, Holm-correct, and pre-state the predictions.

**Artifact-hunting signal engineer**
- Eye and muscle artefacts can carry L/R and target information. Run a kill montage with frontal and temporal channels removed, re-embedded from scratch so that UBM cross-channel attention can't smuggle frontal information in.
- In ds007221, the HEO/VEO/EMG channels alone form a boring-twin classifier.
- Token alignment. UBM's 0.5-s patches are coarse for ERPs, so document exactly which tokens are read out and give PERM the same windows.
- Per-recording scaling. The processor runs on each run file separately.
- Trial timing. Use the dataset authors' 0–4 s MI epoch, read out 0.5–4.0 s, and use the same interval for HAND covariances.

## 1. Data (reachability and labels checked before hashing; code/preflight.py)

| role | dataset | lab / gear | subjects | trials per subject | split (early → late) |
|---|---|---|---|---|---|
| MI-1 (selection + confirm) | OpenNeuro ds004362 (EEGMMIDB), CC0 | BCI2000, 64 ch, 160 Hz | 109 listed; odd ids = selection, even ids = confirmation | runs 4, 8, 12: imagined left (T1) / right (T2) fist, about 22–23 per class | pool = runs 4 and 8 (about 15 per class); test = run 12 (about 7 per class). k ∈ {2, 5, 10} (k = 20 is impossible) |
| MI-2 (second lab) | OpenNeuro ds007221 "graz" group (Cross-Environment Multi-Paradigm MI), CC0 | Brain Products, 69 ch, 1000 Hz, China | 14 | 12 runs × 10 L + 10 R = 120 per class | pool = runs 1–6, test = runs 7–12. k ∈ {2, 5, 10, 20} |
| ERP (paradigm) | OpenNeuro ds006593 (cBCI Matrix, Northeastern), CC0 | DSI-24 dry, 19 ch, 300 Hz | 21 | 100 inquiries × 10 flashes: 90 targets, 910 non-targets | pool = inquiries 1–50, test = 51–100. k = number of target-containing inquiries (each brings its 9 non-targets): k ∈ {2, 5, 10, 20} |

Licences: all three are CC0 per dataset_description.json. No Hugging Face mirror is used. ds004362 is the same data as the dronefreak EEGMMI mirror, so it is used once only.

Excluded candidates: BCI IV-2a (9 subjects, CC BY-ND), ds007221 "ssmvepmi" (same lab as graz), ds003190 (8 channels), ds008858 (403).

**Montage, fixed and identical for HAND and UBM.**
- MI (25 ch): Fp1 Fp2 F7 F3 Fz F4 F8 FC3 FCz FC4 T7 C5 C3 C1 Cz C2 C4 C6 T8 CP3 CPz CP4 P3 Pz P4.
- ERP (19 ch): DSI-24 full set (T3/T4/T5/T6 renamed to T7/T8/P7/P8).
- Kill montages (frontal and temporal removed):
  - MI: FC3 FCz FC4 C5 C3 C1 Cz C2 C4 C6 CP3 CPz CP4 P3 Pz P4.
  - ERP: C3 Cz C4 P3 Pz P4 O1 O2.

## 2. Features

**UBM** (code/build.py)
- The processor (200 Hz, notch, 0.1 Hz HP, robust scaling) runs per run file (= recording).
- 8-s windows; token map: 0.5-s patches, 16 time tokens, channel-major.
- MI: one window per trial, starting 2 s before the cue. Readout tokens are the 7 tokens spanning cue + 0.5 to 4.0 s (indices 5–11; clipped if the window had to shift at a file edge).
- ERP: one window per inquiry starting 2.0 s before its first flash, at two shifts (0 and 0.25 s). Each flash is read from the shift where its onset falls closest to a token boundary (error ≤ 0.125 s). Its 2 tokens span onset to onset + 1 s.
- Readouts (each for small and base, real and PERM; PERM = weights permuted within each tensor, seed 7):
  - **tm**: mean over all channels and readout tokens (D).
  - **ch**: per-channel mean over readout tokens for 7 fixed channels (MI: FC3 FC4 C3 Cz C4 CP3 CP4; ERP: Fz Cz Pz P3 P4 O1 O2), 7D.
  - **tt**: per-time-token channel mean, concatenated (MI 7D, ERP 2D).
- **z** variants (UBMz): z-score per subject from all of that subject's task trials (MI: all L/R trials of all runs; ERP: every flash), ignoring labels.
- The 12 UBM arms are {small, base} × {tm, ch, tt} × {raw, z}, each with its PERM twin.
- Probe: L2 logistic regression (C = 1, liblinear dual, class_weight balanced). No tuning; inner CV is impossible at k = 2.

**HAND** (BCI-standard)
- MI covariances (Ledoit-Wolf) on 0.5–4.0 s, from continuous band-passed runs. Bands 4–8 … 36–40 (9 FB bands) and 8–30.
  - csp: CSP (6 filters, log-var, 8–30) + shrinkage LDA.
  - fbcsp: CSP 4 filters × 9 bands + shrinkage LDA.
  - ts: tangent space (Riemann) + LR.
  - mdm: MDM (Riemann).
  - HANDz (csp z, fbcsp z, ts z, mdm z): covariances re-centred per subject by the Riemannian mean of all that subject's trials (label-free).
- ERP epochs: 0–0.8 s, 0.5–20 Hz, 100 Hz.
  - xdts: xDAWN covariances (4 filters, lwf) + tangent space + LR.
  - wm: 10 × 80-ms window means × 19 ch + shrinkage LDA.
  - HANDz: features z-scored per subject over all epochs (label-free).
- LDA priors are 0.5/0.5 and LR is class-balanced, so balanced accuracy is the natural metric.

**UBM + HAND (combo)**: [z-scored selected UBM readout] ⊕ [label-free HANDz block], LR.
- MI HAND block: tangent vector at identity of the re-centred 8–30 covariance (325 dims).
- ERP HAND block: WM features z-scored.
- PERM twin = the same block with PERM UBM.

## 3. Protocol
- Within subject, k-shot. 30 random draws per k (seeded, identical draws across arms). Test on the subject's later trials. Metric: balanced accuracy (BA).
- Per subject, the primary score is BA averaged over draws and over k ∈ {2, 5, 10}.
- **Arm selection (frozen before confirmation):** the UBM arm with the highest mean primary score over odd-numbered ds004362 subjects. Confirmation uses even-numbered ds004362 subjects, all ds007221 graz subjects and all ds006593 subjects. If the selected readout is tm/ch/tt, the same readout family with the ERP definition is used for ds006593. Size and z-variant carry over unchanged. Combo uses the selected arm's size and readout.
- **Best HAND at each k:** the HAND arm (8 MI or 4 ERP) with the highest dataset-mean BA at that k, on the confirmation subjects. This is an oracle choice and deliberately favours HAND.

## 4. Hypotheses and primary test
- **H1 (contrast A):** selected UBM arm − best HAND at each k ≥ +0.03 BA (primary score).
- **H2 (contrast B):** combo − best HAND at each k ≥ +0.03 BA.
- **Test.** Per-subject gain g_s = mean over k ∈ {2, 5, 10} of [BA_arm(s, k) − BA_bestHAND(k)(s, k)]. One-sided subject-level sign-flip permutation (10,000 flips) for mean(g) > 0. Holm over 6 tests (3 datasets × 2 contrasts) at α = 0.05.
- **A dataset passes a contrast if** mean(g) ≥ +0.03 AND Holm-adjusted p < 0.05 AND the arm beats its PERM twin (mean > 0, sign-flip p < 0.05).
- **Shuffled-label null:** 200 reps. Training labels are permuted within each subject, 1 draw per rep per k, for the selected UBM arm, combo and every HAND arm. Report the null distribution of each arm's dataset-mean BA and of the gain (95th percentile). Each arm's observed BA must exceed its null 95th percentile.
- **Second-dataset test:** ds007221 (independent lab, same paradigm) and ds006593 (independent paradigm) are both confirmatory. ds004362-even counts as the third.

**Verdict rules**
- **STRONG:** contrast A or B passes on ≥ 2 of 3 datasets and every kill test survives.
- **WEAK:** passes on 1 dataset, or on ≥ 2 with one kill test borderline (gain under kill between 0.015 and 0.03).
- **KILLED:** a pass is explained by a kill test.
- **NULL:** otherwise.

## 5. Power (normal-approximation simulation; criterion mean ≥ 0.03 and one-sided p < 0.05/6)

| n | per-subject SD of gain | true gain 0.03 | 0.05 | 0.07 |
|---|---|---|---|---|
| 54 (ds004362 even) | 0.04 / 0.06 | 0.50 / 0.50 | 1.00 / 0.99 | 1.00 / 1.00 |
| 14 (ds007221) | 0.04 / 0.06 | 0.44 / 0.23 | 0.95 / 0.65 | 1.00 / 0.93 |
| 21 (ds006593) | 0.04 / 0.06 | 0.50 / 0.38 | 0.99 / 0.87 | 1.00 / 1.00 |

So a true gain of +0.05 would very likely be seen on ds004362 and ds006593, and probably on ds007221. A gain at exactly the +0.03 bar is a coin flip by construction.

## 6. Kill tests (on any dataset that passes)
1. **PERM:** arm − PERM twin ≤ 0 or p ≥ 0.05 → that pass is void.
2. **Eye/EMG:** re-run the selected UBM arm, combo and best HAND (channel subset) on the kill montage. Gain_kill < 0.015 → KILLED (0.015–0.03 → borderline). ds007221 also gets a HEO/VEO/EMG-only classifier as the boring twin: if it beats 0.60 BA at k = 20, report the across-subject correlation of the UBM gain with twin accuracy. r > 0.5 is treated as artefact-driven.
3. **Few subjects:** drop the 3 subjects with the largest gain. If the mean gain falls below 0.015, or fewer than 60% of subjects have g > 0 → KILLED.
4. **Drift:** the primary split is already early → late. Secondary: an interleaved random split at k = 10 for the selected arm, combo and best HAND. If the gain exists only under the random split (random ≥ 0.03 while early → late < 0.015), that is recorded as drift-dependent.

## 7. Secondary (reported, not in the verdict)
- k = 20 (ds007221, ds006593).
- AUC not computed (BA only).
- Every arm's full k-curve.
- Warm start: LR on z features. Training = all trials of the other subjects in the same dataset + the new subject's k trials; test = the new subject's late trials. k ∈ {0, 2, 5, 10, (20)}, 10 draws. Arms: HANDz block, selected UBMz, its PERMz, combo. Held out by subject.
- A tuned GBM is not used within subject (4–40 training samples make GBM meaningless; deviation from the wave template, declared here). It is run in warm start at k = 5, 3 draws (LightGBM, 200 trees, lr 0.05, 15 leaves) if time allows.

## 8. Predictions (written before any real fit)

| dataset | best HAND (mean over k = 2, 5, 10) | selected UBM | A | B | UBM − PERM |
|---|---|---|---|---|---|
| ds004362-even | 0.57 | 0.54 | −0.03 | −0.01 | +0.01 |
| ds007221 | 0.66 | 0.58 | −0.08 | −0.01 | +0.02 |
| ds006593 | 0.75 | 0.62 | −0.13 | −0.03 | +0.03 |

- Expected verdict: NULL.
- The selected arm will be a z-scored arm. "ch" is the likely readout for MI, since lateralisation needs channels.
- Warm start: UBMz may close part of the gap at k = 0 to 2, but HANDz with re-centring is the known strong transfer baseline. I expect a gap of ≤ 0.02 either way.

## 9. Procedure notes
- Per-subject caches (embeddings and HAND inputs) were started building before this file was hashed. That step involves no model fitting and no look at any label-dependent quantity; it is feature extraction only.
- Fresh process per subject; atomic writes.
- Any deviation goes in deviations.md before the affected results are looked at.
