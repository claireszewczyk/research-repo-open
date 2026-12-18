# Deviations and clarifications

Each entry is dated and says whether it was logged before or after any real result was seen.

**D1 (2026-12-17 03:30 UTC, before results). Analysis code written after hashing.** `code/analyze.py` was written after the preregistration was hashed (the hash covers the preregistration, premortem and build code). It implements the preregistered tests. It was checked only with a dry run in which the stages were shuffled within each night (`DRY=1`, 7 HMC nights, outputs to a scratch folder): all arms came out at AUC 0.45-0.53, as they should with shuffled labels. No real-label number was computed before the full build finished.

**D2 (before results). Extra descriptive arms.** Added "hand+base" (non-z-scored HAND + base), attention pooling for PERM-base alone and +HANDz (the preregistration said PERM gets every readout), and pooled (not within-night) AUCs. None enters a test or a verdict rule.

**D3 (before results). Lab-ID details.** Logistic regression with C fixed at 0.1 (no tuning), 5-fold night-grouped CV, W and N1 epochs only. The HAND comparison uses the home-turf per-channel block on F4, C4, C3, O2, both raw and z-scored per recording. Context only.

**D4 (before results). Transitions for S1** are found again from the stored epochs (an N1 epoch whose 4 preceding epochs are W). This gives the same set as the build step, because every epoch within 10 of a transition was stored. When two transitions' windows overlap, each transition is scored on its own -10..+10 window.

**D5 (before results). K1 wording.** K1 fires if PERM's gain is at least half of base's gain, or base+HANDz beats PERM+HANDz by less than +0.005, or that paired difference has sign-flip p >= 0.05. This is the premortem rule written out; it is applied only if H1 passes.

**D6 (before results). Build caps.** The plumbing test used caps of 200 W and 30 N2/N3/REM per night. Before hashing I lowered them to 150 W and 20 N2/N3/REM to save compute. The hashed preregistration and code already state 150/20.

**D7 (2026-12-17 03:50 UTC, before results). Memory fix during the build.** One ds007181 night (sub-13) was killed for lack of memory while an HMC night ran alongside it (peak about 9 GB when loading 1024 Hz EDF channels). From then on, the build resamples the EDF three channels at a time and joins them. MNE resamples each channel on its own, so the output is the same. Nights killed this way are rebuilt at the end. Nights already cached are unchanged.

**D8 (2026-12-17 ~06:30 UTC, results-informed: after seeing HMC results, before any ds007181 result). Exploratory nonlinear-HAND check.** HMC showed a large gain (+0.039 within-night AUC) and UBM-base alone beat HANDz. That is far above every earlier HAND comparison, so I added an exploratory check that is not part of any verdict rule: a gradient-boosted HAND (HistGradientBoosting on HANDz, and on HANDz + rich peripheral + rich alpha blocks; settings fixed in advance: lr 0.05, 31 leaves, l2 1.0, 300 iterations with early stopping, class_weight balanced) and the same model with UBM-base token mean added. The question is whether linear HAND was the bottleneck. Applied identically to both datasets.

**D9 (2026-12-17, engineering, before any ds007181 result was looked at). Memory during analysis.** Two of four parallel ds007181 analysis processes were killed for lack of memory (each held all attention tokens). The analysis now loads attention tokens only for attention arms, and the killed arm groups were rerun unchanged. Out-of-fold scores do not depend on this.

**D10 (2026-12-17 ~11:20 UTC, results-informed, exploratory, after all preregistered results). Is the HMC gain larger because HMC has only 4 EEG channels?** In ds007181 I reran the primary contrast on HMC's channel set: HAND4z = HANDz columns for the per-channel block on F4, C4, C3, O2 plus the sleep block (EOG, EMG, alpha, theta, vertex); UBM = base on F4, C4, C3, O2 (the lab-ID embedding, W/N1 epochs). Not part of any verdict rule.
