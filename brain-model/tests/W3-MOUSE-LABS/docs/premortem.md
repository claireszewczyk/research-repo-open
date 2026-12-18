# Premortem, panel and boring twins

## 1. What two hard reviewers insist on (and how it is folded in)

**A sceptical reviewer of foundation-model claims** would say:
- "Beats HAND" is the wrong bar. Ask whether it *adds to* a strong expert HAND, held out by lab, and report UBM alone too. → The primary is UBM+HAND vs HAND, with leave-one-lab-out.
- A random network of the same shape also adds features. → PERM (weights permuted within each tensor, seed 7) + HAND must lose to UBM + HAND (P2, inside the Holm family).
- A richer handcrafted set might close the gap. → A SPEC+HAND twin (45 one-hertz log-power bins plus HAND), and a tuned-GBM HAND.
- One hyperparameter chosen on the test lab is enough to fake +0.02. → C is chosen per fold on training labs only (inner GroupKFold over mice).
- Report the effect per animal with a CI, not per window. → Per-mouse kappa, paired bootstrap over mice, plus per-lab gains.

**An artefact-hunting signal engineer** would say:
- The electrode position is made up, and round 2 showed it can swing zero-shot results from 0.17 to 0.86. → Fix the position before hashing (Cz) and sweep all 8 round-3 positions as a kill test.
- Labs differ in amplifier gain (EEG SD 19-212 µV), so level is a lab fingerprint. → Held-out labs, a level-free HAND variant (HANDz), and a lab-decoding test.
- EMG makes NREM vs wake easy, so UBM (EEG only) may only matter where EMG is ambiguous, which is REM vs NREM. → Per-class F1 and a W/NREM-only kappa.
- Transitions are where scorers disagree, and labels there are noisiest. → Gains are split by transition-adjacent vs stable windows.
- Scaling is per recording, so never glue recordings together. → Each EDF run is processed whole and separately. The 50/60 Hz notch is kept.

## 2. Boring twins and how each is ruled out

| Boring twin | What it predicts | Ruled out by |
|---|---|---|
| T1 Random nonlinear expansion: any 384-d network of this shape adds a bit | PERM+HAND gains as much as UBM+HAND | P2 (UBM+HAND > PERM+HAND, Holm) |
| T2 Finer spectrum: UBM is just a high-resolution spectrogram | SPEC+HAND ≥ UBM+HAND, and UBM adds nothing to SPEC+HAND | UBM+SPEC+HAND vs SPEC+HAND, and SPEC+HAND vs UBM+HAND |
| T3 Site fingerprint: the gain is lab identity or gain calibration | Gain concentrated in one lab; lab decodable from UBM | Leave-one-lab-out, ≥ 4/5 labs positive, drop-best-lab CI, 5-way lab decoding |
| T4 Position artefact: the gain depends on the made-up position | Gain at Cz only | 8-position sweep: gain CI > 0 at ≥ 7/8 for STRONG |
| T5 Weak classifier for HAND: linear HAND under-uses its features | GBM-HAND closes the gap | GBM:HAND and GBM:UBM+HAND |
| T6 Rare class only: UBM only helps REM recall | Gain only in REM F1 | Per-class F1 gains, and kappa on W/NREM windows only |
| T7 Transition noise: the gain sits only where labels are ambiguous | Gain only on transition-adjacent windows | Accuracy gain on transition vs stable windows |
| T8 Chance or tuning luck | Gain within the label-shuffled null | ≥ 200 within-mouse label shuffles, refit both models |

## 3. Five most likely ways this fails (ranked) and the kill test for each

1. **Ceiling: HAND with EMG is already near expert agreement**, so there is no room. Rodent inter-scorer kappa is roughly 0.85-0.9. Expect HAND near 0.8, so the gain is below +0.01 and the result is NULL. *Kill test:* P1 itself. Report HAND kappa by lab and the gain in the lowest-HAND-kappa third of mice (exploratory, labelled as such).
2. **The gain is architecture, not training.** PERM+HAND gets most of it. *Kill test:* P2. KILLED if PERM's gain ≥ UBM's.
3. **The gain is REM-only or transition-only.** It is real but narrow, and EEG theta helps REM where EMG cannot. *Kill test:* per-class F1 and transition split. Caps the verdict at WEAK.
4. **One lab carries it.** lab_3 has 32/92 mice, lab_4 has 3-h recordings, and lab_5 has 6 mice. *Kill test:* per-lab gains, drop-best-lab CI. KILLED if ≤ 3/5 labs are positive and drop-best-lab CI includes 0.
5. **Position dependence.** Round 3 found within-site UBM AUC moved 0.03 across positions, about the size of the whole effect. *Kill test:* sweep. KILLED if the gain CI > 0 at ≤ 3/8 positions. WEAK at best if 4-6/8.

Also possible but lower: the MSSV stage key is wrong (it passed at 80.3% vs 80%). This would hurt both models equally, so it cannot create a gain, but it would change what "REM" means. The rat proxy labels are noisy and only 6-12 rats are usable, so P3 is underpowered (stated in the pre-registration).
