# Results: W3 mouse sleep across labs, trained on mice

**Headline: KILLED (my call; the pre-registered mechanical rule says WEAK, failing only on the drop-best-lab test).** Held out by lab, UBM+HAND beats HAND by a huge +0.261 kappa. But the whole gain comes from one lab, where the pre-registered HAND's raw amplitude features collapse (kappa 0.03), and UBM, which cannot see amplitude, papers over the hole. Against a level-free HAND (the same features, z-scored per recording), adding UBM **lowers** cross-lab kappa by 0.128. With a tuned gradient-boosted HAND it lowers it by 0.056. Within a lab, UBM does add a few hundredths (+0.020 to +0.031, and +0.062 without EMG), matching the CHECK scorecard. That gain does not survive moving to a new lab. This is boring twin T3 (lab gain calibration / site fingerprint).

- Pre-registration: `docs/preregistration.md`, SHA-256 `f422bcef…1100` (`docs/00_hashes.txt`), hashed before any model was scored on labels.
- Deviations: `docs/deviations.md` (8 entries; 5 and 7 were made after results were seen and are exploratory only).
- Data: 54,334 windows from 92 mice in 5 labs (10/17/32/27/6 mice). Classes W/NREM/REM = 24589/26294/3451. Transition-adjacent windows: 3524. Rats: 16 of 24 usable.
- Compute: CPU only, $0 GPU. Raw numbers are in `results/results.json`, `results/results_per_mouse.json`, `results/exploratory*.json` and `results/summary.md`.

## 1. Pre-registered primary family (leave-one-lab-out, per-mouse kappa, paired bootstrap over 92 mice)

| Test | Diff | 95% CI | one-sided p | Holm p |
|---|---|---|---|---|
| P1 UBM+HAND − HAND | **+0.261** | +0.195 to +0.336 | 0.0005 | 0.0015 |
| P2 UBM+HAND − PERM+HAND | +0.247 | +0.184 to +0.320 | 0.0005 | 0.0015 |
| P3 rats: UBM+HANDz − HANDz (AUC) | +0.025 (−0.006 to +0.061), p=0.072, n=16 rats | | | 0.0715 |

Mean per-mouse kappa (leave-one-lab-out, logistic regression unless marked):

| Feature set | kappa | macro-F1 | REM F1 |
|---|---|---|---|
| HAND (pre-registered: raw + per-recording z) | 0.485 | 0.585 | 0.42 |
| **HANDz** (level-free; pre-registered secondary) | **0.728** | 0.772 | 0.60 |
| GBM: HAND (tuned-classifier robustness) | 0.697 | 0.746 | 0.56 |
| UBM (EEG only) | 0.503 | 0.543 | 0.28 |
| PERM | 0.512 | 0.580 | 0.25 |
| UBM+HAND | 0.746 | 0.790 | 0.64 |
| PERM+HAND | 0.499 | 0.609 | |
| UBM+HANDz | 0.600 | 0.693 | 0.55 |
| GBM: UBM+HAND | 0.641 | 0.712 | |
| SPEC+HAND | 0.502 | 0.610 | |
| UBM+SPEC+HAND | 0.634 | 0.726 | |
| UBM 2-channel (EEG+EMG, per-channel readout) | 0.595 | 0.678 | |
| UBM2ch+HAND | 0.558 | 0.666 | |
| HANDeeg (no EMG) | 0.458 | 0.560 | |
| UBM+HANDeeg | 0.486 | 0.588 | |

Reported alongside (paired over mice, kappa):
- UBM − HAND: +0.018 (−0.019 to +0.057)
- UBM − PERM: −0.009 (−0.049 to +0.027)
- **UBM+HANDz − HANDz: −0.128 (−0.174 to −0.087)**
- **GBM: UBM+HAND − GBM: HAND: −0.056 (−0.080 to −0.032)**
- UBM+HANDeeg − HANDeeg: +0.028 (+0.007 to +0.050)
- UBM2ch+HAND − HAND: +0.073 (+0.030 to +0.121)
- UBM+SPEC+HAND − SPEC+HAND: +0.132 (+0.087 to +0.185)
- PERM+HAND − HAND: +0.014 (+0.003 to +0.024)

## 2. Kill tests (pre-registered)

**K1 Position sweep.** UBM@pos+HAND − HAND is positive with CI > 0 at all 8 positions: Fp1 +0.162, Fz +0.244, Cz +0.261, Pz +0.107, Oz +0.149, C3 +0.155, T7 +0.114, O1 +0.158. It "passes" the pre-registered rule. But the gain itself swings by 0.15 across made-up positions (0.59 to 0.75 kappa). That is five times the whole within-site effect, and is itself a sign the number is driven by fragile cross-lab calibration, not robust information. UBM alone hardly moves with position (0.49 to 0.51).

**K2 Site.** Per-lab gain (UBM+HAND − HAND):

| lab_1 | lab_2 | lab_3 | lab_4 | lab_5 |
|---|---|---|---|---|
| −0.057 | +0.029 | **+0.730** | +0.025 | +0.010 |

4/5 labs are positive, but dropping lab_3 leaves +0.011 (−0.010 to +0.029, p=0.13, 60 mice). That is the one pre-registered STRONG/WEAK condition that fails, and it makes the mechanical verdict WEAK. The HAND per-lab kappa shows why. Linear HAND scores 0.886, 0.542, **0.032**, 0.771 and 0.782 on labs 1-5, so it collapses only on lab_3, the lab with the quietest recordings. HANDz scores 0.73 on lab_3. 5-way lab decoding (balanced accuracy, chance 0.20): HAND 0.861, HANDeeg 0.880, **UBM 0.807**, PERM 0.397. UBM's features recognise the lab almost as well as amplitude features do, and far better than its scrambled twin.

**K3 PERM.** P2 passes (PERM+HAND only +0.014 over HAND).

**K4 REM-only or transitions-only.** No. The UBM+HAND − HAND gain is everywhere: W F1 +0.295, NREM F1 +0.103, REM F1 +0.216, W/NREM-only kappa +0.266, stable-window accuracy +0.169, transition-window accuracy +0.058, all with CIs above 0. Against HANDz, UBM lowers every one of them (W F1 −0.112, NREM −0.070, REM −0.055, transitions −0.040, stable −0.085).

**K5 Shuffled-label null (200 reps).** Passes. Under the matched 15k-subsample protocol, the observed gain is +0.251. The null mean is −0.007 (SD 0.040, max +0.084), p = 1/201 = 0.005. This only shows the gain is not chance. It cannot tell a calibration artefact from information.

**K6 Fine-spectrum twin.** SPEC+HAND (0.502) < UBM+HAND (0.746), and UBM adds to SPEC+HAND (+0.132). These pass, and are driven by the same HAND level problem (SPEC also carries raw level).

## 3. Exploratory (not pre-registered; written after seeing the numbers above)

Fixed C = 0.1, per-mouse kappa, paired bootstrap over 92 mice (`results/exploratory.json`, `results/exploratory_eeg_only.json`).

| Comparison | Within lab (GroupKFold over mice inside each lab) | Leave-one-lab-out |
|---|---|---|
| UBM+HAND − HAND | +0.020 (+0.008, +0.032) | +0.180 (+0.128, +0.238) |
| UBM+HANDz − HANDz | +0.031 (+0.009, +0.052) | **−0.132 (−0.177, −0.090)** |
| UBMz+HANDz − HANDz (UBM also z-scored per recording) | +0.024 (+0.013, +0.034) | **−0.016 (−0.031, −0.003)** |
| UBMz+HANDz − PERMz+HANDz | **+0.035 (+0.026, +0.043)** | −0.013 (−0.026, −0.002) |
| UBM+HAND − HANDz | +0.027 (+0.004, +0.049) | +0.015 (−0.014, +0.042) |
| EEG only: UBMz+HANDeegz − HANDeegz | **+0.062 (+0.046, +0.080)** | +0.003 (−0.014, +0.020) |
| EEG only: UBMz+HANDeegz − PERMz+HANDeegz | +0.064 (+0.050, +0.080) | +0.007 (−0.009, +0.023) |
| Lowest-HANDz-third of mice: UBMz+HANDz − HANDz | | −0.014 (−0.054, +0.018) |

Kappa levels: within lab, HAND 0.807, HANDz 0.799, UBM+HANDz 0.830, UBMz+HANDz 0.823. Leave-one-lab-out, HANDz 0.731, UBMz+HANDz 0.715.

**Reading.** UBM carries real sleep information that simple features miss. Within a lab it adds +0.02 to +0.03 with EMG and +0.06 without, and beats its scrambled twin, consistent with the CHECK scorecard (+0.013 to +0.041) and round 3 (+0.01 to +0.03). That information is entangled with lab identity. Once whole labs are held out and HAND is made level-free, UBM adds nothing (EEG-only) or slightly hurts (with EMG). The headline +0.26 is HAND failing, not UBM succeeding.

## 4. Second dataset (rats, mouse-trained, level-free EEG HAND)

16 of 24 rats are usable (round 2's rule; rats 01-12 reproduced round 2's 6). Mean per-rat AUC for sleep-likely vs quiet-wake-likely windows: HANDz 0.640, UBM+HANDz 0.664, PERM+HANDz 0.653, UBM alone 0.643. P3 UBM+HANDz − HANDz = +0.025 (−0.006 to +0.061), one-sided p = 0.072 (Holm 0.072), not significant. UBM+HANDz − PERM+HANDz = +0.011 (−0.019 to +0.042). Directionally positive but underpowered, and within what a scrambled network gives. Labels are a movement proxy, not expert stages.

## 5. Prediction scorecard

| | Predicted | Actual |
|---|---|---|
| HAND kappa | 0.80 | 0.485 (raw-level HAND broke across labs). HANDz 0.728 |
| UBM+HAND gain | +0.010 | +0.261 (artefact) |
| PERM+HAND | 0.803 | 0.499 |
| UBM alone | 0.70 | 0.503 |
| UBM+HANDeeg − HANDeeg | +0.03 | +0.028 ✓ |
| Lab decoding UBM / HAND / PERM | 0.55 / 0.75 / 0.45 | 0.81 / 0.86 / 0.40 |
| Gain concentrated in REM | yes | no (everywhere, because it is a calibration effect) |
| Rats diff | 0.00 | +0.025 (n.s.) |
| Verdict | WEAK | KILLED |

I badly overestimated how well a linear expert HAND transfers across labs with raw amplitude in it, and underestimated how strongly UBM's features encode the lab.

## 6. Weird things, ranked by danger (most likely to be silently wrong first)
1. **P1's +0.261 is an artefact.** Raw-level HAND fails on lab_3 (kappa 0.03), and UBM's scale-free features fill the hole. Level-free HAND plus UBM is −0.128. Anyone quoting P1 alone reports a false discovery.
2. **UBM encodes the lab** (0.81 balanced accuracy, vs 0.40 for PERM). This is why UBM helps within a lab and hurts across labs.
3. **The cross-lab gain swings 0.15 with the made-up position**, while UBM alone barely moves (0.49-0.51). Position matters through its interaction with the lab calibration.
4. **HAND's choice of features changes the conclusion's sign** (+0.26 with raw level, −0.13 without). Every future "UBM adds to HAND" test across sites must report a level-free HAND and a non-linear HAND.
5. **The stage key is decoded, and the rat labels are a proxy**: see the README.
6. **Two forced restarts**, resumed from saved per-mouse results with identical lab-decoding numbers (deviations 6 and 8).
