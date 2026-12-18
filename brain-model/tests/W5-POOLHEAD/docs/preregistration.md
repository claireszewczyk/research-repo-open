# W5 trained head cross-lab sleep: pre-registration

Written 2026-12-17 ~12:00 UTC, before any feature was cached for this test, before any head was trained, and before any comparison on real data. The SHA-256 of this file and premortem.md is in docs/00_hashes.txt. Code hashes are added there before any real head is trained (any lag is logged in deviations.md).

**Question.** Does a small **trained** attention-pooling head over frozen UBM-base tokens, made lab-blind with a gradient-reversal adversary, add to a tuned expert GBM-HAND when the test lab was never seen in training?

## 1. Data (W3's, unchanged)
- Labs: BOAS ds005555 (100 nights, first night per person), HMC (151 recordings, HF mirror dronefreak/HMC-Sleep-Staging), ZAN ds007181 (58 nights; sub-51 excluded as in W3 D4), SURREY ds005207 (20 nights). W3's loaders (`w3lib.py`, unchanged), channel harmonisation (EEG F4, C3, C4, O2 mastoid-referenced; bipolar EOG; chin EMG 10-35 Hz), AASM 5 stages (N4 → N3; everything else dropped), common 35 Hz low-pass.
- Sources: s3.amazonaws.com/openneuro.org and huggingface.co only.

## 2. Epoch subsampling (fixed)
Per night: scored epochs whose 8-s window at onset+11 s lies inside the recording. n = min(120, number of such epochs). n is split over the five stages in proportion to the night's own stage counts (largest remainder), with at least one epoch for every stage present (taken from the largest stage if needed). Within each stage, epochs are drawn without replacement with `numpy.random.default_rng(crc32("w5th/<lab>/<unit>"))`, then sorted by time. This keeps the natural stage mix (so kappa is comparable with W3) and uses labels only to stratify, never to choose which epochs within a stage.

## 3. Features (cached once per night, fresh process per night, float16)
- **UBM-base tokens:** `load_processor("base", device="eeg")` on the whole night's 35-Hz-low-passed EEG as one recording, one 8-s window at onset+11 s per selected epoch, `load_encoder("base", device="eeg")`, all output tokens kept: (64 tokens = 4 channels × 16, 768 dims), float16.
- **PERM-base tokens:** the same processor output through the base encoder with every parameter tensor's entries permuted (seed 7, round-1 / W3 recipe).
- **HAND:** W3's 390 expert features (130 per-epoch + within-night robust z + ±2-epoch rolling mean of z), computed over all epochs of the night, rows kept for the selected epochs.
- Also saved: stage, onset, HMC filter group (35/128), night id.

## 4. Heads (PyTorch, CPU, encoder frozen)
- **ATT (token heads, for UBM and PERM):** LayerNorm(768) on each token → 4 learned queries (768-d) → scaled dot-product scores over the 64 tokens → softmax → 4 pooled vectors, concatenated = pooled representation r (3,072) → Dropout(0.1) → Linear(3,072 → 5). About 20k trainable parameters (the CHECK readout head).
- **MLP (HAND head):** StandardScaler (training-part statistics) → Linear(390 → 48) → ReLU → Dropout(0.1) = r (48) → Linear(48 → 5). About 19k parameters, matched to ATT.
- **Adversary (the "-adv" variants):** gradient reversal on r → Linear(dim(r) → 64) → ReLU → Linear(64 → number of training labs). Loss = stage cross-entropy (class-balanced weights) + lab cross-entropy (lab-balanced weights); reversal coefficient ramps 0 → λ with Ganin's schedule 2/(1+e^(−10p)) − 1 over training progress p.
- **Training:** AdamW (lr 1e-3, weight decay 1e-2), batch 256, gradient clip 5, at most 40 epochs, early stopping with patience 5 on validation Cohen's kappa (best weights restored). Validation = 20% of each training lab's nights, drawn once per outer fold (seed 0) and shared by every head and seed. Seeds 0, 1, 2 for every configuration; a configuration's prediction is the mean of its three seeds' probabilities.
- **λ grid {0.1, 0.3, 1.0}**, chosen per outer fold and per head type (UBM-ATT, PERM-ATT, HAND-MLP) by inner leave-one-lab-out over the three training labs: seed 0, ≤40 epochs per night, at most 15 epochs, patience 3, validation = 20% of the inner-training labs' nights. Criterion: mean held-out-inner-lab kappa of the head alone. Ties → smaller λ. The non-adversarial variants have λ = 0.

## 5. Baseline and stacking
- **GBM-HAND (expert baseline):** HistGradientBoosting (max_iter 300, early stopping on 10%, lr 0.1, l2 1.0, class_weight balanced, random_state 0), max_leaf_nodes ∈ {15, 31} chosen by inner leave-lab-out on the training labs (≤60 epochs per night), refit on all training-lab epochs. W3's logistic family is dropped: every HAND arm in W3 chose GBM in every fold. W3's 0.635 is a reference only; the baseline is recomputed on this test's epochs.
- **Stack:** GBM-HAND with the same leaves refit on the training part (80%) of the training nights, and the head (trained on the same 80%, early-stopped on the 20%). On the validation nights a multinomial logistic regression (standardised, C = 1, class-balanced) is fitted on [log p_head (5), log p_GBM (5)] and applied to the held-out lab. Stacked arms: S-UBMadv (primary), S-UBM, S-PERMadv, S-PERM, S-MLPadv, S-MLP. Heads alone are reported too.

## 6. Primary test and confirmatory family
- Outer: leave-one-lab-out (4 folds). For each held-out lab ℓ: Δ_ℓ = κ_ℓ(A) − κ_ℓ(B) on the same epochs; SE_ℓ from a 2,000-rep night bootstrap within lab.
- **Random-effects summary:** DerSimonian-Laird τ², Hartung-Knapp-Sidik-Jonkman variance, t distribution with 3 df; 95% CI and one-sided p.
- **H1 (primary):** S-UBMadv > GBM-HAND.
- **H2:** S-UBMadv > S-PERMadv.
- **H3:** S-UBMadv > S-MLPadv.
- Holm over H1-H3 at α = 0.05 (one-sided). **The primary passes** if H1 and H2 have Holm-adjusted p < 0.05 and H1's 95% CI excludes 0.

## 7. Kill tests
- **K1 PERM:** H2 fails → KILLED (if H1 passes).
- **K2 HAND-MLP:** H3's 95% CI includes 0 → KILLED.
- **K3 HMC-128:** Δ reported for HMC-35 and HMC-128 separately. KILLED if the random-effects mean over the four units {BOAS, ZAN, SURREY, HMC-35} is ≤ 0.
- **K4 classifier:** (i) logistic HAND (standardised, balanced, C ∈ {0.01, 0.1, 1} chosen by the same inner leave-lab-out) replaces GBM-HAND in both the baseline and the stack; (ii) equal-weight mean of the head's and GBM's log-probabilities replaces the learned stacker. KILLED if the random-effects mean flips sign in either.
- **K5 one lab:** KILLED if any of the four leave-one-lab-out random-effects means (3 labs) is ≤ 0.
- **K6 null:** if p_null ≥ 0.05 the verdict can't be better than NULL.
- **Seed flag:** if the per-seed random-effects Δ of H1 differ in sign → flag (blocks STRONG).

## 8. Shuffled-label null (K6)
Reduced pipeline, fixed: ATT-adv at the fold's chosen λ, seed 0, trained for exactly 8 epochs (no early stopping) on ≤30 epochs per night of the training part. For each rep, the training part's stage labels are circularly shifted within each night by a random offset of at least 10% of the night's length (this keeps stage proportions and autocorrelation but breaks signal-label alignment). GBM-HAND-80 and the stacker use the real labels. Statistic: random-effects mean Δ(S-reduced − GBM-HAND). The real counterpart is the same reduced pipeline with real labels. **100 reps**: the smallest attainable p is 1/101 ≈ 0.0099, below 0.05, and the Monte-Carlo SE of a p near 0.05 is about 0.02, which is enough for a pass/fail gate. The full head is too slow for more reps on 4 CPUs. p_null = (1 + #{null ≥ real}) / 101.

## 9. Secondary (not in the Holm family)
- **Lab identification** from the pooled representation r: seed-0 heads of each outer fold applied to ≤60 epochs per night of all four labs; logistic regression (standardised, C = 1, balanced), 5-fold CV grouped by night; balanced accuracy (chance 0.25), averaged over folds. UBM-ATT vs UBM-ATT-adv (and PERM, MLP), plus the raw token mean as a reference. Expectation: the adversary pushes it towards chance.
- **Within-lab vs cross-lab:** in each lab, 3-fold CV grouped by night, S-UBM (non-adversarial; one lab means no adversary) vs GBM-HAND (that lab's LOLO-fold leaves), seed 0. Gap = Δ_within − Δ_cross (pooled and per lab).
- **Per-stage F1:** S-UBMadv vs GBM-HAND, pooled, 1,000-rep night bootstrap stratified by lab, Holm over 5 stages.
- **Adversary effect:** S-UBMadv vs S-UBM (random effects). Heads alone vs each other.
- **Pooled kappa** for every arm with night-bootstrap CI.

## 10. Verdict rules
- **BLOCKED:** fewer than 3 labs usable.
- **NULL:** the primary does not pass (§6), or K6 fails.
- **KILLED:** the primary passes but any of K1-K5 fires.
- **STRONG:** passes, no kill, random-effects Δ ≥ +0.020, Δ_ℓ > 0 in all four labs, lab-ID BA lower with the adversary than without, no seed flag.
- **WEAK:** passes and not killed, but misses a STRONG condition.

## 11. Predictions (before any data)
| quantity | predicted |
|---|---|
| κ GBM-HAND (pooled LOLO) | 0.635 |
| κ UBM-ATT alone / UBM-ATT-adv alone | 0.53 / 0.53 |
| κ PERM-ATT alone | 0.42 |
| κ HAND-MLP alone | 0.60 |
| κ S-UBMadv | 0.638 (Δ1 ≈ +0.003, CI includes 0) |
| Δ S-UBMadv − S-PERMadv | +0.004 |
| Δ S-UBMadv − S-MLPadv | +0.001 |
| lab-ID BA from r: UBM-ATT / UBM-ATT-adv | 0.85 / 0.60 |
| within − cross gap | +0.015 |
| chosen λ | mostly 0.1-0.3 |
| **verdict** | **NULL** (≈70%; WEAK 20%, KILLED 7%, STRONG 3%) |

## 12. Scope and rules
This is the only cross-lab test and the only trained-head test in round 2. Single-channel, within-lab meta-analysis and sleep-onset questions belong to other sessions and are not touched. Public, consented, de-identified data; no diagnosis claims (HMC and ZAN contribute stage labels only); CPU only; UBM weights CC BY-NC (non-commercial research).
