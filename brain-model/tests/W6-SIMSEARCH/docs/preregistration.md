# W6 label-free similarity search — preregistration

Session: wave 6, "new direction 3: tasks where handcrafted baselines are weak". Written 2026-12-17 before any retrieval
metric was computed on real data. Feature/embedding caching (label-free, no fitting) was started before this file was
hashed, to save wall time; no label was read by any code before the hash except the pre-flight label *counts* below.

## Question
With NO training at all: take an 8-s / 30-s moment of EEG, find its nearest neighbours (cosine) in a pile of OTHER
people's recordings from the same dataset. Do the neighbours share the query's brain state more often with frozen UBM
embeddings than with handcrafted features (HAND)? Labels are used only to score neighbours.

## 1. What a skeptical foundation-model reviewer and an artifact-hunting signal engineer insist on (folded in)
* Reviewer: the comparison must be against the *best* label-free HAND variant, not a straw man → HAND gets an oracle:
  the best of {HAND, HANDz, HANDz-whitened} is chosen **per dataset** on the test data itself, while the UBM variant is
  chosen once on D1 and frozen. D1 (the selection set) does not count toward the primary pass.
* Reviewer: scrambled-weight control for every UBM arm (PERM small/base, every pooling and normalisation).
* Reviewer: group-wise evaluation only: neighbours from the query's own subject are excluded; bootstrap over subjects.
* Reviewer: hubness can inflate kNN accuracy in high-dimensional embeddings → report k-occurrence skew, re-score with
  CSLS and mutual-NN.
* Engineer: overall amplitude, gain and line noise make "similar" recordings → AMP twin (log RMS + line-noise ratio per
  channel) as an arm, and UBM residualised on AMP as a kill test.
* Engineer: EOG/EMG absorb sleep gains → HAND and UBM see exactly the same EEG channels (sleep: F4, C3, C4, O2; no EOG,
  no EMG); both see the same time span (30-s sleep epoch: HAND on 30 s, UBM = mean of three 8-s windows at 0/11/22 s).
* Engineer: per-recording normalisation must be label-free → z statistics use ALL windows of the z-unit (sleep:
  the whole night's label-free 1-in-3 epoch subsample, including unscored epochs; ds004148: all 5 task files of the
  subject's session 1; ds004362: all three runs of the subject). Never a label-balanced sample.
* Engineer: process each recording separately (UBM processor sees one whole recording at a time).

## 2. Data (all public, de-identified; pre-flight done: reachable, readable, labels present)
| id | dataset | source / licence | units | windows | label | z-unit |
|---|---|---|---|---|---|---|
| D1 (selection) | HMC sleep | HF `dronefreak/HMC-Sleep-Staging` (CC BY 4.0), shards 0-2 | 24 nights | every 3rd 30-s epoch | W/N1/N2/N3/REM | night |
| D2 | ds007181 PSG sleep (zoster-neuralgia cohort) | OpenNeuro S3, CC0 | first 20 subjects with PSG | every 3rd 30-s epoch | W/N1/N2/N3/REM | night |
| D3 | ds004148 eyes closed vs eyes open | OpenNeuro S3, CC0 | 40 subjects, session 1 | non-overlapping 8 s from 10 s | EC/EO | subject (5 files) |
| D4 | ds004362 (EEGMMI) motor imagery left vs right fist | OpenNeuro S3, CC0 | 50 subjects, runs 4/8/12 | 8 s from cue onset | L/R | subject (3 runs) |
| D5 | ds004148 resting EO vs mental arithmetic vs memory vs music (task vs rest) | as D3 | 40 subjects | as D3 | 4 states | subject (5 files) |

Channels: sleep F4,C3,C4,O2 (mastoid-referenced); ds004148 19 10-20 channels; ds004362 21 sensorimotor channels.
Known traps (known_bad_v3): ds004148 has one class per file, so recording identity carries the label → handled by the
other-subject rule and subject-level (not file-level) z. D3 and D5 share subjects and lab (not independent; reported).
States only — subject identity is never a retrieval target.

## 3. Arms (no labels anywhere)
Bases: HAND (sleep: W3 expert EEG features per channel; others: W4/CHECK general per-channel spectral/Hjorth +
coherence), AMP (twin), UBM {small, base} × {TM token-mean (D), CH per-channel token-means concatenated (C·D)},
PERM {small, base} × {TM, CH}.
Transforms for every base: raw (pile-level feature standardisation), z (unit z, then cosine), zw (unit z, then PCA
whitening to 32 components fitted on the pooled pile, label-free). Distance: cosine.

## 4. Metrics
Per query: precision@k (k = 1, 5, 20) of other-subject neighbours; average precision over the full other-subject
ranking. Macro-average over classes (mean of per-class means). Primary metric: macro P@5.

## 5. Hypotheses
H1 (primary): the frozen best label-free UBM variant beats the best label-free HAND variant by ≥ +0.03 macro P@5 in at
least 3 of the 4 held-out datasets (D2–D5).
H2: UBM > PERM (same variant) wherever H1 holds.
H3 (secondary, expected to fail): the advantage survives cross-lab retrieval (HMC ↔ ds007181).

## 6. Pre-registered selection rule
UBM* = argmax over the 12 real-UBM variants {small, base} × {TM, CH} × {raw, z, zw} of D1 macro P@5 (ties → first in
that order). Frozen for D2–D5. PERM* = same variant with permuted weights. HAND*_d = best of {raw, z, zw} on dataset d
(oracle for the baseline). AMP*_d likewise.

## 7. Primary test (per held-out dataset), Holm across the 4
Δ = macroP@5(UBM*) − macroP@5(HAND*_d).
* paired bootstrap over query subjects (2000) → 95% CI, p_boot = P(Δ_b ≤ 0)
* within-subject label-permutation null (200 reps; neighbour lists fixed) → p_perm = (1 + #(Δ_perm ≥ Δ))/201
* p = max(p_boot, p_perm); Holm over D2–D5
* dataset passes iff Δ ≥ 0.03 AND p_Holm < 0.05 AND UBM* − PERM* bootstrap 95% CI lower bound > 0.
Also reported: global label-shuffle chance level (200 reps) of UBM* and HAND*.

Verdict rule: STRONG = ≥ 3 of 4 pass after kill tests. WEAK = 1–2 pass, or ≥ 3 show a Holm-significant positive Δ that
is < 0.03. NULL = otherwise. KILLED = ≥ 3 passed before kill tests but fewer than 3 after.

## 8. Second-dataset test
Built in: the variant is selected on D1 (HMC sleep) and tested on a second sleep dataset from another lab (D2) plus
three non-sleep datasets.

## 9. Kill tests (applied to each passing dataset)
* K1 PERM: UBM*−PERM* CI lower bound ≤ 0 → dataset does not pass.
* K2 amplitude/line noise: AMP* ≥ UBM*, or UBM* residualised on AMP (least squares, same transform, label-free) gives
  Δ < 0.03 → dataset killed.
* K3 one class: leave-one-class-out Δ (mean of per-class Δ over the remaining classes) ≤ 0.01 for any class → killed.
  One dataset driving it is covered by the 3-of-4 rule.
* K4 hubness: CSLS (k = 10) re-scored Δ ≤ 0 → killed. k-occurrence skew (N5) and mutual-NN Δ reported.

## 10. Power
Assume per-subject SD of the paired Δ ≈ 0.05 (typical of earlier per-subject spreads). SE ≈ 0.011 (D2, 20 subj),
0.008 (D3/D5, 40), 0.007 (D4, 50). Worst Holm level 0.0125 (z = 2.24). If the true Δ = 0.05: per-dataset power for
"Δ_obs ≥ 0.03 and significant" ≈ 0.96 (D2) to > 0.99 (others) → P(≥ 3 of 4) > 0.95. If the true Δ = 0.03 (exactly at
the bar): ≈ 0.5 per dataset → P(≥ 3 of 4) ≈ 0.3. So the test can detect a real +0.05 advantage but is a coin flip at
+0.03. Observed SEs will be reported.

## 11. Secondary analyses (reported, no pass/fail)
* Cross-lab sleep retrieval HMC → ds007181 and back (z and zw transforms; PCA fitted on the union).
* Effect of z-scoring and whitening: full arm × transform table for every dataset (P@1/5/20, mAP, hubness).
* "Find odd recordings": pre-flight found no bad-recording / bad-channel flags in channels.tsv or scans.tsv of D2–D5
  (no status column) and none in the HMC mirror → not applicable; reported as such.
* Per-class P@5.

## 12. Predicted numbers (written before looking)
| | D1 HMC | D2 ds007181 | D3 EC/EO | D4 MI L/R | D5 4-state |
|---|---|---|---|---|---|
| HAND* macro P@5 | 0.55 | 0.50 | 0.80 | 0.51 | 0.32 |
| UBM* macro P@5 | 0.57 | 0.51 | 0.78 | 0.51 | 0.31 |
| Δ | +0.02 | +0.01 | −0.02 | 0.00 | −0.01 |
Prediction: NULL (0 of 4 pass). UBM > PERM on sleep and eyes; z-scoring helps every arm; cross-lab sleep worse than
within-lab for every arm. Chance: 0.20 (sleep), 0.50 (D3, D4), 0.25 (D5).

## 13. Not done (scope)
No classifier is trained (label-free design), so the "linear probe and tuned GBM" rule does not apply. Not redone:
any registry_v3 test; this is retrieval, not the W4 label-efficiency learning curve.
