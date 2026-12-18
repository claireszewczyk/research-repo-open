# Pre-registration: W5 light fine-tuning sleep

Written 2026-12-17, before any model is trained on real sleep labels. The SHA-256 of this file and of the
code is recorded in `docs/00_hashes.txt` before the first real-label training run. Changes after hashing go
to `docs/deviations.md`, each logged before the result it could affect.

**Disclosure on timing.** The feature build (`code/run_build.py`) started at 19:06:57 UTC, before this file was
hashed. It loads nights, computes W3's HAND features and stores UBM processor windows for the epochs picked by
the stage-stratified rule below. It fits no model and computes no score. The only training run before hashing
was a timing dry-run on one BOAS night with **random labels** (`scratchpad dry_timing.py`, numbers in §3).

## 1. Question

Every earlier test kept UBM frozen. Frozen UBM's sleep information is real (beats scrambled weights) but
redundant with handcrafted band-power features, and across labs it adds nothing and fingerprints the lab
(W3 cross-lab: UBM+HAND − HAND = −0.007; W5 within-lab meta: +0.008 on top of a tuned GBM). The one lever not
pulled is updating encoder weights. **Does lightly fine-tuning the top of a small UBM encoder on sleep staging
make it add to a tuned GBM on expert handcrafted features in labs it has never seen?**

Lane: this test updates encoder weights. It does not train an attention-pooling head on a frozen encoder or use a
lab-adversarial penalty (W5 trained head), does not do single-channel staging, and does not study sleep onset.

## 2. Data

Same four labs, loaders, channel harmonisation (EEG F4, C3, C4, O2 with mastoid references; bipolar EOG; chin
EMG 10-35 Hz) and common 35-Hz low-pass as W3 (`code/w3lib.py` is W3's file with only the encoder size made a
parameter). AASM stages W, N1, N2, N3, REM (N4 → N3).

| lab | source | licence | nights used |
|---|---|---|---|
| BOAS | OpenNeuro ds005555 (S3) | CC0 | 30: first night per person, first 30 in crc32("W5FT/BOAS/<unit>") order |
| HMC | Hugging Face dronefreak/HMC-Sleep-Staging | CC BY 4.0 | every recording in the first 4 of 19 parquet shards in crc32("W5FT/HMC/<i>") order (shards 16, 12, 1, 5 = 32 recordings) |
| ZAN | OpenNeuro ds007181 (S3) | CC0 | 30, first in crc32 order; a night failing the EDF size/header check (e.g. truncated sub-51) is replaced by the next |
| SURREY | OpenNeuro ds005207 (S3) | CC0 | all 20 |

**Epoch subsampling (fixed in advance, stage-stratified).** For each night, among scored epochs lying fully
inside the recording, take for each stage min(n_stage, 15) epochs, evenly spaced in time over that stage's
epochs (deterministic). At most 75 epochs per night, about 8,000 in all. HAND night-z and ±2-epoch context are
computed from the whole night (label-free statistics over all scored epochs), then subset. Because classes are
near-balanced, kappa here is not comparable with W3's natural-prevalence kappas.

**Model input.** Each night goes through the UBM processor as its own recording (35 Hz LP first; processor
resamples to 200 Hz, notches, 0.1 Hz HP, robust-scales over the night). Two 8-s windows per epoch at onset+7 s
and onset+15 s, as in W3. Nets train on single windows with the epoch label; an epoch's prediction is the mean
of its two windows' softmax.

## 3. Encoders and what is unfrozen (chosen after the timing dry-run, before real labels)

`universal_brain.load_encoder(size, device="eeg")` loads `xtiny` (d 128, 6 blocks, 1.8 M params), `tiny`
(d 192, 12 blocks, 5.6 M) and `small` (d 384, 12 blocks). Base is out of scope.

**Choice: unfreeze the final transformer block + the final RMSNorm, add a linear head on the mean of the 64
data tokens (the 4 register tokens are excluded, as the encoder's own output excludes them). No LoRA.**
Everything below the last block (tokenizer, blocks 0..L−2) stays frozen, so its output is computed once per
window and cached; training runs only the last block. This is exactly equivalent to fine-tuning that block in the
full encoder (UBM has no dropout; verified numerically: the cached tail reproduces the encoder's output tokens).

Timing dry-run (one BOAS night, 120 windows, random labels, 4 threads):

| encoder | frozen-part cache | trainable params (last block + norm + head) | train ms/window/step |
|---|---|---|---|
| xtiny | 3.2 ms/window | 263,173 | 0.76 |
| tiny | 8.0 | 443,909 | 1.06 |
| small | 17.8 | 1,772,549 | 2.53 |
| (tiny, last 2 blocks) | 6.9 | 886,661 | 1.85 |

**Primary encoder: tiny, last block.** Secondary: xtiny (last block). small (last block) only for setting B, FT
arm and its stack, and only if every primary and xtiny run has finished; otherwise reported as not run.

**Optimiser and schedule (all net arms).** AdamW, weight decay 0.01, batch 64 windows. FT/PERM-FT: lr 1e-4 for
the block + norm, 1e-3 for the head. Scratch CNN: lr 1e-3. Linear warm-up over the first epoch, cosine decay to 0
over 15 epochs. Class-weighted cross-entropy (inverse training frequency). At most 15 epochs. **Early stopping**
on validation-split kappa, evaluated after every epoch, patience 4, best state restored. Checkpoint after every
epoch; runs resume from the checkpoint.

## 4. Arms (all scored on the same test epochs)

1. **GBM-HAND** (the expert baseline): HistGradientBoosting on W3's HAND + HANDz + ±2 context (390 features),
   balanced classes, max_iter 300 with internal early stopping, grid max_leaf_nodes {15, 31} × learning_rate
   {0.05, 0.1} chosen on validation kappa, fitted on the training part.
2. **Frozen encoder + linear probe**: StandardScaler + logistic regression (balanced) on the frozen token mean,
   C ∈ {0.01, 0.1, 1} chosen on validation kappa.
3. **FT**: fine-tuned tiny (last block + norm + head), §3.
4. **FT + GBM-HAND (stack)**: weighted log-linear pool, score = w·log p_FT + (1−w)·log p_GBM, with
   w ∈ {0, 0.1, …, 1} chosen by kappa on the **validation** nights' predictions (which neither model trained on;
   ties go to the smaller w, and w = 0 is GBM alone), then applied to the test epochs. (Chosen over a
   logistic-regression stacker after a synthetic check, before hashing: the LR stacker lost to GBM alone when
   inputs were over-confident; the weighted pool did not.)
5. **PERM-FT**: identical to 3 but starting from PERM weights (every tensor permuted, seed 7, as round 1); the
   frozen lower blocks are PERM too. Also stacked with GBM (5s).
6. **Scratch CNN**: 6-layer 1-D CNN (GroupNorm, GELU, mean+max pooling, linear head) on the same processor
   windows, width chosen so trainable parameters match arm 3 (within ±5%). Also stacked with GBM (6s).

Reference (descriptive only): frozen probe + GBM stack.

## 5. Settings and splits

- **(B) leave-one-lab-out (primary).** Test = all epochs of the held-out lab. Validation = the first ceil(20%)
  nights of each training lab in crc32 order; training = the rest. No held-out-lab data in training, validation,
  early stopping, model choice or stacking. Asserted in code.
- **(A) within lab, people held out.** Each lab alone; 3 folds by night (crc32 order, round robin); validation =
  20% of the training nights; one night = one person in every lab used.

**Seeds.** 0, 1, 2 per arm (net init, batch order, GBM random_state). Splits are fixed across seeds.
**Compute fallback (fixed now).** If, after all setting-B tiny runs, the projected time for the rest exceeds
8 h, setting A drops to seeds 0-1 and xtiny to setting B only. If even setting B can't finish 3 seeds × 4 folds,
it drops to 2 seeds and max 10 training epochs. Any cut is logged as a deviation and reported.

## 6. Primary test (setting B)

For each held-out lab ℓ and seed s: κ (Cohen's, pooled over the lab's test epochs). Per lab, the seed-averaged
contrast and a night-cluster bootstrap (2000 resamples) for its variance. Random effects across the 4 labs:
DerSimonian–Laird τ², **Hartung–Knapp–Sidik–Jonkman** CI (t, 3 df). One-sided p for "> 0".

- **H1 (primary): κ(FT+GBM) − κ(GBM).**
- **H2: κ(FT) − κ(PERM-FT)** (pretraining matters).
- **H3: κ(FT) − κ(CNN)** (more than "a trained net").

Holm over H1-H3 at α = 0.05. SESOI +0.015 kappa. Null: no difference (RE estimate 0).

## 7. Kill tests (pre-registered)

- **K1 PERM twin matches:** H2 not significant after Holm, or (PERM-FT+GBM − GBM) ≥ 0.5 × H1 estimate.
- **K2 scratch CNN matches:** H3 not significant after Holm, or (CNN+GBM − GBM) ≥ 0.5 × H1 estimate.
- **K3 one lab carries it:** dropping any single lab makes the H1 RE estimate ≤ +0.005.
- **K4 HMC-128 artefact:** within HMC, H1 split by original hardware low-pass (35 vs 128 Hz). Fires if HMC's
  H1 is positive, the HMC-35 subgroup's Δ ≤ 0 while HMC-128's > 0, **and** dropping HMC (K3) takes the RE
  estimate to ≤ +0.005.
- **K5 seeds:** the H1 RE estimate computed separately for each seed must be > 0 for all three seeds.

## 8. Verdict rule

- **BLOCKED:** fewer than 3 labs built, or fewer than 2 seeds × 4 folds of setting B could run.
- **NULL:** H1 not significant after Holm, or its estimate ≤ 0.
- **KILLED:** H1 significant and any of K1-K5 fires.
- **STRONG:** H1 significant with estimate ≥ +0.02, no kill fires, ≥ 3 of 4 labs with positive Δ.
- **WEAK:** H1 significant, no kill fires, but estimate < +0.02 or fewer than 3 labs positive.

## 9. Secondary (Holm within each family; not part of the verdict)

- **S1 setting A:** H1-H3 within lab, same RE meta across 4 labs.
- **S2 per-stage F1 (setting B, pooled):** FT+GBM − GBM for N1 and REM, night-cluster bootstrap CI.
- **S3 lab identification:** 5-fold night-grouped logistic regression (balanced accuracy, 4 labs) on fine-tuned
  tail features (seed-0 setting-B models, each applied to all epochs; mean over the 4 fold models), vs frozen
  tiny token mean, PERM-FT features, CNN features and HAND.
- **S4 encoder size:** H1 and FT-alone κ for xtiny vs tiny (vs small if run).
- Descriptive κ, macro-F1 and per-stage F1 for every arm, per lab and seed, with seed spread (mean ± SD).

## 10. Predictions (written before any real-label run)

Setting B κ (stratified sample): GBM-HAND ≈ 0.60; frozen tiny probe ≈ 0.45; FT ≈ 0.53; PERM-FT ≈ 0.47;
CNN ≈ 0.53; **H1 ≈ +0.005 with a CI spanning 0**; H2 ≈ +0.05; H3 ≈ 0. Setting A: GBM ≈ 0.68, H1 ≈ +0.01.
Lab-ID: FT features ≥ frozen tiny > HAND. Predicted verdict: NULL (60%), KILLED by K2 or K3 (20%), WEAK (15%),
STRONG (5%).

**Power note.** With 4 labs and HKSJ, a +0.02 effect is detectable only if the labs agree closely
(between-lab SD well under 0.01). A NULL here bounds the effect rather than proves it is zero; we report the CI.

## 11. Rules

Public, consented, de-identified data. HMC (patients) and ZAN contribute stage labels only; no diagnosis or group
claim. No re-identification. UBM weights are CC BY-NC 4.0: non-commercial research only; fine-tuned weights stay
in `/home/user/ckpt_w5ft` and are never uploaded. CPU only, $0. No blocked host is used or worked around.
