# W6 heard-speech segment matching: pre-registration

Written 2026-12-17 before any real fit and before downloading the main EEG data. Pre-flight work done before hashing: listings, READMEs, ds004408 sub-001 run-01 sidecars (no EEG samples), the ds004408 stimuli, and one ds004718 `.set` header (HK001: event latencies only, used to check that 555/555 triggers align and the blocks are 114/143/134/144 sentences). No brain–speech relationship was computed.

## Question
For public, consented, de-identified naturalistic-listening EEG, can frozen UBM embeddings of 3-s brain segments identify which 3-s audio segment was playing better than the classic linear backward-model baseline? The stimulus is external and perceived. No identity is used, and no person-matching is done.

## Datasets (pre-flight passed: reachable on OpenNeuro S3, CC0, audio + exact timing)
- **A: ds004408** (Di Liberto/Broderick/Lalor natural speech, "The Old Man and the Sea"). 19 subjects × 20 runs (~3 min each, ~60 min), 128-ch BioSemi at 512 Hz. Each run's EEG starts at its audio onset. **Contaminated:** listed as pretraining study `Broderick2018Electrophysiological` with a stimulus stream. All 19 subjects are used.
- **B: ds004718** (Le Petit Prince Hong Kong, Cantonese, adults over 65). 64 EEG + VEO/HEO at 1000 Hz, ~24 min, one trigger per sentence (535 sentence wavs). Valid subjects follow neuralfetch: HK001–HK052 minus HK031 (no EEG) and the truncated HK019/023/030/042/044/045. **The first 20 valid subjects in ID order are used.** Blocks 0–3 are delimited by the question rows of the trigger sheet. **Block 3 = NeuralBench test split, held out from UBM pretraining** (clean).
- Rejected: ds005345 (raw has 1 trigger and 4 conditions in unknown order; derivatives aren't raw data; the raw marker file embeds what looks like a personal name, which I won't propagate). Brennan & Hale Alice EEG is on deepblue.lib.umich.edu (blocked). MEG-MASC is on OSF (blocked).

## Channels and preprocessing (identical for every arm)
- Average reference over all EEG channels of the recording, then a fixed 32-channel set: Fp1 Fp2 AF3 AF4 F7 F3 Fz F4 F8 FC5 FC1 FC2 FC6 T7 C3 Cz C4 T8 CP5 CP1 CP2 CP6 P7 P3 Pz P4 P8 PO3 PO4 O1 Oz O2. For ds004408, each name is mapped to the nearest BioSemi-128 electrode (template positions, one-to-one) and renamed so UBM gets standard positions.
- Resampled to 200 Hz. The UBM processor runs on each whole recording (A: one run; B: one subject), tiled into non-overlapping 8-s windows, giving per-time tokens at 0.5 s (channel mean). Tails shorter than 8 s are dropped.
- HAND features from the same 32 channels at 10 Hz: 1–8 Hz band-limited signal plus log 8–30 Hz Hilbert envelope (low-passed at 4 Hz).

## Speech features (computed once per audio file)
- **w2v2 (primary target):** facebook/wav2vec2-base (Apache-2.0), hidden layer 8, averaged to 10 Hz. Each 3-s segment is cut into 6 bins of 0.5 s (4608-d), then PCA to 64 (fit on training segments), standardised.
- **mel (twin):** 40-band log-mel at 10 Hz, 6 bins (240-d), then PCA 64.
- **env (twin):** broadband log-envelope plus positive-difference onset, 6 bins (12-d).
- For B, sentence wav features are placed at each sentence's trigger time. Frames outside sentences get the features of digital silence. Segments need ≥1.5 s of in-sentence time.

## Segments and splits (group-wise holdouts only)
- Brain window = [t, t+3.5 s] (3-s segment plus 0.5-s lag span); speech window = [t, t+3 s].
- **A, within-subject:** train runs 1–14 (segments every 1 s), validation run 15, final refit on runs 1–15, **test runs 16–20** (non-overlapping 3-s segments).
- **B, within-subject:** train blocks 0–1, validation block 2, refit on 0–2, **test block 3**. Blocks are about 1 min of silence apart.
- **Cross-subject (secondary, both datasets):** 5 folds of held-out subjects. Train on the other subjects' training runs/blocks, test on held-out subjects' test runs/blocks.

## Brain arms
- HAND (32 ch, raw µV scale) and HANDz (per-recording z-score over all frames, label-free). 35 frames × 32 ch × 2 = 2240-d.
- UBM-small and UBM-base × readout {time (7 tokens × D), mean (D)} × {raw, z (per-recording z-score of tokens, all tokens, label-free)} = 8 UBM arms.
- PERM-small and PERM-base with the same 4 readouts each.
- Secondary arms: UBM+HAND (best UBM config concatenated with best HAND config), HAND-full (all EEG channels of the recording), and an EOG/artifact-proxy-only arm.
- Map: ridge regression from standardised brain features to the PCA speech target. Alpha comes from a 9-point log grid (1e0–1e8), chosen per arm and subject on the validation split.
- Retrieval: cosine between the predicted and every candidate target vector. For each test segment, the true segment is ranked against 49 random other test segments from the same subject's test pool (N=50, 20 random draws averaged). Score = top-10 accuracy (chance 0.20). Also full-pool top-10 (A ~300 candidates, B ~85). N=500 isn't possible because the held-out pools are smaller. Declared here, not post hoc.

## Selection (no test peeking)
- best UBM = the UBM arm with the highest mean validation top-10@50 across subjects, per dataset.
- best HAND = the better of HAND/HANDz on validation.
- matching PERM = the same size/readout/normalisation as best UBM, with PERM weights.

## Hypotheses and primary test (within-subject, w2v2 target, top-10@50)
- H1 (per dataset): mean over subjects of (bestUBM − bestHAND) > **margin 0.03**. One-sided paired t-test on (diff − 0.03), n = subjects.
- H2 (per dataset): mean (bestUBM − matching PERM) > 0. One-sided paired t-test.
- 4 p-values (H1A, H2A, H1B, H2B), **Holm-corrected at α = 0.05**. Wilcoxon as a sensitivity check.
- Above chance and null: the best UBM's group mean must beat the **shifted-alignment null** (200 circular shifts of the brain series within each test run/block, shift ∈ [20 s, length − 20 s], model fixed). p = (1+#null ≥ real)/201 < 0.05 in each dataset.
- **Shuffled-label null on the comparison:** 200 sign-flip permutations of the per-subject (UBM − HAND) differences give a permutation p, reported next to the t-test.

## Verdict rule
- **STRONG:** H1 and H2 survive Holm in **both** datasets, both nulls pass, and no kill fires.
- **WEAK:** H1 and H2 pass in B (clean) but not A; or UBM > HAND without the margin (p < 0.05) plus H2 in both; and no kill fires.
- **NULL:** otherwise.
- **KILLED:** a kill test fires on an otherwise passing (STRONG/WEAK) result.
- **BLOCKED:** if data can't be processed.

## Kill tests (applied to the best UBM vs best HAND, within-subject)
- **K1 PERM:** on B, bestUBM − matching PERM < 0.01 → killed.
- **K2 acoustic (mel twin):** recompute both arms with the mel target. If the UBM−HAND margin on mel ≥ the margin on w2v2 **and** UBM's mel top-10 ≥ its w2v2 top-10, the speech-specific claim is killed (a gain is reported as acoustic tracking only). The env target is also reported.
- **K3 neighbour leakage:** test segments every 13 s (10-s gaps). The UBM−HAND difference must be > 0 and ≥ 50% of the main difference.
- **K4 few subjects:** dropping the 3 subjects with the largest gain must leave a mean gain > 0, and ≥ 60% of subjects must have a positive gain.
- **K5 eye/muscle:** (a) an artifact-proxy-only decoder (B: VEO, HEO; A: Fp1, Fp2, AF3, AF4; both plus the T7/T8 envelope) must not reach ≥ 70% of the best UBM's above-chance top-10. (b) Residualising the best UBM's features on the artifact-proxy features (linear, fit on train) must keep ≥ 50% of the UBM−HAND gain.

## Power
Per-subject top-10@50 has a binomial SE of about 0.026 (A, ~300 segments) and about 0.05 (B, ~85). With an assumed between-subject SD of the paired difference of 0.04 (A) and 0.06 (B), n = 19 and 20 give SE(mean diff) ≈ 0.009 and 0.013. For a true difference of 0.07, power against the 0.03 margin is about 0.99 (A) and about 0.85 (B). For a true difference of 0.05 it is about 0.6 and 0.35. The test is powered for a "clearly better" UBM, not a marginal one, which fits the "pick out the segment better" claim.

## Predicted numbers (before seeing data)
- A: bestHAND top-10@50 ≈ 0.40 (chance 0.20); bestUBM ≈ 0.38–0.44; UBM − HAND ≈ +0.01 (H1 fails); UBM − PERM ≈ +0.05 (H2 passes).
- B: bestHAND ≈ 0.30; bestUBM ≈ 0.28–0.32; UBM − HAND ≈ 0.00; UBM − PERM ≈ +0.02.
- Predicted verdict: **NULL** (UBM carries speech-tracking information above PERM but no margin over HAND).
- UBMz ≥ UBM by about +0.01; base ≥ small.

## Fixed constants
Seeds: PERM 7; candidate draws 0..19; null shifts from numpy seed 2026. Threads: 4. Python 3.13, torch 2.16, universal-brain 0.1.1.
