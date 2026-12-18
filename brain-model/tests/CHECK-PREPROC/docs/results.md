# CHECK preprocessing: results

Everything follows `docs/preregistration.md` (SHA-256 `fdb85aec…7d82`, in `docs/00_hashes.txt`). Deviations D1–D3 are in `docs/deviations.md`. Raw numbers are in `results/` (file map in the README).

## 1. What the processor does (correction to the brief)

The brief said `load_processor` "robust-scales each window". **It doesn't.** It fits sklearn's `RobustScaler` (median and 25–75% IQR, per channel) on the **whole recording** handed to it, then cuts windows. Full order: pick EEG → notch 50 and 60 Hz plus harmonics below Nyquist (zero-phase FIR, 3.3-s filter) → FIR band-pass 0.1–75 Hz (the high-pass is a 33-s filter; it raises an error if the recording is shorter) → resample to 200 Hz only if needed → RobustScaler over the recording → float16 → cut → clamp ±20. Channel positions are fixed MNI coordinates from `standard_1020`. No re-referencing, baseline or bad-channel handling.

So what "a window's scaling" means depended on each run's harness:
- **orca W2 #4 and reef R3-1** concatenated windows in a label-blind random order, 300 per recording. Each window was scaled by the median and IQR of 300 random neighbours, and the 33-s high-pass blended it with its neighbours.
- **battery #30** processed each window alone, mirror-padded to 40 s. Scaling was effectively per window.

A switchable copy of the processor (`code/proc_lib.py`) matches the official one to float16 rounding (max |Δ| 0.001 on unit-scale data; `results/verify_equivalence.json`). Reproduction: orca UBM 0.6056 (original 0.6057). Battery within-HUST ρ 0.956 (0.957). Battery cross-lab ρ moved (see §3.2), and the official-processor rerun (V0off) reproduces the original exactly (−0.475).

The clamp at ±20 **never fired** in either real dataset (fraction of clamped samples 0 to 9e−6). V5 = V0 everywhere.

## 2. Part A: synthetic damage audit (400 signals per set, Spearman ρ of a ridge decoder, 5-fold)

Retention = ρ(processed) / ρ(input), with the same model-free features on both sides. Full table: `results/synthetic/synth_damage.csv` (148 rows, with CIs).

| Route | Signal (θ) | input ρ | after V0 | UBM | PERM | Damaged? |
|---|---|---|---|---|---|---|
| native 200 Hz | chirp rate, AM rate 0.05–2 Hz, FM depth, 1/f + rhythm amplitude | 0.99–1.00 | 0.99–1.00 | 0.97–1.00 | 0.88–0.98 | no |
| native | spike rate | 0.90 | 0.89 | 0.90 | 0.44 | no |
| native | step time constant 0.1–5 s | 0.94 | 0.92 | 0.90 | 0.85 | no (V2/V6 no high-pass: 0.93–0.94) |
| native, **concatenated** | absolute gain | 1.00 | 0.99 | 0.96 | 0.91 | no, gain **survives** |
| native, **isolated** | absolute gain | 1.00 | **−0.06** | **−0.13** | −0.04 | **yes, erased** |
| native, concatenated, V3 per-window scaling | absolute gain | 1.00 | 0.37 | 0.44 | 0.15 | yes |
| band envelopes | tone freq, AM rate, sweep rate, burst duration | 0.99–1.00 | 0.98–1.00 | 0.96–1.00 | 0.43–0.96 | no |
| ×100 slow-down | tone 4.5–6.5 kHz (→ 45–65 Hz) | 1.00 | 0.99 | 0.99 | 0.93 | no globally, but see notch holes |
| ×100 slow-down | tone 0.5–9 kHz; click rate | 1.00; 0.90 | 1.00; 0.89 | 1.00; 0.88 | 0.92; 0.46 | no |
| time-warp ×1/3, ×1 | rhythm frequency | 0.94–0.96 | 0.94–0.96 | 0.95–0.98 | 0.76 | no |
| time-warp ×3 (6–90 Hz) | rhythm frequency | 0.99 | 0.96 | **0.86** | 0.29 | mild (above 75 Hz is gone; no notch: 0.97) |
| battery-style curve, isolated | knee position | 1.00 | 1.00 | 1.00 | 1.00 | no |
| battery-style curve, isolated | **absolute level** | 1.00 | **0.07** | −0.02 | −0.03 | **yes, erased** |

Which step is responsible for the two real losses:
- **Absolute gain** (isolated harness) is removed by the per-recording robust scaling, which in the isolated harness is per window.
- **Absolute level of a slow curve** is removed **twice**, by the 0.1 Hz high-pass and by robust scaling. Switching either one off alone restores nothing (V1–V4: −0.05 to −0.02). Only V6 (no high-pass + fixed scaling) restores it fully (1.00 for input, UBM and PERM).

**Notch holes on the ×100 route** (`results/synthetic/notch_hole_*.csv`): tones within ±20 Hz of 5.00 kHz and 6.00 kHz keep a median 0.2% and 0.1% of their power. Everything else keeps 100%. Global decoding barely notices (0.99 vs 1.00), because only about 2% of the range is notched. With no notch, or a ×200 slow-down, the holes go away.

Not damaged, contrary to two of my predictions: the ×100 0.5–9 kHz tone (the band never got close enough to 75 Hz in an 8-s window for ridge decoding to suffer) and the step response (0.98 retention, not 0.85).

## 3. Part B: real-data A/B (original splits, metrics and code)

### 3.1 Orca W2 #4: site-stratified pairwise AUC, leave-one-provider-out (18 cells, 9,128 clips)

| Variant | UBM | Δ vs V0 [95% CI] | Holm p | UBM − PERM7 | UBM − HAND (0.638) |
|---|---|---|---|---|---|
| V0 default | 0.606 | | | +0.053 (p 0.001) | −0.033 |
| V1 no notch | 0.609 | +0.004 [0.000, 0.006] | 0.38 | +0.057 | −0.029 |
| V2 no high-pass | 0.611 | +0.006 [−0.001, 0.013] | 0.97 | +0.059 | −0.027 |
| V3 per-window scaling | 0.586 | −0.020 [−0.041, −0.002] | 0.31 | +0.033 (p 0.057) | −0.053 (CI excludes 0) |
| V4 fixed scaling | 0.605 | −0.001 [−0.006, 0.004] | 1.00 | +0.052 | −0.034 |
| V5 no clamp | 0.606 | 0 | 1.00 | +0.053 | −0.033 |
| V6 minimal | **0.617** | +0.011 [0.004, 0.019] | 0.045 | +0.042 vs PERM7-V6 0.575 (p 0.027 one-sided) | −0.021 [−0.081, +0.037] |

UBM+HAND: V0 0.608, V6 0.614. Both are still below HAND alone (−0.030, −0.024). No variant moves UBM by the pre-registered 0.03. HAND beats UBM under every variant. The original verdict (KILLED; H2 null; UBM adds nothing to HAND) stands under every variant.

### 3.2 Battery #30: Spearman ρ, HUST within-lab (by-cell 5-fold) and Aalborg cross-lab

| Variant | UBM within | Δ [CI], Holm p | UBM cross | Δ [CI], Holm p | best PERM (same variant) within / cross | HAND within / cross |
|---|---|---|---|---|---|---|
| V0 (my copy) | 0.956 | | −0.436 | | 0.962 / 0.622 | 0.984 / 0.952 |
| V0off (official, = original run) | 0.957 | +0.001 | **−0.475** | −0.039 [−0.075, −0.008] | 0.965 / **0.657** | 0.984 / 0.939 |
| V1 | 0.956 | 0.000, 1.0 | −0.432 | +0.005, 1.0 | (V0 PERM) | |
| V2 | 0.956 | −0.001, 1.0 | −0.405 | +0.031, 1.0 | | |
| V3 | 0.956 | −0.001, 1.0 | −0.420 | +0.017, 1.0 | | |
| V4 fixed scaling | 0.962 | +0.006 [0.002, 0.008], 0.032 | **+0.514** | **+0.951 [0.459, 1.328], <0.001** | 0.972 / **0.582** (D3, exploratory) | |
| V5 | 0.956 | 0, 1.0 | −0.436 | 0, 1.0 | | |
| V6 minimal | **0.975** | +0.018 [0.012, 0.024], <0.001 | −0.704 | −0.267 [−0.504, −0.022], 0.38 | 0.972 / 0.626 | |
| H-cat (concatenated) | 0.952 | −0.005 (secondary) | −0.118 | +0.319 (secondary) | | |

LIN-RAW 0.950 / 0.597. DUR 0.870 / 0.980.

Reading:
- **Within lab**, V6 gains +0.018 and V4 +0.006 (both survive Holm). That's below the 0.03 threshold, PERM gains as much (0.972), and HAND (0.984) still wins. Pre-registered H1/H2 stay failed under every variant (V6 H1 UBM − best PERM +0.003, p 0.07).
- **Cross lab**, V4 crosses the pre-registered threshold (+0.95, Holm p < 0.001). But the second half of the rule fails: under V4, scrambled weights reach 0.50 / 0.58 / −0.51 (best 0.58 > UBM 0.51), and HAND 0.95 and DUR 0.98 are far ahead. Fixed scaling hands the probe the curve's absolute scale, and any network passes that through. It isn't UBM knowledge.
- **The cross-lab metric is unstable to a degree that makes it uninterpretable.** Float16-level differences between my copy and the official processor move PERM0 from 0.657 to 0.282 and UBM by 0.04. Across variants UBM ranges from −0.70 to +0.51. This confirms the original run's own warning (domain AUC 1.0, pure extrapolation).

### 3.3 Family B (Holm over 18)
Significant after Holm: HUST V4 (+0.006), HUST V6 (+0.018), Aalborg V4 (+0.951), orca V6 (+0.011, Holm p 0.045). Only Aalborg V4 crosses the size threshold, and it fails the "changes a comparison" condition. **No pre-registered UBM-vs-PERM or UBM-vs-HAND outcome changes in either dataset under any variant.** Per the pre-registered rule, no shuffled-label null refits were triggered.

## 4. Part C: leak checks

### 4.1 Orca site fingerprint (within transient clips, 9 sites, chance 0.111; balanced accuracy, day-grouped CV)

| Representation | V0 | V1 | V2 | V3 per-window | V4 | V6 |
|---|---|---|---|---|---|---|
| model-free features of the **input** | 0.655 | | | | | |
| model-free features of processed windows | 0.617 | 0.623 | 0.654 | **0.386** | 0.630 | 0.654 |
| UBM | 0.589 | 0.576 | 0.600 | **0.443** | 0.584 | 0.606 |
| PERM7 | 0.495 | | | | | 0.541 |
| HAND (raw audio) | 0.768 | | | | | |

UBM V3 − V0 = −0.146 [−0.198, −0.103], Holm p 0.012.

### 4.2 Orca sample-rate residue (K7; mean AUC over the 3 mixed-rate sites, 2 estimable as binary)

Input features 0.849. Processed V0 0.774, V2 0.845, V3 0.591. UBM V0 0.697, V1 0.701, V2 0.769, V3 **0.498**, V4 0.703, V6 0.777. PERM7 V0 0.714, V6 0.797. HAND 0.974.
UBM V3 − V0 = −0.199 [−0.289, −0.039], Holm p 0.044. Removing the high-pass (V2/V6) raises it by 0.07–0.08 (not significant).

### 4.3 Synthetic recorders (`results/synthetic/synth_leak.csv`, recorder AUC, 400 clips)

| Nuisance | input | UBM, concatenated in mixed random chunks (past runs' harness) | UBM, each recorder processed as its own recording | UBM, isolated windows | which step removes it |
|---|---|---|---|---|---|
| gain ×2 | 1.00 | **1.00** | 0.46 | 0.47 | per-recording scaling, only if recordings aren't mixed (or V3) |
| DC offset | 1.00 | **0.96** | 0.53 | 0.53 | same; the high-pass can't remove a step between adjacent windows |
| 50 vs 60 Hz hum | 1.00 | 0.47 | 0.47 | 0.46 | **the notch** (without it: 0.72) |
| noise floor −30 vs −20 dB | 1.00 | 0.94 | 0.92 | 0.92 | none (it's real signal) |
| 0.05 Hz drift | 0.98 | 0.91 | 1.00 | 0.95 | high-pass partly; no high-pass: 1.00 |

Family C (Holm over 12): two hits, both V3. Replacing per-recording scaling with per-window scaling cuts UBM's site decoding by 0.146 and its sample-rate decoding by 0.199. Read correctly, this says **the default scaling, inside the past runs' mixed-chunk harness, preserves level and scale differences between sites and recorders**. It doesn't create them (the input carries them already, 0.655 / 0.849), but it lets them through, while per-window scaling would have stripped most of them. No other step significantly changes a leak. The notch removes a mains-frequency fingerprint, and the high-pass slightly reduces drift and rate fingerprints.

## 5. Predicted vs actual

| | Predicted | Actual |
|---|---|---|
| Orca UBM across variants | 0.59–0.61, no variant ≥ 0.03 | 0.586–0.617, none ≥ 0.03 |
| HUST within V4 / V6 | 0.975 / 0.975 | 0.962 / 0.975 |
| Aalborg cross | unstable, −0.6 to +0.6 | −0.70 to +0.51 |
| Gain: concatenated / isolated | ~0.9 / < 0.2 | 0.99 / −0.06 |
| Level of battery curve, V0 / V4 | ~0 / ~1 | 0.07 / −0.03 (**wrong**: the high-pass also removes it; only V6 restores it) |
| ×100 4.5–6.5 kHz | 0.85 with holes | 0.99 with holes (holes confirmed, smaller global effect) |
| Time-warp ×3 | 0.7 | 0.96 (UBM 0.86) |
| DC offset never leaks | | **wrong**: it leaks through mixed-chunk concatenation (0.96) |
| Site and rate leaks unchanged across variants (±0.03) | | **wrong** for V3 (−0.15, −0.20) |
| Overall: setup fine, no verdict flipped | | confirmed |
