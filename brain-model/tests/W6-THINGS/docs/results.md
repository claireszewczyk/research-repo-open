# Results: W6 seen-image matching (THINGS-EEG)

Pre-registration hash: `1bd704c1…6860a` (docs/00_hashes.txt). Data are OpenNeuro ds003825 (CC0), 20 subjects in two halves of 10. All numbers are in `results/` (`tables.md`, `secondary.md`, `summary.json`, `secondary.json`, `xsub.json`, per-subject JSON).

## Headline: NULL

Frozen UBM embeddings pick out the seen object well above chance, but clearly worse than the standard linear EEG decoder on the same channels, in both halves.

Primary metric is zero-shot top-5 among 200 held-out concepts, with predictions averaged over the 12 repeats of each test image. Chance is 0.025.

| | Half A | Half B |
|---|---|---|
| HAND32 (ERP bins + band power, ridge) | **0.114** | **0.099** |
| UBM\* = UBM-base, per-time regional tokens | 0.073 | 0.071 |
| PERM\* (same network, weights scrambled) | 0.058 | 0.058 |
| UBM\* − HAND32 (pre-registered bar +0.02) | **−0.041** (0/10 subjects above) | **−0.028** (4/10 above) |
| UBM\* − PERM\* | +0.015 (p = 0.064) | +0.013 (p = 0.12) |
| Shuffle null, 95th percentile (200 refits) | 0.031 | 0.031 |

Holm-corrected primary tests (8 p-values):
- **P1, UBM\* > HAND32: fails in both halves** (raw p = 0.9997 and 0.965).
- P2, UBM\* > PERM\*: fails (Holm p = 0.26 and 0.36).
- P3, UBM\* > shuffle null: passes (Holm p = 0.030 in both halves; p = 0.005 is the floor with 200 reps).
- P4, UBM\* > chance: passes (Holm p = 3e-5 and 0.005).

The mechanical call is NULL. The kill tests only apply to a passing result, so none can change the verdict; their numbers are below anyway.

## What the numbers say

- **The task works.** Every arm beat the shuffle null, including scrambled-weight UBM (p = 0.005 for all arms in both halves). HAND32 reaches 4–4.5x chance on 12-repeat averages and 2.1x chance on single trials (0.054 vs 0.025).
- **The handcrafted baseline wasn't weak here.** The wave's premise was "tasks where handcrafted baselines are weak". The standard time-binned ERP decoder is strong on this task, and UBM never caught it.
- **Pretraining adds a little.** UBM-base beat its scrambled copy by +0.013 to +0.015 on averaged trials (not significant at n = 10) and by +0.007 to +0.009 on single trials (p < 0.001 and p = 0.005, descriptive, uncorrected). That's the same size of pretrained signal this project keeps finding on other tasks.
- **Keeping spatial detail matters most for UBM.** In both sizes and both halves the order was regional tokens (0.07) > per-time channel mean (0.04–0.05) > token mean (0.04). The more UBM output is pooled across the scalp, the worse it does, which matches lessons v3 ("loses when the answer depends on where on the head").
- **Small ≈ base.** UBM-small-reg was 0.070 / 0.075 vs base 0.073 / 0.071.
- **UBM adds nothing on top of HAND.** UBM+HAND scored 0.074 / 0.081, below HAND32 alone (−0.040 and −0.018). See danger item 1: this arm used one shared ridge penalty.
- **All 63 channels didn't help HAND.** HAND63 was 0.009–0.011 below HAND32, consistent with frontal channels adding eye-movement noise.

## Kill tests and controls (reported for completeness)

- **K1, PERM matches UBM:** no. The UBM\* − PERM\* gap is +0.015 / +0.013 (above the 0.01 line), though not significant.
- **K2, spelling-only nonsense target:** UBM\* scored 0.029 / 0.028 and HAND32 0.033 / 0.025. HAND32 in half A was slightly above chance (p = 0.001), probably because concept names that share spelling often share meaning (for example "bracelet" variants or compound words). It's small, but see danger item 4.
- **K3, eye movements and blinks:** UBM-base minus HAND32 was −0.041 / −0.028 plain and −0.029 / −0.046 after regressing EOG proxies out. UBM stays behind under both treatments. HAND32 barely moved (0.105 / 0.114 after EOG regression), so eye signal wasn't what drove HAND's lead.
- **K4, a few subjects:** dropping the 2 subjects best for UBM leaves Δ at −0.049 / −0.039.
- **K5, temporal adjacency:** labelling each trial with its neighbour (±100 ms) puts every arm at chance on averaged trials (0.013–0.034) and single trials (0.021–0.027). Features are locked to the right image.
- **Hubness:** the most "popular" candidate appears in the top 5 for 19–25% of queries with HAND and UBM (13–14% with PERM), and about 40 of 200 candidates never make a top 5. This is similar across arms, so it doesn't explain the gap.

## Cross-subject secondary

Leave one subject out within each half, with each subject z-scored on all of their own trials (label-free):

| | Half A | Half B |
|---|---|---|
| HANDz (HAND32 z-scored per subject) | 0.068 (single trial 0.043) | 0.066 (0.043) |
| UBMz (UBM-base, per-time channel mean) | 0.041 (0.031) | 0.044 (0.031) |
| PERMz (same view) | 0.041 (0.028) | 0.041 (0.029) |

Training on the other 9 people still finds the object above chance. HAND keeps its lead across people, and UBM matches its scrambled copy on averaged trials, with a slight edge on single trials. (UBM\* uses the `reg` view; the cross-subject test used `pt` to fit in memory, as pre-registered.)

## Danger-ranked oddities (could be silently wrong first)

1. **UBM+HAND scored below HAND alone.** The concatenated arm used one ridge penalty for 640 HAND features and 6,144 UBM features, so the bigger block can drown the smaller one. A block-wise penalty or stacking might show a small complementary gain. That wasn't tested, so "UBM adds nothing to HAND" is weaker than "UBM alone loses to HAND".
2. **My reduction of UBM's tokens may understate it.** To fit the CPU budget I kept 4 regional channel means x 2 patches, not all 32 channels x 2 patches (about 49k features). Since UBM got better the more spatial detail it kept, the full channel-resolved readout is the obvious untested arm. The same goes for my continuous-stream windowing and 32-channel montage (both disclosed in the pre-registration). It would take a large gain to close a 3–4 point gap, but the direction isn't certain.
3. **Text targets, not images.** The pictures aren't in the dataset, so the target is the CLIP text embedding of the concept name. Low-level image confounds (luminance, colour, shape) weren't tested, and both arms could be decoding them through their correlation with concept meaning. This affects both arms, so it's unlikely to flip the comparison, but no claim here is about "images" in a pixel sense.
4. **The spelling-only target was slightly above chance for HAND in half A** (0.033 vs 0.025). This most likely reflects spelling–meaning overlap in concept names, but it means the target space isn't perfectly clean.
5. **Some subjects decode at or below chance with HAND** (for example sub-24 at 0.020 and sub-17 at 0.040), so half B has more variance (SD of Δ 0.043 vs 0.026). Using all 46 subjects would tighten the estimates but wouldn't plausibly change the sign.
6. **Deviations D1–D5** are speed and robustness fixes logged before the affected numbers were seen. D5 (the faster null) was made after the primary numbers were visible, but it reproduces the original null exactly.
