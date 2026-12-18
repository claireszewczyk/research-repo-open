# Deviations and execution notes

Each entry is timestamped (UTC) and was written before the affected result was seen.

**D0 (2026-12-17 02:12, before any result).** Code-only fix: the build script's per-window file index was renamed from `file` to `fileidx` because `numpy.savez` reserves `file`. No effect on any feature.

**D1 (2026-12-17 03:20, before any result was viewed).** Execution order. To save wall time, the MI and eyes open/closed probe fits (all arms, all C), their shuffled-label null reps and their attention-pooling secondary (S7) were started while the sleep embeddings were still being built. No analysis choice depends on this. The null is now saved per task and rep (`results/null/<task>_repNNN.json`) and pooled in the bootstrap step; the statistic (pooled Δ AULC over the first 20 draws of N ≤ 4, labels permuted within each training person) is unchanged from the pre-registration.

**D2 (2026-12-17 03:30, before any result was viewed).** S7 (attention pooling) is being run because time allows, exactly as pre-registered (first 10 draws, N ∈ {1, 2, 4, all}, CHECK readout recipe unchanged). It uses 2 CPU threads per fit instead of 4 so it can share the machine with the sleep build; this changes speed only.

**D3 (note).** scikit-learn 1.10 prints a FutureWarning that `C` will be renamed `alpha = 1/C` in 1.14. The probe is exactly as pre-registered (C = 0.1, sensitivity 0.01 and 1).

**D4 (2026-12-17 05:04 UTC, AFTER seeing the provisional primary results; post hoc and exploratory only).** The pre-registered exploratory arm UBMz-base+HANDz (UBM embeddings also z-scored per person) showed a small-N gain over HANDz (pooled Δ AULC +0.016). Per-person z-scoring is a generic operation, so before reading anything into it, it needs its own scrambled-weights twin. Added three post-hoc exploratory arms: PERMz-base+HANDz, UBMz-base alone and PERMz-base alone (same probe, same draws, C = 0.1), and the contrasts UBMz-b+HANDz vs PERMz-b+HANDz and UBMz-b vs PERMz-b. These are not in the Holm family, cannot change the verdict, and are reported as hypothesis-generating only.
