# Deviations log

Each entry was written before the result it could affect had been seen.

**D1 (12:00 UTC, before any head was trained on real data). Code hashed after the pre-registration.** The pre-registration and premortem were hashed at 11:49 UTC. code/build.py and code/run_build.py were hashed at ~11:52, just before the full build started (feature caching only). code/analyze.py was finished about 10 minutes after the pre-registration and was run only on synthetic data (`--dry`) before its hash was appended to docs/00_hashes.txt. At that time the build was still caching features and no head had seen real data.

**D2 (same time, before results). Implementation details the pre-registration didn't pin down:**
- Lab identification probe (secondary): the pooled representation r of the attention heads is 3,072-d. Inside each CV training fold it goes StandardScaler → PCA(256) → logistic, so the probe stays tractable on CPU. The same is done for any input wider than 256 (token-mean references). The 48-d MLP representation and HAND (390) skip PCA only when ≤256 wide (HAND gets PCA too).
- K1 fires if H2's Holm-adjusted p ≥ 0.05 **or** H2's 95% CI includes 0.
- The validation nights are used both for early stopping and for fitting the stacker (stated in the premortem as a known optimism, the same for every head).
- Tuning subsamples (≤60 epochs per night for GBM/LR-HAND tuning, ≤40 for λ selection, ≤30 for the null, ≤60 for lab ID) are drawn per night with numpy default_rng(crc32("<lab>/<unit>/<purpose>")).
- In the null, the training-part labels are shifted on the ≤30-epoch subsample (sorted by time), with offset seed 1000 + 10·rep + fold.
- Builds run with 2 parallel workers (2 threads each), at most one ZAN night at a time. Analysis stages run with 2 threads per process and may run as two shards in parallel. Compute settings only.
- The pooled-kappa and per-lab bootstraps use the same 2,000 night-resampling weights (stratified by lab, seed 7); per-stage F1 uses the first 1,000 of them.
- D2 addendum (12:00 UTC, before any head trained): build restarted with 3 workers (was 2) to use free memory; finished nights are reused, in-flight nights rebuilt from scratch. Compute setting only; run_build.py hash re-appended.

## D3 — fp16 overflow in the lab-ID representation (logged 14:50 UTC, before any primary/stack statistic was computed)
`predict(rep=True)` stored the pooled representation r as float16. For the HAND-MLP head (fold 0, seed 0) some activations exceeded the fp16 range (65504) and became inf, which crashed the secondary lab-ID probe (§9) in the `heads` stage. Fix: store r as float32. This touches only the lab-ID secondary input; the head's training and its predicted probabilities are unchanged. Heads already saved (UBM/UBMadv/PERMadv f0 s0) were stored as float32 after an fp16 round trip with no overflow (their lab-ID numbers are kept as is). The crashed shard was restarted from its checkpoints. Only head results seen at this point: the per-head held-out kappas printed in the log for those three fits.

## D4 — scheduling (logged 18:58 UTC, compute only)
After the D3 crash the chain was relaunched; the second heads shard also hit the D3 bug once (on its MLP fold-0 seed-0 job) and was rerun from checkpoints. All 72 heads, 101 null runs (real + 100) and 12 within-lab fits completed. No result changed by this.

## D5 — post-hoc stacker diagnostics (added 19:05 UTC, AFTER the preregistered results were seen; exploratory, not in the verdict)
Every learned stack (including PERM and HAND-MLP stacks) scored ~0.03 below GBM-HAND, so `code/posthoc.py` was written to find out why. It adds: GBM-80 alone; the preregistered stacker applied to GBM-80 alone; the same stacker without `class_weight="balanced"`; and the equal-weight log-prob average for more comparisons than K4(ii) used. Output: `results/posthoc_stacker.json`. These numbers are labelled exploratory everywhere they appear.
