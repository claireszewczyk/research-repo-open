# Premortem (written before data)

It's tomorrow, and #70 failed. The five most likely reasons, ranked, each with its kill test.

1. **UBM reads spectra, full stop.** Real ictal windows and their IAAFT surrogates score the same, and so do chaos and its surrogates. The interesting question then has a clean "no", which is still a result. Kill test: K1/H2 on real seizures (retention >= 0.95) and H3. This is the most likely outcome and the one the whole design is built to detect.

2. **Any readout separates chaos from its surrogate.** Δ > 0 under the seizure probe, but the 200 shuffled-label probes show the same, because chaos and IAAFT surrogates sit in different parts of embedding space for reasons unrelated to seizures. Kill test: shuffled-label null (K7), PERM (K4).

3. **HAND explains it.** Permutation entropy and time-reversal asymmetry differ between chaos and its surrogate, and the UBM difference is a linear function of them. Kill test: H5 residual.

4. **The probe never learned seizures well.** SOZ annotations are clinician hypotheses, offsets are missing in a quarter of ds003029 runs, and pre-ictal baseline is only ~60 s per run, so the probe may learn "start of file vs end of file" or one centre's habits. Kill test: S1 gate, leave-one-centre-out (K6), zero-shot to ds004100 (separately recorded interictal runs).

5. **Pipeline artefact or a free parameter decides it.** Speed choice for the flows, the T7 pseudo-position, surrogate edge effects, or the logistic map's U-shaped distribution. Kill tests: speed sweep (K3), FT vs IAAFT (K2), pi vs PRNG negative control (K5), Cz position (K9).

Also possible but not killable here: SEEG vs ECoG mix changes what "seizure" looks like; per-recording scaling makes seizure runs look different from interictal runs (shared by UBM and HAND, flagged in the write-up).
