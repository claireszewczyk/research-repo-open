# S4 cross-lab auto-labelling of sleep: preregistration

Session S4, started 2026-12-18 ~03:20 UTC by the orchestrating session (session_017BsfUzoojW3P1R3VBX2hDa). This file
is SHA-256-hashed into `docs/00_hashes.txt` and uploaded to Drive before any κ, prediction or neighbour list exists on
real data. Before the hash, only these touched real data: (a) label-free feature caching (`code/build.py`, which stores
labels but uses none), and (b) the pre-flight in §3 (per-lab epoch and label counts only). The skeptics' demands, boring
twins and ranked failure modes are in `premortem.md`.

## 1. Question
You have a labelled sleep archive from some labs and a new, unlabelled recording from a different lab. Does
nearest-neighbour labelling in frozen UBM space (no training) stage the new lab's nights better than the usual
supervised handcrafted classifiers trained on the same archive? S2 saw κ 0.69 vs 0.53 (Surrey→BOAS, kNN-UBM vs
LR-HANDz), post hoc, one pair, no domain adaptation.

## 2. Frozen choices (carried from S2/W6, NOT re-selected)
- **UBM\*** = UBM-base encoder (`universal_brain.load_encoder("base", device="eeg")` + `load_processor`), per-channel
  pooling (token means per channel, concatenated: 4 × 768), z-scored per night over ALL its kept epochs, then global
  standardisation, cosine. Processor sees the whole night. Sleep epoch = mean of three 8-s windows at onset +0/11/22 s.
  UBM input 0.1-35 Hz. Every 3rd 30-s epoch lying fully inside the recording (W6/S2 stride).
- **PERM\*** = same, weights permuted within each tensor (torch generator seed 7).
- **HAND** = W6/S2 sleep HAND unchanged (EEG only; per channel: band powers, relative powers, ratios, SEF50/90/95,
  spectral entropy, Hjorth, line length, skew, kurtosis, spindle count, slow-wave count/p2p; 31 × 4 = 124).
  **HANDz** = per-night z (S2: HANDz won every lab).
- **ART** = S2 ART twin, harmonised to ONE EOG channel (left EOG / E1) in every lab: per EEG channel 30-45 Hz and
  20-30 Hz log power, kurtosis, log max |step|; F4 log 0.3-2 Hz and relative 0.3-2 Hz; EOG1 log 0.3-2 Hz, 2-8 Hz,
  log RMS, kurtosis (22 features). **AMP** = W6 twin (per-channel log RMS, log line-noise ratio; 8). All per-night z.
- Global standardisation (mean/SD per column) is fitted on the ARCHIVE's windows only and applied to the target.

## 3. Data (public, de-identified; licences recorded)
| lab | source | licence | nights (label-free list, `code/make_lists.py`) | labels |
|---|---|---|---|---|
| BOAS | OpenNeuro ds005555 (Bitbrain), PSG | CC0 | first night of persons ranked 26-41 by `pid` (16; disjoint from S2's 25) | `stage_hum` (human consensus) W/N1/N2/N3/REM; other → unscored |
| SURREY | OpenNeuro ds005207 (Surrey cEEGrid study), PSG | CC0 | all 19 nights with PSG EDF + PSG sleep profile (same as S2) | PSG sleep profile; N4 → N3 |
| ZAN | OpenNeuro ds007181 (PSG of a zoster-associated-neuralgia study) | CC0 | first 16 subjects (sorted) with PSG EDF + events, excluding sub-51 (truncated, W3 D4) | events `stage`, 3-scorer majority |
| HMC | Hugging Face mirror `dronefreak/HMC-Sleep-Staging` of the Haaglanden Medisch Centrum database | CC BY 4.0 (mirror `original/LICENSE.txt`) | first 16 recordings by id in HF shards 0-1 (SN001-SN017, SN014 absent) | AASM W/N1/N2/N3/R |

Channels: F4, C3, C4, O2 (mastoid-referenced in every lab). EOG1 is used only in ART and the "with EOG" condition.
Everything is resampled to 256 Hz. ds007181 and HMC are clinical cohorts. Only sleep stages are used, and no
participant, clinical or demographic file is read beyond BOAS `participants.tsv`'s `pid` (to pick one night per
person). There is no diagnosis or clinical claim and no person matching. HMC was the W6 development set on which UBM\*
was chosen, and ZAN was a W6 test set (see premortem §4.6).

**Pre-flight (filled before hashing; counts only):** see §12.

## 4. Arms (no target label anywhere)
Archive = all labelled epochs of the archive nights (pile/training set). Target = all labelled epochs of the target
nights (scored). Classes: AASM 5 stages.
- **kNN-UBM\***: cosine k = 10, S2 majority vote (ties → lowest class index). Reported: k = 5, k = 20,
  distance-weighted (cosine weights), CSLS re-ranked.
- **kNN-PERM\***, **kNN-HANDz**, **kNN-HAND+ART+AMP** (z blocks concatenated column-wise): same vote.
- **Supervised on the archive** (HANDz): logistic regression (C = 1, class-balanced, lbfgs, max_iter 2000) and LightGBM
  (200 trees, class-balanced, defaults, seed 0), each **with and without CORAL** (Sun et al. 2016: archive features
  re-coloured to the target lab's feature covariance, both + I; target covariance from ALL target-lab windows,
  label-free). **BEST_SUP** = the best κ of these four per target lab (picked on the test data, which favours HAND).
- Reported: LR on UBM\*, LR on HANDz+UBM\*; the same four supervised variants on HANDz+ART+AMP (used in K-ART);
  EM-prior-adapted versions (used in K-PRIOR); "with EOG" condition (kNN-UBM\*+EOG1 block and the four supervised
  variants on HANDz+EOG1; for kNN the UBM and EOG blocks are each row-L2-normalised and concatenated with equal
  weight).

## 5. Primary test: L0 (no target labels), leave-one-lab-out (archive = the other 3 labs)
Per target lab: **Δ = κ(kNN-UBM\*) − κ(BEST_SUP)**, Cohen's κ pooled over the target lab's labelled epochs.
- Night bootstrap over target nights (2,000; BEST_SUP fixed at its full-sample identity) → 95% CI, p_boot = P(Δ_b ≤ 0).
- Paired night-wise arm-swap permutation (1,000) → p_swap = (1 + #(Δ_perm ≥ Δ))/1001. p = max(p_boot, p_swap).
- Holm over the 4 target labs.
- Label-permutation null for kNN-UBM\*: archive labels permuted within each archive night (composition kept),
  neighbour lists fixed, 1,000 reps → p_label = (1 + #(κ_null ≥ κ))/1001.
- kNN-UBM\* − kNN-PERM\*: night-bootstrap CI.
- **Lab passes** iff Δ ≥ +0.05 AND Holm p < 0.05 AND p_label < 0.05 AND the kNN-UBM\* − kNN-PERM\* CI lower bound > 0.
- **Primary pass** iff ≥ 3 of the 4 target labs pass.

## 6. Kill tests (a target lab with any kill does not count as passing after kills)
- **K-PERM**: inside the pass rule.
- **K-PRIOR** (lab-specific stage priors): fires if (a) the source-prior classifier (labels drawn from the archive's
  stage distribution, 200 draws) has κ ≥ κ(kNN-UBM\*) − 0.05, or (b) κ(kNN-UBM\*) − κ(best of the 4 supervised
  variants after EM prior adaptation; balanced training ⇒ uniform training prior) has a night-bootstrap CI lower
  bound ≤ 0.
- **K-ART**: κ(kNN-UBM\*) − κ(best of the 4 supervised variants on HANDz+ART+AMP): CI lower bound ≤ 0 → kill.
- **K-WAKE**: redo L0 LOLO 4-class (Wake removed from the archive pile/training and from target scoring; all arms
  refitted): Δ_noW = κ4(kNN-UBM\*) − κ4(BEST_SUP4): CI lower bound ≤ 0 → kill. Per-stage F1 (5-class) reported.
- **K-HUB**: CSLS kNN-UBM\* (archive-item penalty = mean cosine to its 10 nearest target-lab windows, all windows)
  κ − κ(BEST_SUP) ≤ 0 → kill. k-occurrence skew reported.
- **K-SOURCE** (one lab pair driving it): for each target, the three two-lab archives (drop one source lab):
  Δ ≤ 0 in ≥ 2 of 3 → kill.
- **K-CHANNEL**: C4 only (UBM-base re-embedded from C4 alone; HAND's 31 C4 columns; BEST_SUP over the 4 variants on
  HAND-C4): Δ_C4 ≤ 0 → kill.
- **Pairs condition** (overall): in the 12 ordered single-lab pairs (source → target, L0), Δ > 0 in ≥ 7 of 12.
  Otherwise STRONG is not allowed.

## 7. Verdict rule
- STRONG = ≥ 3 labs pass before AND after kills AND pairs condition.
- KILLED = ≥ 3 labs pass before kills, but < 3 after kills or the pairs condition fails.
- WEAK = 1-2 labs pass after kills, or ≥ 3 labs show a Holm-significant positive Δ below +0.05.
- NULL = otherwise.
- BLOCKED = data unreachable (not the case at pre-flight).

## 8. Power
The per-night SD of paired Δκ is expected to be ≈ 0.06-0.08 (κ per night varies about 0.1; the arms are correlated).
With 16-19 target nights, SE ≈ 0.015-0.02. At Holm level 0.05/4 (z ≈ 2.5): if the true Δ = +0.10, P(pass) ≈ 0.95+ per
lab. If the true Δ = +0.07, P(Δobs ≥ 0.05 and significant) ≈ 0.75. If the true Δ = +0.05, it is a coin flip. S2's
single pair (+0.15 vs an unadapted LR) would pass easily if it generalised against the adapted, oracle-picked
comparator.

## 9. Secondary (reported, no pass/fail)
- **L1, L3, L10 curves**: n labelled TARGET nights drawn at random (10 draws per level, seeded) and added to the LOLO
  archive; scored on the remaining target nights. Arms: kNN-UBM\*, kNN-HANDz, LR/LightGBM ± CORAL on HANDz
  (BEST_SUP per draw). Report mean ± SD κ, mean Δ, share of draws with kNN-UBM\* ahead, and the level at which
  supervised catches up.
- 12 ordered pairs (all main arms). k = 5/20, distance-weighted. LR-UBM\*, LR-HANDz+UBM\*. "With EOG" condition.
  Per-stage F1, confusion matrices, predicted vs true stage distributions. Lab-ID balanced accuracy (4-fold by night,
  LR) for UBM\*, PERM\*, HANDz.

## 10. Predicted numbers (written before looking)
| | BOAS | SURREY | ZAN | HMC |
|---|---|---|---|---|
| κ kNN-UBM\* (L0 LOLO) | 0.62 | 0.66 | 0.60 | 0.62 |
| κ BEST_SUP | 0.62 | 0.64 | 0.62 | 0.62 |
| Δ | 0.00 | +0.02 | −0.02 | 0.00 |
| κ kNN-PERM\* | 0.45 | 0.48 | 0.42 | 0.45 |
| Δ_noW (4-class) | −0.02 | 0.00 | −0.03 | −0.01 |

Prediction: **NULL.** kNN-UBM\* is roughly level with the best adapted supervised classifier, and supervised
pulls ahead by L3.

## 11. Rules
Public, consented, de-identified data only; no re-identification; labels are sleep stages only; no diagnosis claims;
CPU only, encoder-only CC BY-NC weights, non-commercial; results only to Claire's Drive folder.

## 12. Pre-flight (counts only, filled before the hash)
Units built at hash time: boas 6, surrey 1, zan 1, hmc 7. Per-lab checks (counts only; no metric):
- boas sub-49: 301 kept epochs, unscored 0, W/N1/N2/N3/REM = 30/8/199/7/57; UBM ch 3072, C4 768, HAND 124, ART 22 (EOG1_lf0.3_2, EOG1_b2_8, EOG1_logrms, EOG1_kurt), rec 7.5 h
- boas sub-51: 299 kept epochs, unscored 0, W/N1/N2/N3/REM = 20/3/174/29/73; UBM ch 3072, C4 768, HAND 124, ART 22 (EOG1_lf0.3_2, EOG1_b2_8, EOG1_logrms, EOG1_kurt), rec 7.5 h
- surrey sub-001: 478 kept epochs, unscored 0, W/N1/N2/N3/REM = 223/39/132/50/34; UBM ch 3072, C4 768, HAND 124, ART 22 (EOG1_lf0.3_2, EOG1_b2_8, EOG1_logrms, EOG1_kurt), rec 12.0 h
- zan sub-02: 345 kept epochs, unscored 0, W/N1/N2/N3/REM = 15/50/189/37/54; UBM ch 3072, C4 768, HAND 124, ART 22 (EOG1_lf0.3_2, EOG1_b2_8, EOG1_logrms, EOG1_kurt), rec 8.6 h
- hmc SN001: 285 kept epochs, unscored 0, W/N1/N2/N3/REM = 50/36/144/7/48; UBM ch 3072, C4 768, HAND 124, ART 22 (EOG1_lf0.3_2, EOG1_b2_8, EOG1_logrms, EOG1_kurt), rec 7.1 h
- hmc SN002: 286 kept epochs, unscored 0, W/N1/N2/N3/REM = 30/20/102/76/58; UBM ch 3072, C4 768, HAND 124, ART 22 (EOG1_lf0.3_2, EOG1_b2_8, EOG1_logrms, EOG1_kurt), rec 7.1 h
All four loaders work, all five stages are present in each lab's first units, and the feature dimensions match across labs (ART 22 everywhere).
