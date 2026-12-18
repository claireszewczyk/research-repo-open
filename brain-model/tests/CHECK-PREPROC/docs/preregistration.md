# CHECK preprocessing: pre-registration

Written 2026-12-16 (about 16:25 UTC), before any synthetic, A/B or leak result was computed. The SHA-256 of this file is in `docs/00_hashes.txt`.

What had already happened when I wrote this, so nothing is hidden:
- I read the processor source and dumped its config (`logs/proc_config.txt`).
- I wrote a switchable copy (`code/proc_lib.py`) and checked it against the official processor on random noise (`results/verify_equivalence.json`): max abs difference 0.001 on unit-scale data, which is float16 rounding. That check uses no real data and no labels.
- The past runs' own results are known to me (orca W2 #4: UBM 0.606, PERM7 0.552, HAND 0.638; battery #30: HUST ρ UBM 0.957, PERM best 0.965, HAND 0.984; Aalborg ρ UBM −0.475). These are re-analyses of data already analysed, so a "before data" pre-registration isn't possible. What I can fix in advance is the variants, metrics, thresholds and predictions.
- Downloads of the DCLDE clips, the HUST zip and the Aalborg RPT files were running while I wrote this. No windows had been embedded and no probe had been fit.

## 0. What the processor actually does (from the source, `universal_brain/processor.py` and `neuralset/extractors/neuro.py`, universal-brain 0.1.1)

`load_processor("small", device="eeg")` builds a neuralset `EegExtractor` with:
`picks=["eeg"]`, `notch_filter=[50, 60]`, `filter=(0.1, 75)` FIR, `frequency=200`, `scaler="RobustScaler"`, `store_dtype="float16"`, `clamp=20`, `baseline=None`, `reference=None`, `channel_order="per_recording"`, plus a `ChannelPositions` extractor (MNI coordinates of the MNE `standard_1020` montage positions, 3-D).

Order, applied to the **whole recording** handed to the processor (an mne Raw is first saved to a temporary .fif):
1. pick EEG channels;
2. notch at 50, 60 Hz and every harmonic below min(Nyquist, 301 Hz) whose stop band fits under Nyquist (`raw.notch_filter`, zero-phase FIR, filter_length "auto", MNE default notch width f/200). At 200 Hz input that means 50 and 60 Hz only. At 1000 Hz input it is 50, 60, 100, 120, 150, 180, 200, 240, 250, 300 Hz;
3. band-pass FIR 0.1–75 Hz (`raw.filter`, MNE defaults: zero-phase, hamming, transition 0.1 Hz at the low edge, so the high-pass FIR is 33 s long; 18.75 Hz at the high edge). The low-pass is dropped if 75 Hz ≥ Nyquist. If the recording is shorter than the 33-s FIR it **raises** ("on_filter_too_long=raise");
4. resample to 200 Hz only if the input rate isn't 200 Hz (MNE FFT resample);
5. `sklearn.preprocessing.RobustScaler` **fit on the whole recording**, per channel: subtract the channel median, divide by its 25–75% IQR. **It is not per window.**
6. store as float16;
7. cut each requested window (start, duration);
8. clamp to ±20.

Positions are the same for every window of a recording. No re-referencing, no baseline, no bad-channel handling.

Consequences for the past harnesses:
- **Concatenation harness** (orca W2 #4, reef R3-1): windows are put in a label-blind random order (seed 7), concatenated 300 at a time into one Raw, processed and cut back. Each window's scaling therefore depends on the 299 windows it was batched with, and the 33-s high-pass and 3.3-s notch filters mix in signal from its neighbours. Reef also robust-scaled each window by median/MAD before concatenation.
- **Isolated harness** (battery #30): each window is mirror-padded by 16 s on each side (40 s total), processed alone and the centre cut out. Scaling is then effectively per window (over the padded recording).

## 1. Questions

- Q1 (damage): which steps remove information about a known signal parameter, on each route past runs used?
- Q2 (real A/B): does switching a step off change UBM's score, or any pre-registered UBM-vs-PERM/HAND comparison, on two past datasets with their original splits?
- Q3 (leaks): does any step create or strengthen site, recorder or sample-rate fingerprints?
- Q4 (recipe): what input recipe should future non-brain tests use?

## 2. Processor variants (one step changed at a time from the default)

| id | change |
|---|---|
| V0 | default (official processor through the run's own harness) |
| V1 | no notch |
| V2 | no 0.1 Hz high-pass (the 75 Hz low-pass stays) |
| V3 | scaling per window (median/IQR of each window, after cutting) instead of per recording |
| V4 | fixed scaling: one median and IQR per channel computed on the whole dataset's processor input, applied to every window (keeps absolute amplitude) |
| V5 | no clamp |
| V6 | minimal: V1 + V2 + V4 + V5 together (only the 75 Hz low-pass, resample and float16 stay) |
| H-iso / H-cat | harness swap: isolated (mirror pad) vs concatenated chunk of 300 (synthetic and battery only; orca windows are 2 s, so isolated needs the 16-s pad) |

V3 equals V0 for the isolated harness up to the padding, so for the battery V3 is "scale on the 8-s window only, not the padded 40 s".

The encoder always gets 200 Hz input with the official channel positions, so every variant is something the encoder can accept.

## 3. Part A, synthetic damage audit

Signals with a known continuous parameter θ. N = 400 per family and route, θ uniform on the stated range, random phase, random gain log-uniform in [0.5, 2] (except where θ is the gain), white noise at −20 dB of the signal RMS unless stated. Seed fixed (2026).

Routes and families:
- **R1 native 200 Hz, 8-s window, 1 channel (Cz).** F1 linear chirp, θ = sweep rate 0.5–5 Hz/s from 2 Hz; F2 AM tone (10 Hz carrier), θ = modulation rate 0.05–2 Hz; F3 FM tone (20 Hz carrier, 1 Hz modulation), θ = deviation 0.5–8 Hz; F5 spike train, θ = Poisson rate 0.2–5 /s; F6 step response, θ = time constant 0.1–5 s (step at a random time 1–3 s); F7 1/f noise with embedded 8-Hz rhythm, θ = rhythm amplitude ratio 0.05–1 of the noise RMS; F8 1/f noise, θ = absolute gain, log-uniform 0.1–10 (amplitude-scaled route).
- **R2 band envelopes (orca front end: 16 log bands 250–7,800 Hz, 200 frames/s, clip median removed, 2-s window, 16 channels).** Audio at 16 kHz. E1 tone burst, θ = frequency 1–7 kHz; E2 AM tone at 2 kHz, θ = AM rate 2–40 Hz; E3 FM sweep from 1 kHz, θ = sweep rate 0.5–3 octaves/s; E4 burst duration 0.1–1.8 s.
- **R3 ×100 slow-down (audio at 20 kHz read as 200 Hz, 8-s window = 80 ms of audio, 1 channel).** S1 tone bursts, θ = frequency 4.5–6.5 kHz (lands on 45–65 Hz, straddling the 50 and 60 Hz notches); S2 tone, θ = frequency 0.5–9 kHz (5–90 Hz); S3 click train, θ = click rate 50–500 /s (0.5–5 Hz after slowing). Route variant: ×200 slow-down (the 5–6 kHz tones land on 25–30 Hz).
- **R4 time-warp.** 1/f noise with a rhythm at θ = 2–30 Hz, at warp factors ×1/3 (slowed), ×1 and ×3 (sped up: 6–90 Hz). The rhythm frequency is decoded.
- **R5 battery-like slow curves, isolated harness.** 64-point monotone curves v(q) = a + b·q + c·tanh((q − θ)/w), spline-upsampled to 8 s like the battery run. C1 θ = knee position 0.2–0.8; C2 θ = absolute level a (0–1, gain fixed): the amplitude-scaled route.

Measures, per family × route × variant:
- **D_in**: decodability of θ from the processor input; **D_proc**: from the processed window; **D_UBM**, **D_PERM**: from token mean+SD features of the real and seed-7 scrambled encoder.
- Generic decoder for D_in and D_proc (the same for both): per channel log Welch PSD (nperseg 256, 0–100 Hz, 33 coarse bins) + mean, SD, skew, kurtosis, linear slope, 5 quantiles, lag-1 and lag-10 autocorrelation; envelope route averages PSD over channels and keeps per-channel mean/SD. Ridge (alphas 10^−3…10^4, inner CV) with 5-fold CV. Metric: Spearman ρ between out-of-fold prediction and θ. 95% CI from 1,000 bootstrap resamples of the out-of-fold pairs.
- Retention = D_proc / D_in.

Harness for Part A: R1, R3, R4 use the concatenation harness (like orca/reef) for V0–V6 and the isolated harness as H-iso; R2 uses concatenation; R5 uses the isolated harness (like the battery run) and H-cat as the swap.

Thresholds (descriptive, no Holm; Part A has no real labels):
- "Damaged by the default processor" if retention < 0.80 **and** the CI of D_in − D_proc excludes 0.
- "A step is responsible" if switching that step off restores ≥ 50% of the lost ρ.

## 4. Part B, real-data A/B (original splits, original metrics)

**B1, orca W2 #4 (DCLDE).** Rebuild the 9,128 band-envelope windows with the run's own `build_features.py` (same seeds). Embed under V0–V6 for UBM, and V0 and V6 for PERM7. HAND is recomputed by the same code. Primary metric: site-stratified pairwise AUC under leave-one-provider-out with inner C selection, exactly as `analysis.py lopo`. Same 18 cells. Bootstrap over sites (2,000).
**B2, battery #30 (HUST → Aalborg).** Rebuild the V(q) windows with the run's own `build_windows.py`; main band only. Embed with the isolated harness under V0–V6 and H-cat for UBM, and V0 and V6 for PERM0–2. HAND, LIN-RAW and DUR come from the run's code and don't depend on the processor, except HAND's 9 spectral columns, which use the V0-processed window as in the run. Metrics: within-HUST Spearman ρ (by-cell 5-fold, GroupRidgeCV) and Aalborg cross-lab ρ. Token-mean features (384-d) as in that run.

Reef R3-1 isn't rerun: its audio needs about 30 shards of several GB and site labels by country. Its harness is the same as orca's, so B1 stands in for it, and reef is covered by Part A (R2) and the leak checks.

Confirmatory tests (family B, Holm over 18): for each variant V1–V6, the change in UBM's primary metric relative to V0: orca primary AUC (6 tests), HUST within ρ (6), Aalborg cross ρ (6). Two-sided cluster-bootstrap p (sites for orca, cells for HUST, cell × 6-checkup blocks for Aalborg, as in the original runs).

Secondary: re-evaluate each run's pre-registered comparisons (orca H1 UBM − PERM7, H2 UBM − HAND, H3 UBM+HAND − HAND; battery H1–H4) under the best variant and under V6, and report whether any verdict-relevant comparison changes sign or crosses its decision threshold.

Threshold for "preprocessing cost real signal": some variant raises UBM by ≥ 0.03 AUC (orca) or ≥ 0.03 ρ (HUST within) or ≥ 0.20 ρ (Aalborg cross) with Holm p < 0.05, **and** under that variant a pre-registered comparison against PERM or HAND changes outcome. If UBM improves but PERM improves just as much, or HAND still wins, the answer is "it cost a little, but it didn't change any conclusion".

## 5. Part C, leak checks

- **C1 orca site fingerprint (K3 of W2 #4):** within TKW clips only, 5-fold GroupKFold over days, multinomial logistic regression (StandardScaler → PCA 64 → C = 1), balanced accuracy and macro AUC for site. Computed from: the processor input (generic features of the envelope windows), the processed windows under V0–V6 (generic features), and UBM under V0–V6.
- **C2 orca sample-rate residue (K7):** within sites that mix original sample rates, same representations, AUC as in the run.
- **C3 synthetic recorders:** two virtual recorders whose clips share the same θ distribution but differ in one nuisance at a time: (a) gain ×2, (b) DC offset, (c) 50 Hz vs 60 Hz mains hum, (d) noise floor −30 dB vs −20 dB, (e) a 0.05 Hz drift. Recorder AUC (5-fold logistic) from input, processed windows and UBM, under V0–V6 and both harnesses. A concatenation chunk is either mixed (random order, as in the runs) or recorder-pure (as if each recording was processed as its own file).

Confirmatory tests (family C, Holm over 12): for C1, UBM site balanced accuracy under V1–V6 minus V0 (6 tests); for C2, UBM sample-rate AUC under V1–V6 minus V0, pooled over mixed-rate sites (6 tests). Bootstrap over day-groups, two-sided.

Threshold for "a step creates a leak": switching the step off lowers UBM's site or rate decodability by ≥ 0.05 (Holm p < 0.05), **or** in C3 the processed/UBM recorder AUC exceeds the input's by ≥ 0.05.

## 6. Predicted numbers (written before any result)

Part A (retention = D_proc/D_in under V0):
- R1: chirp, FM, spike rate, 1/f rhythm amplitude retained ≥ 0.95. AM 0.05–2 Hz retained ≥ 0.9. Step τ retained 0.85, damaged mostly by the 0.1 Hz high-pass for τ > 2 s.
- R1 F8 absolute gain: concatenation harness retains ~0.9 (scaling is per 300-window chunk, so relative gain inside a chunk survives); isolated harness retains ~0 (ρ < 0.2). V4 restores it fully.
- R2 envelopes: tone frequency, sweep rate and burst duration retained ≥ 0.95; AM rate 2–40 Hz retained ~0.85, with a hole near 50/60 Hz not reached (max 40 Hz), so ≥ 0.9.
- R3 ×100: S1 (4.5–6.5 kHz) retained 0.85: global ρ survives because the notch is narrow (±0.25 Hz ≈ ±25 Hz of audio), with local holes at 5.0 and 6.0 kHz. S2 (0.5–9 kHz) retained 0.75: everything above 7.5 kHz (75 Hz) is lost. ×200 slow-down fixes S1.
- R4 time-warp ×3 (6–90 Hz): retained 0.7 (above 75 Hz gone); ×1/3 (0.7–10 Hz): ≥ 0.95.
- R5 battery: knee position retained ≥ 0.9; absolute level a retained ~0 under V0 (robust scaling removes it) and ~1 under V4.
- D_UBM below D_proc for most families (predicted 0.1–0.3 lower), D_PERM close to D_UBM.

Part B:
- Orca primary UBM: V0 0.60 (reproduces 0.606 ± 0.01); V1 0.60; V2 0.60; V3 0.59; V4 0.61; V5 0.60; V6 0.61. No variant moves UBM by ≥ 0.03. HAND (0.638) still beats every UBM variant. UBM − PERM7 stays positive.
- HUST within ρ: V0 0.957; V2 0.96; V4 0.975; V6 0.975. PERM moves in parallel, HAND (0.984) still ahead.
- Aalborg cross ρ: unstable under every variant (any value from −0.6 to +0.6), still far below HAND 0.94 and DUR 0.98.
- Predicted overall answer: **the setup was fine for the comparisons we made; preprocessing cost amplitude information on the isolated harness and above-75-Hz content on the slow-down route, but it did not flip any verdict.**

Part C:
- C1 site decoding from UBM roughly unchanged across variants (±0.03); input features already decode site.
- C2 sample-rate AUC from UBM unchanged (±0.03): the leak comes from the audio front end (band levels near Nyquist of low-rate files), not from the processor.
- C3: gain leaks through the concatenation harness when chunks are recorder-pure and the decoder sees amplitude; per-recording scaling **removes** gain differences between recordings processed as separate files. DC offset never leaks (median removal). 50 vs 60 Hz hum is decodable from the input; after the notch it falls to near chance in processed windows (≤ 0.6). Drift is removed by the high-pass. No step creates a leak that the input didn't have.

## 7. Recipe output

The verdict will give one recommended input recipe for future non-brain tests (harness, scaling, notch, route limits), chosen by the rules above, not by which variant made UBM look best.

## 8. What is not done

No null refits for every variant (cost). A 200-rep shuffled-label null is run only for any variant that triggers the section 4 threshold. Reef is not rerun (section 4).
