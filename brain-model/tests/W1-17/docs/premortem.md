# Premortem: idea #17, finger-pulse PPG read as EEG predicts breathing rate

Written 2026-12-16, before any primary data was downloaded. Set-up: it's tomorrow morning and this failed. Below are the five most likely reasons, ranked by how likely I think each one is, each with the kill test built for it. All of them are pre-registered in `preregistration.md`.

## Step 1. What two hostile reviewers would insist on

**A skeptic of foundation-model transfer claims would insist on:**
- A strong, specialist baseline rather than a straw man. That means the classic PPG respiration features (RIIV, RIAV, RIFV and their fusion, Karlen et al. 2013; Charlton et al. 2016), fed through the *same* probe. A win over generic band powers proves nothing.
- Scrambled-weight controls (PERM) with the same architecture and input path. Without them, "the network" might be doing the work rather than "the pretraining".
- Subject-level holdout, plus a second dataset from a different lab, scanner, country and age group, used with **no retuning**.
- Shuffled-label nulls, Holm correction and numbers predicted in advance.

**An artifact-hunting signal engineer would insist on:**
- **Between-person vs within-person tracking.** A probe can get a decent MAE by guessing each person's typical rate from heart rate, age, sensor gain or vendor. So within-subject correlation has to be a primary test, and there has to be a heart-rate-only twin.
- **A rhythm-destroying surrogate.** Shuffle the beats so morphology and heart rate stay but the breathing rhythm goes. Any remaining "breathing rate" skill is leakage.
- **The reference is a belt, not ground truth.** The reference needs a quality gate and two independent estimates (counting and spectral) that have to agree.
- **Sampling-rate and polarity fingerprints.** Datasets differ in PPG sampling (496 Hz vs 40 Hz) and in sign convention. Resample everything to a common rate and fix polarity by a pre-set rule, the same for all methods.
- **Timescale.** At real speed an 8-s window holds about two breaths. The way PPG is mapped onto the model's clock has to be stated in advance, and the other mapping run as a check.

All of these are folded into the design below.

## Step 2. Boring twins and how the design rules each one out

| Boring twin | Why it would fake a result | How the design rules it out |
|---|---|---|
| **T1. Respiratory sinus arrhythmia (RIFV)**: breathing speeds and slows the heart, visible in beat intervals | Any model that sees beat timing gets breathing rate | HAND includes RIFV spectral and count features. UBM must beat HAND (P2, P3). K3 keeps only the beat timing, so RIFV is all that's left, and asks how much of UBM's skill survives |
| **T2. Respiratory amplitude and intensity modulation (RIAV, RIIV)**, visible in simple spectra | Low-frequency PPG spectrum or beat-amplitude spectrum carries breathing rate | HAND includes RIAV, RIIV and the raw PPG 0.1-0.75 Hz spectrum (24 bins each), plus the Karlen fusion estimate |
| **T3. Between-person confounds** (heart rate, age, sensor gain correlate with typical breathing rate) | Good pooled MAE with no breath tracking | P4 within-subject r. K1 HR-only twin. K2 beat-shuffle surrogate |
| **T4. Dataset or device fingerprint** | Cross-dataset numbers reflect calibration, not physiology | Common 40 Hz resampling, a fixed polarity rule, no retuning, per-site breakdown in D2, and D2 within-dataset CV as a secondary |
| **T5. Architecture alone** (random conv features on a periodic signal) | A random net plus a ridge probe can read periodicity | PERM, 3 seeds, best seed used (P1, P6) |

## Step 3. Premortem, ranked

1. **HAND ties or beats UBM.** This is the most likely outcome. Breathing rate from PPG is a solved-ish problem with specialist features, and round 1 died on a HAND tie. *Kill test:* P2 and P3 compare against a deliberately strong HAND. UBM only "wins" if it beats it.
2. **UBM's skill is between-person guessing, not breath tracking.** The probe learns each person's typical rate from heart rate or amplitude. *Kill tests:* P4 (within-subject r), K1 (HR-only twin within 0.2 bpm of UBM = flag), K2 (beat-shuffle surrogate: if the frozen probe keeps at least 50% of its within-subject r, it isn't reading breathing).
3. **The reference is too noisy.** Scanner belts pick up sighs, irregular breathing and motion. Everyone hits the same noise floor and the differences vanish. *Kill test:* K5 re-runs the main comparisons on a strict-quality subset (count and spectral reference agree within 1.5 bpm). If the method ordering flips there, it gets flagged.
4. **Wrong timescale.** At real time an 8-s window shows about two breaths, and 4x compression puts the heartbeat at about 5 Hz, which the model may treat as "theta". *Kill test:* K4 runs the other mapping (X1: real time, four consecutive 8-s windows concatenated) next to the primary (X4: 32 s compressed into one 8-s window). If the conclusions differ, both get reported and the primary isn't swapped.
5. **Cross-dataset domain shift sinks everyone.** D2 differs in sampling, vendor, sites and older adults. *Kill test:* P3 compares UBM with HAND under the same shift. D2 within-dataset CV (secondary) separates "no information" from "no transfer". Results are also reported per site.

Also guarded against, though not in the top five: a code bug or leakage. Before real data, a synthetic dry run with known breathing rates must show that HAND recovers the planted rate (MAE < 1.5 bpm), and that the beat-shuffle surrogate destroys within-subject r for HAND.
