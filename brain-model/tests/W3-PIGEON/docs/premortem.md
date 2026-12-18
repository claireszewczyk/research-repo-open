# Premortem: #62 Pigeons asleep in the scanner

Written before any BOLD-vs-label analysis. Ranked by how likely each failure is.

## What two reviewers would insist on
**Skeptical reviewer of foundation-model claims:**
- "UBM separates sleep from wake" is worthless unless it **adds** to strong handcrafted features. In this setup it is BOLD, not EEG: three cubic-interpolated volumes per window are a smooth curve that any low-order statistic captures.
- They want the comparison UBM+HAND vs HAND with the unit of analysis being the pigeon, not the window.
- They want a scrambled-weight (PERM) control under identical preprocessing, and a shuffled-label null.
- They want the speed-up and window chosen **before** results, not tuned.
- They want an honest power statement. With 4 usable birds, any p-value is a coin flip.

**Artifact-hunting signal engineer:**
- In a pigeon scanner, wake means head and bill movement, eye-saturation-slice disturbance, faster and irregular breathing, and a just-played 90 dB sound.
- Every one of those moves BOLD globally: motion spikes, respiration-coupled signal, and the auditory BOLD response.
- So the engineer insists on HAND containing respiration rate and depth, framewise displacement, global signal, ALFF and regional variance.
- They also insist on four kill tests: (a) low-FD windows only, (b) a respiration-only model, (c) global-signal-regressed BOLD, and (d) a check that wake windows aren't simply post-stimulus windows.

Folded in: all of the above are in the pre-registration as HAND contents and kill tests K1-K5. In addition, a **binding power gate** decides BLOCKED before any BOLD is analysed against labels.

## Boring twins, and how each is ruled out

| Twin | Why it would separate NREM from eyes-open wake | How it is ruled out |
|---|---|---|
| T1 Respiration | Wake breathing is faster and irregular; respiration drives BOLD at 7 T | HAND includes respiration rate and depth. K2 is a respiration-only model, and UBM+HAND must beat HAND, which already contains it |
| T2 Head/bill motion | Wake = movement → BOLD spikes | HAND includes framewise displacement (FD). K1 refits on windows with FD below the session's 50th percentile |
| T3 Global signal / arousal | Arousal shifts global BOLD amplitude | HAND includes global signal amplitude. K3 reruns on global-signal-regressed BOLD |
| T4 Auditory-evoked BOLD | BEO often follows the 60-s sound (Rayleigh R up to 0.99 in some sessions) | K4 excludes windows that start within 20 s after a sound-schedule phase peak, estimated per session from all bout onsets mod 60 s. Only possible where the phase is estimable |
| T5 Spectral/variance summary | ALFF and regional variance differ by state | In HAND |
| T6 Model is a generic smoother | Any encoder of 3-volume curves separates states | PERM (UBM vs PERM reported) |
| T7 Pigeon identity | 4 birds contribute unequal wake | Within-pigeon AUC and leave-one-pigeon-out |

## Five most likely reasons this fails (ranked)

1. **Too little eyes-open wake to measure anything (very likely, about 90%).**
   - The census shows 31 BEO bouts in 4 pigeons at a 12-s span.
   - Kill test: the binding power gate (G1). If simulated power to detect +0.02 AUC is below 0.80, the verdict is BLOCKED and nothing else runs.
2. **Wake is a motion/respiration/sound artefact, and HAND gets it all.**
   - If it ran, UBM+HAND would tie HAND, as in about 20 past tests.
   - Kill tests: K1 (low FD), K2 (respiration-only), K3 (GSR), K4 (post-sound exclusion).
3. **Three interpolated volumes aren't a waveform.**
   - At any speed-up that fits a bout, a window holds 2-4 BOLD samples, so UBM sees a smooth spline. UBM can't add information that isn't in 3 numbers per channel.
   - Kill test: K5, the speed-up sweep S ∈ {4, 6, 8, 12} (8-24 s spans). If UBM's gain isn't stable across the sweep, it's noise.
4. **The labels don't line up with BOLD timing.**
   - The haemodynamic lag (assumed 4 s, one TR) misplaces short bouts, and one session's labels are a copy (sub-52 ses-01 = sub-712 ses-03).
   - Kill test: drop sub-52 entirely. Rerun the lag at 0 and 8 s as a sensitivity check.
5. **The zero-shot human probe (secondary) fails for a trivial reason.**
   - Human BOLD at TR ≈ 2 s through the same speed-up maps to a different "EEG" band than pigeon BOLD at TR 4 s. The probe would read the TR, not the state.
   - Kill test: match the effective sampling rate (human speed-up = pigeon speed-up × 2.1/4) and require PERM-probe < UBM-probe.

## Predicted outcome
- BLOCKED at the power gate. Expected power for +0.02 is about 0.1-0.4.
- If somehow run: HAND AUC about 0.85-0.90 (respiration and motion carry it), UBM+HAND − HAND ≈ 0.00 ± 0.03, and UBM ≈ PERM.
