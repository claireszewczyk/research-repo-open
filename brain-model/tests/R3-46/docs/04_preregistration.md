# R3-46 Pre-registration: trance channeling through a human sleep probe

Written 16 Dec 2026, 03:40 UTC, before any EEG signal file (.set/.fdt/.edf) from any dataset was downloaded.
Seen so far (metadata only): ds004040 README, dataset_description, one events.tsv and eeg.json, `code/trance_bids_export*.m`, `code/Cons-Incorp_levels.xlsx` (structure: ID 101-113, Day 1-2, Session 1-3, Unc, Cont; first 12 rows printed); ds006437 README, events.json, participants, one events.tsv, one channels.tsv; ds005555 README, one events.tsv/json, one channels.tsv; ds006695 README and one channels.tsv. No outputs of the parallel hypnosis session (round 2 #89) were read.

This is a test of what the EEG looks like to a probe trained on human sleep. It makes no claim about what mediums experience, about channeled content, or about whether channeling is "real".

## 0. Changes to the brief made before data (also in 05_deviations.md)

- **D1 Montage.** The brief asks for Fp1, Fp2, Fz, Cz, Pz, O1, O2, T7 on both sides. BOAS PSG (ds005555) only has F3, F4, C3, C4, O1, O2. The probe therefore uses those **6 channels**, which exist in ds004040 and ds006437 (Biosemi 64, 10-20 names). All three sets are re-referenced to the common average of these 6 channels.
- **D2 Ratings mapping not confirmed.** `trance_bids_export.m` builds sub-IDs from the original BDF file names (characters 5-6 of the file name) and never mentions IDs 101-113 or the ratings sheet. The mapping cannot be confirmed, so **P2 is dropped as a confirmatory test**. It is run only as a labelled exploratory analysis under the assumed mapping ID 10k -> sub-0k, Day -> ses, Session s -> trance block s, and plays no part in the verdict.
- **D3 Eyes state not confirmed.** The README doesn't state it and the paper host (ncbi.nlm.nih.gov, f1000research.com) is blocked here. So the alpha restriction below is applied as a required sensitivity analysis.
- **D4 Robustness set.** ds006695 releases only the 3-electrode forehead patch (FP1-AFz, FP2-AFz, FF), which shares no channel with the 6-ch montage. It can't serve as a robustness set for this probe. Dropped; reported in 05.

## 1. Data

- **Primary:** OpenNeuro ds004040 (CC0), 13 mediums x 2 sessions, Biosemi 64 at 512 Hz. Blocks from events `trance{1,2,3}_start/end`, `rest{1,2,3}_start/end`.
- **Second:** OpenNeuro ds006437 LIGHT (CC0), 9 people, sessions 1, 4, 8 have EEG. **Trance window** = `D_pressed` (descend stairs, "going deeper") to `A_pressed` (ascend / return). If `D_pressed` is missing, use the first of `P_pressed`/`S_pressed` after `I_pressed`; if `A_pressed` is missing, use `F_pressed`. **Baseline** = the same session's `task-baselineN` recording (5 min). Exploratory only: induction window `I_pressed` to the trance start. Fallback ds004572 only if fewer than 5 ds006437 people yield both windows.
- **Human probe training:** ds005555 BOAS, `acq-psg` EDF, channels PSG_F3, PSG_F4, PSG_C3, PSG_C4, PSG_O1, PSG_O2, labels `stage_hum` (never `stage_ai`).
  - **Code map check (before any trance data are touched):** the integer codes are mapped to W/N1/N2/N3/REM using the standard Bitbrain coding (0 W, 1 N1, 2 N2, 3 N3, 4 REM) **only if** a physiology check on the training set agrees: EMG RMS highest for the W code, lowest or second lowest for the REM code, delta (0.5-4 Hz) power highest for the N3 code. If it disagrees, the mapping is set by that check and logged in 05. Any other code (e.g. unscored) is dropped.
  - **Split:** by unique participant (`pid` in participants.tsv), 80% train / 20% held-out, seed 7.
  - **Windows:** three non-overlapping 8-s windows per 30-s epoch (3-11, 11-19, 19-27 s), stage = epoch label. At most 100 windows per stage per recording, sampled with seed 7. Recordings with a flat (SD < 0.5 uV) channel are dropped.

## 2. Features and probes

- Preprocessing: pick the 6 channels, average-reference, then `universal_brain.load_processor("small", device="eeg")` (resample to 200 Hz, notch, low-pass) on 8-s windows.
- **UBM:** frozen `load_encoder("small", device="eeg")`; tokens (w, 16 x 6, 384) are averaged over the 16 time tokens per channel and concatenated -> 2304-dim vector.
- **PERM:** the same encoder with weights permuted within each parameter tensor (torch generator seed 7), re-embedded, probe retrained.
- **HAND:** per channel on the same 200-Hz windows: log band power delta 1-4, theta 4-8, alpha 8-12, sigma 12-16, beta 16-30, gamma 30-45 Hz (Welch, 2-s segments); 1/f slope (log-log linear fit 2-40 Hz); Hjorth activity (log), mobility, complexity; log line length. 11 x 6 = 66 features.
- **Probe:** StandardScaler + multinomial logistic regression (C = 1.0, class_weight balanced, max_iter 2000), 5 classes W/N1/N2/N3/REM. Same recipe for UBM, PERM and HAND.
- **Score per window:** P(N1) + P(REM). Per-block score = mean over that block's kept windows.

## 3. Gate K5 (human validity) — checked first

Held-out-human wake-vs-NREM AUC, using 1 - P(W) as the score, W vs {N1, N2, N3} windows. **UBM AUC < 0.85 -> stop**, report, no trance analysis. HAND and PERM AUCs are reported alongside.

## 4. Trance windows

- 8-s non-overlapping windows inside each block, dropping the first and last 15 s.
- Flat-channel screen per session (SD < 0.5 uV over the session on any of the 6 channels -> session dropped, logged).
- **Muscle/speech gate (primary):** per window, log mean 30-45 Hz power over the 6 channels (raw 512-Hz signal, Welch). Drop windows above that medium's rest-block 95th percentile (both sessions' rest windows pooled). Windows lost per condition are reported.
- **Strict gate (K2):** same, at the 80th percentile.
- **Alpha restriction (twin 1, required):** keep windows where mean O1/O2 alpha-peak ratio (8-12 Hz mean PSD divided by the mean PSD of 4-7 and 13-20 Hz) is >= 1.5, in both conditions.
- Line-noise proxy per block: log 59-61 Hz power (raw signal, before notch), averaged over the 6 channels and the block's windows.

## 5. Tests

**P1 (confirmatory).** Per medium: d = mean over sessions of (mean trance block score - mean rest block score). One-sided Wilcoxon signed-rank, d > 0, **p < 0.01**, n = 13 (fewer if sessions drop; mediums with no usable session are dropped and the n is reported). **AND** d_UBM exceeds d_HAND and d_PERM: paired bootstrap over mediums (10,000 resamples, seed 7) of mean(d_UBM - d_HAND) and mean(d_UBM - d_PERM); each 95% percentile CI must exclude 0 on the positive side.

**P2 (dropped, exploratory only; see D2).** Within-medium Spearman between trance-block Unc and block score (assumed mapping), Fisher-z pooled, reported with that label.

**P3 (second set).** Per person: mean over sessions of (trance-window score - baseline score). Same sign as P1's median d is the prediction. Report the sign of the median and a two-sided Wilcoxon (n = 9). Same gate rule (95th percentile of that person's baseline windows).

**Shuffled null.** Within each session, every way to label 3 of the 6 blocks as trance (20 per session) is equally likely; draw one per session independently, recompute mean d over mediums, 10,000 draws (seed 7). p = share of draws >= observed. Reported, not a verdict criterion.

## 6. Boring twins

1. **Eyes / alpha:** HAND contains alpha power (P1 requires beating HAND) and the alpha-restricted analysis must keep d > 0 with one-sided Wilcoxon p < 0.05.
2. **Speech / muscle:** primary gate, plus the strict 80th-percentile gate (K2).
3. **Time on task:** linear mixed model on block scores: score ~ condition + block_index (1-6, position in session) + line_noise, random intercept per medium and variance component for session within medium (statsmodels MixedLM, REML). The condition coefficient must stay > 0 with p < 0.05 (K3).
4. **Ordinary drowsiness:** drowsy-wake reference = human W windows (all recordings) in the top 10% of UBM P(N1). Logistic regression (same recipe, binary) on UBM features, trance windows vs drowsy-wake windows, 5-fold CV with mediums and human recordings each split across folds (GroupKFold). Twin 4 is ruled out only if AUC >= 0.6. Device-shift guard: the same AUC is computed for rest windows vs drowsy-wake. If the rest AUC is also >= 0.9, the twin test is called uninformative (devices differ) and the verdict is capped at WEAK. Descriptive: cosine between the mean (trance - rest) UBM feature difference and the mean (drowsy-W - other-W) difference.
5. **Electrode drying:** line_noise in the mixed model.

## 7. Kill tests

- K1: mean d_HAND >= mean d_UBM -> at most WEAK.
- K2: under the strict gate, d_UBM not > 0 at one-sided p < 0.05 -> speech artefact, KILLED.
- K3: condition coefficient in the mixed model p >= 0.05 or sign <= 0 -> NULL.
- K4: leave-one-medium-out mean d changes sign for any left-out medium -> NULL.
- K5: held-out human wake-vs-NREM AUC < 0.85 -> stop.
- K6: P3 median sign opposite to P1 -> reported as non-generalising (caps at WEAK).

## 8. Verdict rules

- **KILLED:** K2 fails.
- **NULL:** P1 Wilcoxon not met (p >= 0.01 or d <= 0), or K3, or K4 fails.
- **STRONG:** P1 fully met (Wilcoxon and both bootstrap CIs), K1-K6 pass, alpha-restricted analysis passes, twin 4 passes and isn't uninformative.
- **WEAK:** P1 Wilcoxon met but any of: bootstrap vs HAND/PERM fails, K1, alpha restriction fails, twin 4 fails or is uninformative, K6.
- If K5 fails: STOPPED (no verdict on the hypothesis).

## 9. Time box

Overnight, 8 h. Freeze analysis code at hour 6. Anything not run by then is reported as not run.
