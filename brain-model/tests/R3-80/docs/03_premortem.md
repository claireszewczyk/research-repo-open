# 03 · Boring twins and premortem

| Twin | How it could fake the result | How it is ruled out | Kill test |
|---|---|---|---|
| 1. TEP = big slow wave | any delta detector calls a large slow deflection "sleep" | HAND probe with delta power + peak-to-peak; amplitude-matched comparison of post windows vs rest windows of equal delta power | K1 (HAND ≥ UBM → WEAK), K4 (matched test fails → KILLED) |
| 2. Coil click / scalp sensation | auditory + somatosensory evoked potentials | ds008037 shoulder-control TMS vs premotor TMS | K2 (control ≥ active → KILLED) |
| 3. Muscle twitch | scalp EMG right after the pulse | 0-30 ms interpolated and excluded; 30-80 ms muscle gate (95th pct), sensitivity at 80th pct | reported |
| 4. Expectation / rhythm | pulses every ~5 s; anticipation changes pre windows | pre windows from the same run; effect by previous-IPI tercile; Spearman vs IPI | reported |
| 5. Only the first 300 ms | the TEP's shape, not a state | post300 window (+300..+2,300 ms) | K3 (→ WEAK, "TEP shape") |
| Probe doesn't work at 2 s | n/a | held-out-human N2-vs-W AUC ≥ 0.80 | K5 (→ STOP) |
| Doesn't generalise | lab/montage specific | second lab ds008037 | K6 (opposite sign → WEAK) |

**Premortem, the most likely ways this fails or misleads**
1. The probe reads "big slow signal after robust scaling" = N3. Robust scaling is per recording, so a TEP that is huge
   relative to the run's own background looks like a slow wave. Twin 1 and K4 target this.
2. Reference mismatch (PSG mastoid vs TMS linked TP9/TP10) shifts all TMS windows toward one class; the within-person
   post-minus-pre design cancels any constant shift.
3. TMS decay artefacts leaking past 30 ms. Muscle gate + ptp gate + post300 window.
4. ds008037 has no clean in-run baseline (IPI < 4.1 s). The rest baseline differs in recording, not only in state; P3
   (premotor vs control, both TMS runs) does not need a baseline.
