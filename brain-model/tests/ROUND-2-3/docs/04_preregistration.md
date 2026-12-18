# Pre-registration, round 2: does a human-only brain model recognise mouse sleep?

**Written 2026-12-15, before any primary data file was downloaded.** This file's SHA-256 is recorded in `docs/04_preregistration.sha256` and committed to git before `code/run_all.sh` downloads any recording.

**What I have looked at so far:**
- the OpenNeuro dataset descriptions, READMEs, participants/labs/channel tables, one BrainVision header (rat), JSON sidecars and the MSSV conversion code
- 4 rows of one mouse label file (`sub-001` events: onset 0–12 s, stage code 2), seen while checking the file format
- no EEG samples from any dataset
- model runs only on random noise, to time the encoder (about 200 two-channel windows per second on 4 CPUs)

## Hypothesis (#38 in `02_hypotheses.md`)

A linear probe trained **only on human sleep** (frozen UBM-small tokens, human expert labels) scores **mouse** sleep stages zero-shot, with no mouse data in training. It does this better than (a) the same architecture with scrambled weights (PERM), (b) nine handcrafted features (HAND) trained on the same humans, and (c) one delta-power feature (DELTA). It must also survive the boring twins listed below.

## Data

| Role | Dataset | Use |
|---|---|---|
| Training (human) | **ds006695**, UCSD forehead patch sleep, CC0/OpenNeuro, all subjects present | Channel `FP1-AFz` only. 500 Hz resampled to **128 Hz** (to match mouse bandwidth) before the UBM processor. 30-s visual hypnogram (`EEG.VisualHypnogram`): 1→Wake, 4 and 5→NREM, 2→REM. N1 (3) and unknown (0) are dropped. Windows are 8 s at offsets 0, 8 and 16 s inside each scored epoch. Up to 300 windows per class per subject (seed 0). |
| Primary test (mouse) | **ds006366**, MSSV, 92 mice, 5 labs, 148 runs, CC0 | Channel `EEG1`, native 128 Hz. The 8-s window covers epochs 2k and 2k+1, both the same stage. Epochs 2k−1 and 2k+2 must also share that stage (transition guard). Up to 200 windows per class per mouse, pooled over runs (seed 0). |
| Second site, species and device (rat) | **ds006269**, Syngap1 rats, 32-ch NeuroNexus + OpenEphys, 1 kHz | sub-01 to sub-12, ses-01 only. `EEG1` resampled to 128 Hz. Ch33 is the accelerometer: motion index = 1-s SD of Ch33 high-passed at 0.5 Hz. "Immobile second" = below that rat's 20th percentile. **Sleep-likely** = 8-s windows fully inside immobile bouts ≥ 60 s, starting ≥ 20 s after bout onset. **Quiet-wake-likely** = windows fully inside immobile bouts lasting 10–30 s. Both classes are immobile. Up to 300 per class per rat. If Ch33 has no motion structure (constant, or < 1% of seconds differ from the median), P6 is declared not runnable and logged. |
| Danger check (no brain) | **ds004784**, phantom head, sub-001, 6 conditions | Channel named `Fp1` if present, otherwise the first EEG channel. Resampled to 128 Hz. Non-overlapping 8-s windows, up to 300 per condition. |

**All signals** are declared as one EEG channel at position **Fp1** (`standard_1020`). They go through the official `universal_brain.load_processor("small", device="eeg")` with no other cleaning.

**Mouse stage key, decoded from labels only.** The three most frequent codes are taken as W/NREM/REM. The rarest of the three is REM. Of the other two, NREM is the code that most often immediately precedes a REM epoch. The run **stops** unless REM is <20% of epochs and NREM precedes ≥80% of REM entries, pooled over mice. Other codes (artifact or unknown) are dropped.

## Models and features

- **UBM**: UBM-small frozen, mean over tokens. Decisions use this model. UBM-tiny is run as a descriptive extra.
- **PERM**: UBM-small with every parameter tensor's entries permuted, seeds 0, 1, 2. Comparisons use the **best** seed on each test.
- **HAND**: the 9 handcrafted features from round 1 (`hand_features`: 5 log relative band powers, log variance, line length, skew, kurtosis), on the same preprocessed windows.
- **DELTA**: one feature, the log relative 0.5–4 Hz power (HAND column 0).

**Probe.** StandardScaler + multinomial LogisticRegression (`class_weight="balanced"`). C is chosen from {1e-3 … 100} by GroupKFold(5) over human subjects, scored by macro one-vs-rest AUC. The probe is fit once on all human windows, then applied unchanged to mice, rats and the phantom. It never sees a mouse or rat label.

## Metrics

Scores are log-probability differences from the 3-class probe:
- NREM vs W: s = log P(NREM) − log P(W)
- REM vs NREM: s = log P(REM) − log P(NREM)
- REM-as-wake: s = log P(W) − log P(NREM), comparing mouse REM (positive) with mouse NREM
- Rat: s = log(P(NREM)+P(REM)) − log P(W)

**Primary metric: mean per-animal AUC.** Each animal contributes one AUC, computed only if it has ≥ 10 windows of each class. This removes differences between animals and recordings.

## Tests

**S1 (sanity check, gates interpretation).** Held-out-human macro AUC (GroupKFold 5 over subjects) for UBM. It must be ≥ 0.80, or the whole run is labelled uninterpretable.

**Family A (confirmatory, Holm over 6, α = 0.05):**

| ID | Test | p from |
|---|---|---|
| P1 | Mouse NREM vs W, UBM > chance | Shuffled-label null: human labels permuted within subject, refit at the chosen C, mice scored, 200 reps; p = (1+#null ≥ obs)/201 |
| P2 | P1 task, UBM > best PERM | Cluster bootstrap over mice, 2,000 resamples, one-sided p = share of Δ ≤ 0 (floored at 1/2000) |
| P3 | P1 task, UBM > HAND | Same bootstrap |
| P4 | Mouse REM vs NREM, UBM > chance | Shuffled-label null as in P1 |
| P5 | P4 task, UBM > HAND | Bootstrap |
| P6 | **Rat** sleep-likely vs quiet-wake-likely (both immobile), UBM > chance | Shuffled-label null as in P1 |

**Family B (kill tests with p-values, Holm over 7):**

| ID | Kills reason (premortem rank) | Test |
|---|---|---|
| K1 | 1 | P1 task, UBM > DELTA (bootstrap) |
| K2a | 2 | Mouse NREM vs **quiet wake** (wake windows in the lowest EMG-RMS third of that mouse's wake windows), UBM > 0.5 (bootstrap over mice, p = share of mean AUC ≤ 0.5) |
| K2b | 2 | K2a task, UBM > HAND (bootstrap) |
| K3a | 1 | P1 task: UBM on real data > UBM on **phase-randomised surrogates** of the same preprocessed windows (bootstrap) |
| K3b | 1 | Same as K3a for the P4 task |
| K8 | 1, 2 | P6 task (rat), UBM > HAND (bootstrap over rats) |
| K9 | 4 | REM-as-wake: mouse REM scored more wake-like than NREM, AUC > 0.5 (bootstrap). **I predict yes.** |

**Descriptive (no p-value, reported in full):**
- K4: time-reversed windows (P1 and P4 AUC change)
- K5: position swap Fp1→Oz for mice (AUC change)
- K6: each of the 5 labs separately for P1, P3 and P4
- K10: phantom calls per condition, with a **danger flag** if mean P(NREM)+P(REM) > 0.5 in the brain-only condition
- K11: playback-speed sweep (mouse declared at 128·k Hz for k ∈ {0.5, 2, 3}, window labels kept pure over the real time covered) for UBM and HAND
- UBM-tiny for P1 and P4
- Calibration: the share of mouse windows called each stage

## Verdict rule (fixed now)

- **DISCOVERY** requires all of: S1 passes; P1, P2, P3 and P6 are significant after Holm; P1 UBM ≥ 0.80; K1, K2a and K2b are significant after Holm; and in K6, UBM > 0.5 and UBM ≥ HAND in ≥ 4 of 5 labs.
- **WEAK** (transfers, but nothing beyond simple features): P1 and P2 are significant, but any of P3, K1 or K2b fails.
- **NULL**: P1 is not significant, or P1 UBM < 0.65.
- Danger flags are reported whatever the verdict.

## My predictions (written before data)

| Quantity | UBM | best PERM | HAND | DELTA |
|---|---|---|---|---|
| S1 human macro AUC | 0.90 | 0.80 | 0.88 | — |
| P1 mouse NREM vs W | 0.85 | 0.72 | 0.87 | 0.84 |
| P4 mouse REM vs NREM | 0.78 | 0.65 | 0.80 | — |
| K2 NREM vs quiet wake | 0.80 | — | 0.82 | — |
| P6 rat sleep-likely vs quiet-wake-likely | 0.60 | — | 0.62 | — |
| K9 REM-as-wake | 0.80 (yes) | — | 0.80 | — |

Other predictions:
- **K3 surrogate drop:** < 0.02 (the model reads spectra)
- **K5 position swap:** |Δ| < 0.03
- **K11 time-warp:** best k is 1 or 2
- **Phantom danger flag:** a coin flip
- **Predicted verdict: WEAK.** The transfer works, but handcrafted features match it.

## Compute and rules

- CPU only, 4 cores, **$0 GPU**.
- Public, consented or ethically approved, de-identified data only. Human data are used only to train a sleep-stage probe. No claims about any individual, no diagnosis, no re-identification. Animal genotype isn't analysed.
- Weights are CC BY-NC 4.0, used for non-commercial research with attribution (Banville et al. 2026).
- Deviations, if any, go in `docs/06_results.md` under "Deviations", with the reason, and are committed before the affected numbers are computed where possible.
