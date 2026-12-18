# Premortem: the five most likely reasons this fails, ranked

Imagine it's next week and this test came back useless or misleading. In order of likelihood:

1. **HAND with night-normalisation and context closes the gap (true null).** The home-turf +0.041 came from a linear UBM+HAND against a HAND with no context and no within-night normalisation, on 40 people in one lab. An expert HAND with z-scoring and ±2-epoch context is much stronger and may soak up whatever UBM added. Most likely outcome: Δ1 within ±0.01.
   *Kill test / check:* this is H1 itself. The secondary readout (per-channel) is the only other chance UBM gets, and it's not allowed to rescue the verdict.

2. **Domain shift hurts UBM features more than HAND features.** UBM features may carry lab-specific structure (reference, amplifier noise floor, population age) that a model trained on three labs mis-reads on the fourth, so UBM+HAND loses cross-lab while it won within-lab.
   *Kill test:* K1 (lab-ID probe: does UBM identify the lab better than HAND?), plus per-held-out-lab Δ. A negative Δ in the lab most unlike the others (SURREY 12-h ad-lib nights, BOAS ipsilateral C3) would be the signature.

3. **One lab carries the result.** HMC has 151 of 330 nights, so the pooled kappa is dominated by it. A gain on HMC alone (with its two filter sub-groups) could look like a cross-lab win.
   *Kill test:* the replication rule needs Δ1 > 0 in ≥ 3 of 4 held-out labs. K4 includes the HMC 35- vs 128-Hz subgroup comparison.

4. **The gain is time-of-night or context, not waveform.** UBM's whole-night robust scaling and slow drift could encode where in the night an epoch sits, a cheap stage prior that HAND lacks because HAND's context is only ±2 epochs.
   *Kill test:* K2 (time features in both arms; within-night test).

5. **Pipeline artefacts: filtering, resampling or channel harmonisation.** The 35 Hz low-pass, ZAN's 1024 → 256 Hz resampling, SURREY's 128 Hz EEG stored at 256 Hz, BOAS's M1-only reference. Any of these could make one lab's UBM inputs atypical, or create a gain that only exists under one preprocessing choice (the CHECK preprocessing warning: don't trust a cross-lab number that flips with small preprocessing changes).
   *Kill test:* K4 unfiltered rerun (sign must hold), K3 PERM (a gain that random weights also give is a feature-count artefact), and per-lab processor-input RMS logged in every cache file (`proc_rms`).

Also considered and judged less likely: stage-key decoding error in BOAS (checked against physiology in pre-flight); kappa sensitivity to class balance across labs (same epochs and weighting in both arms); a coding leak through per-night z-scores (computed without labels); compute shortfall forcing fewer epochs (the every-3rd rule is fixed).
