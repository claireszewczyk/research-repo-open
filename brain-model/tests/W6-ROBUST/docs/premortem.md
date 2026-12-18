# Premortem: the five likeliest reasons this test fails or misleads, ranked

1. **The processor's robust scaling and clamp make everything that goes through it look robust, PERM included.** Then a UBM "win" is plumbing, not learning.
   - *Kill test:* K1, UBM vs PERM retention, needing a positive bootstrap result in both labs, plus K4 (drop conditions with more than 1% clamping and the line type).

2. **Retention flatters the weaker arm.** UBMz alone has a lower clean kappa than HANDz, so dividing by a smaller clean score can make it look like it "holds up" while its absolute damaged kappa stays worse.
   - *Kill test / guard:* report absolute damaged kappa (boring twin T3). A robustness claim needs both retention and absolute to agree.

3. **One damage type carries the whole gap.** For example, zeroed channels: HAND's per-channel layout breaks while UBM's attention over channels just sees a flat channel. That would be a narrow "missing channel" result, not general robustness.
   - *Kill test:* K3, leave one type out, with per-type D reported. A dropout-only result is reported as such.

4. **Too little power.** 24 and 20 nights give a power of only about 0.4 at a +0.06 retention advantage if per-night variability is high, so a real modest advantage could come back NULL.
   - *Guard:* the pre-registered power table, plus the observed bootstrap SE reported with the CI so the NULL's width is clear.

5. **Bugs in damage generation that hit one arm only**, for example a channel order or units mismatch, or a damage step that HAND's notch or high-pass removes but the processor doesn't.
   - *Guard:* every arm is computed from the same damaged array in the same process (`build.py`). The clamp fraction and processor-output RMS per condition are recorded as sanity checks. The dry run on synthetic nights checks that every condition runs and stays finite.
   - Line noise is expected to be roughly harmless to both arms. If it hurts one arm a lot, that flags a preprocessing difference rather than robustness.

Lower-ranked risks:
- The artefact donor's EOG might be stage-correlated with the target. Ruled out by design: a different person, and a random roll.
- The LGBM vs LR choice could flip the sign. Both are reported.
- HMC's 35 Hz low-pass (the W5 harmonisation) makes 50 Hz line noise trivially separable for both arms.
