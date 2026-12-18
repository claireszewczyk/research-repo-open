# S3 retrieval vs the hardest handcrafted baseline: preregistration

Session S3, started 2026-12-18 ~03:35 UTC by the orchestrating session. Written and SHA-256-hashed into
`docs/00_hashes.txt` before any retrieval metric on real data, and uploaded to Drive before the analysis runs.
Before the hash, only these touched real data: (a) pre-flight reachability, channel and label checks (one unit per
lab; label counts only, below); (b) label-free feature caching (`code/build.py`, which reads no label except to
store it). No neighbour list, precision or score was computed on real data before the hash.
See `premortem.md` for the skeptic's and signal engineer's demands, boring twins and ranked failure modes.

## 1. Question
S2 confirmed label-free retrieval on 3 labs: other-person nearest neighbours in frozen UBM-base space share the
query's sleep stage or eye state more often than in the best handcrafted space. But a post-hoc arm that concatenated
HANDz with artifact features (ART) and amplitude/line-noise features (AMP) cut BOAS's lead to +0.023 (all stages) and
+0.012 (no Wake, CI includes 0). **Does UBM\* still beat the hardest label-free handcrafted arm, HAND+ART+AMP, on new
labs, both without Wake and with all states?**

## 2. Frozen choices (carried from W6/S2, NOT re-selected)
- **UBM\*** = UBM-base encoder (`universal_brain.load_encoder("base", device="eeg")` + `load_processor`),
  per-channel pooling (token means per channel, concatenated), z-scored per recording over ALL its windows, then
  global standardisation, cosine. Processor sees one whole recording; 8-s windows. Sleep: 30-s epoch = mean of three
  8-s windows at onset +0/11/22 s; UBM input low-passed 0.1–35 Hz (W6). Code copied unchanged from S2 `s2lib.py`.
- **PERM\*** = same pipeline, weights permuted within each tensor (torch generator seed 7).
- **HAND**: sleep = W6/S2 expert EEG-only sleep features; rest = W6/S2 general per-channel spectral/Hjorth + coherence.
- **ART**: S2 artifact twin unchanged (per EEG channel 30–45 Hz and 20–30 Hz log power, kurtosis, log max |step| at
  native rate, 0.3 Hz high-pass, no 35 Hz low-pass; frontal low-frequency power; each EOG channel 0.3–2 Hz and 2–8 Hz
  log power, log RMS, kurtosis). EOG: HMC E1-M2/E2-M2; ds007181 E1-M2/E2-M2; EESM19 EOGr-M1/EOGl-M2. Rest labs have
  no EOG channel, so ART uses the frontal EEG channels Fp1, Fp2, F7, F8 only.
- **AMP**: per channel log RMS + log line-noise (49–51 + 59–61 Hz) / 1–45 Hz power (W6/S2).
- **TIME**: hours (sleep) or minutes (rest) since start, and fraction of recording.
- Metric: macro precision@5 over other-subject neighbours (same-subject items never candidates). Also P@1, P@20, mAP.

## 3. The baseline to beat (new)
**HARD** = HAND, ART and AMP, each z-scored per recording over ALL its windows (label-free), concatenated.
**HARD\*** = oracle best, picked on the test data per lab and per analysis set (this favours the baseline), of:
`zcat` (concatenation then global standardisation = S2 `posthoc.py` definition), `zw32` (PCA-whitened to 32
components), `zw64` (PCA-whitened to 64). Reported alongside: HAND\* (oracle of raw/z/zw), ART\* (oracle of
raw/z/zw), AMP, TIME, PERM, UBM-base token-mean z, UBM per-channel raw, EMG (sleep, reported only).

## 4. Data (public, de-identified; pre-flight done)
| lab | dataset | licence | units (label-free list, `code/make_lists.py`) | windows | labels |
|---|---|---|---|---|---|
| HMC | HMC sleep, HF mirror `dronefreak/HMC-Sleep-Staging` (shards 3–5) | CC BY 4.0 (LICENSE.txt in mirror) | SN026–SN045 (20 nights; W6 used shards 0–2 = SN001–SN025) | every 3rd 30-s epoch | expert AASM stages W/N1/N2/N3/R |
| ZAN | ds007181 PSG (OpenNeuro S3) | CC0 | the 20 PSG nights after W6's first 20 (sub-23 … sub-45) | every 3rd 30-s epoch | expert stages W/N1/N2/N3/REM (`events.tsv` stage) |
| EESM | ds005185 EESM19 (OpenNeuro S3), scalp PSG part of night 1 (ses-001) | CC0 | all 20 subjects | every 3rd 30-s epoch | Scoring1 (scorer 1): 1 W, 2 REM, 3 N1, 4 N2, 5 N3; 6/7/8 → unscored |
| FRANCE | ds005305 resting state (OpenNeuro S3) | CC0 | first 40 subjects with a resting-state file | 8-s windows every 4 s, tiling the file | 30-s eyes-closed / eyes-open blocks inside ONE file (RS_EC / RS_EO markers); block = marker to next marker (cap 40 s) |
| CUBA | ds007823 (OpenNeuro S3) | CC0 (OpenNeuro) | first 40 subject ids, sorted (no identical files among all 173 EDFs, checked by S3 ETag) | 8-s windows every 4 s | eyes_closed / eyes_open markers inside ONE file; ONLY the alternating part is labelled (from the first eyes_open marker; blocks capped at 25 s); the 8-min eyes-closed opening is unlabelled but in z |

Window labels (rest): a window is labelled if it lies inside a block after a 2-s settling margin; otherwise
unlabelled (still used for per-recording z). Sleep channels: F4-M1, C3-M2, C4-M1, O2-M1 (EESM19 re-referenced from
average to these). Rest: the 19 10-20 channels (BioSemi A/B labels mapped to 10-20 for FRANCE, checked against its
electrodes.tsv; T3/T4/T5/T6 renamed T7/T8/P7/P8 for CUBA).
ds007181 is a zoster-neuralgia dataset and ds007823 a COVID-cohort dataset: only sleep-stage / eye-state labels are
used; no participants, phenotype or clinical file is read; nothing here is a clinical claim. Brain states only,
never person identity.

**Pre-flight label counts (one unit each):** HMC SN026 295 epochs kept, all scored (W 137, N1 13, N2 55, N3 43,
R 47); ZAN sub-23 315 (W 96, N1 48, N2 77, N3 67, REM 27); EESM sub-001 317 (314 scored: W 30, N1 28, N2 147, N3 53,
REM 56); FRANCE sub-001 74 windows (EC 32, EO 22, unlabelled 20); CUBA sub-CUCOV001 193 windows (EC 9, EO 8,
unlabelled 176).

## 5. Co-primary tests (one Holm family of 8 tests)
- **P-NW** (sleep labs HMC, ZAN, EESM; 3 tests): drop Wake from queries AND pile (N1/N2/N3/REM; z statistics still
  from all windows of the night). Δ = P@5(UBM\*) − P@5(HARD\*), HARD\* re-picked on this set.
- **P-ALL** (all 5 labs; 5 tests): every labelled window (all stages / both eye states). Δ = UBM\* − HARD\*.
- Each test: paired bootstrap over query subjects (2,000) → 95% CI and p_boot = P(Δ_b ≤ 0); within-subject
  label-permutation null with neighbour lists fixed (1,000 reps) → p_perm = (1 + #(Δ_perm ≥ Δ)) / 1001;
  p = max(p_boot, p_perm). Holm over the 8 p's.
- A lab **counts** on a co-primary iff Δ ≥ bar (P-NW +0.02, P-ALL +0.03) AND Holm p < 0.05 AND UBM\* − PERM\*
  bootstrap 95% CI lower bound > 0 (on that set).
- **Pass (before kills)** iff ≥ 2 of 3 sleep labs count on P-NW AND ≥ 3 of 5 labs count on P-ALL.

## 6. Kill tests (S2's set, run on every lab and every set; a lab with any kill on a set does not count on it)
- **K-PERM**: UBM\* − PERM\* CI lower bound ≤ 0 (inside the counting rule).
- **K-ART**: (a) ART\* P@5 ≥ UBM\* P@5 − 0.01; or (b) BOTH UBM\* and HARD\* residualised (least squares with
  intercept) on ARTz: bootstrap 95% CI lower bound of Δ ≤ 0. ART+AMP joint residualisation reported.
- **K-TIME**: TIME\* P@5 ≥ UBM\* P@5 − 0.01.
- **K-HUB**: CSLS (k = 10) re-scored Δ ≤ 0, or mutual-NN Δ ≤ 0. Hub skew reported.
- **K-STAGE**: any leave-one-class-out Δ ≤ 0.01 (P-ALL) or ≤ 0 (P-NW). Per-class Δ reported (the per-stage
  breakdown: is it all N1 or REM?).
- **K-LEN**: equal number of labelled windows per recording (the lab minimum; 5 seeded subsamples; retrieval re-run):
  mean Δ < the set's bar.
- **K-LOSO**: leave-one-subject-out (drop each query subject in turn): min Δ ≤ 0.
- Symmetric AMP residualisation of both arms, Spearman of per-subject Δ vs windows per recording, and share of
  subjects with Δ > 0 are reported.

## 7. Verdict rule
- **STRONG** = pass before kills AND still pass after kills (≥ 2 sleep labs on P-NW and ≥ 3 labs on P-ALL with no
  kill on that set).
- **KILLED** = pass before kills but not after.
- **WEAK** = otherwise, if one co-primary holds after kills (≥ 2 P-NW labs, or ≥ 3 P-ALL labs), or ≥ 2 lab-tests
  have a Holm-significant positive Δ that is below its bar.
- **NULL** = otherwise. **BLOCKED** = fewer than 3 sleep labs or no rest lab reach the analysis.

## 8. Power
Per-subject SD of the paired Δ vs the concatenated arm in S2 ≈ 0.04–0.05 → SE ≈ 0.010 (20 nights) and 0.007–0.008
(40 rest subjects). Worst Holm level 0.05/8 (z ≈ 2.5). P-NW: if the true Δ is +0.02 (bar), P(count) ≈ 0.3 per lab;
+0.03 → ≈ 0.7; +0.012 (S2 BOAS vs concat) → < 0.05. P-ALL: true +0.04 → ≈ 0.85 per lab (sleep), > 0.95 (rest);
+0.03 → ≈ 0.5. So a pass needs a real no-Wake effect of about +0.03, not the +0.012–0.021 S2 saw against the
concatenated arm. That is the point: this is a hard test by design.

## 9. Secondary (reported, no pass/fail)
- Full arm table (P@1/5/20, mAP for UBM/PERM/HARD, hub skew, per-class P@5) per lab and set.
- UBM\* vs HAND\* alone and vs ART\* alone, with CIs (the S2 comparison, on new labs).
- If time permits after the primaries: the ds003478 ↔ ds004148 eyes-closed/open cross-lab pair (S2 recipe, z per
  recording, pile from the other lab). Otherwise reported as not run.
- No auto-labelling / classifier comparisons (sister session S4's lane).

## 10. Predicted numbers (written before looking)
| | HMC | ZAN | EESM | FRANCE | CUBA |
|---|---|---|---|---|---|
| HARD\* P@5, ALL | 0.60 | 0.60 | 0.58 | 0.88 | 0.80 |
| UBM\* P@5, ALL | 0.63 | 0.635 | 0.61 | 0.92 | 0.83 |
| Δ P-ALL | +0.030 | +0.035 | +0.030 | +0.040 | +0.030 |
| Δ P-NW | +0.012 | +0.015 | +0.010 | — | — |
| ART\* P@5, ALL | 0.50 | 0.52 | 0.50 | 0.85 | 0.78 |
Prediction: **WEAK**. P-ALL counts in about 3 labs (FRANCE plus 1–2 sleep labs), so it may just hold. P-NW is
positive but below +0.02 or not Holm-significant in most sleep labs, so the co-primary pass fails. K-STAGE is the most
likely kill. Chance: 0.20 (sleep ALL), 0.25 (NW), 0.50 (rest).

## 11. Rules
Public, consented, de-identified data only; no re-identification; retrieval targets are brain states only; no
diagnosis claims; CPU only, encoder-only CC BY-NC weights, non-commercial; results only to Claire's Drive folder.
