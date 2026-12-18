# W2-1 pre-registration: does a frozen human-EEG model hear reef health better than reef acousticians' features?

Written 16 Dec 2026 (UTC), before any MARRS audio, any SurfPerch embedding row (beyond one schema read) or any Moreton audio was downloaded in this session. The SHA-256 of this file and of `work/selected_shards.csv` go into `docs/00_hashes.txt` before any download. Any later change goes in `docs/deviations.md` before the relevant result is computed.

## 0. Disclosure (read this first)

- **This idea was already run today as R3-1** ("R3-1 reef soundscapes", same Drive parent, NULL). I read its README, verdict, data, methods and deviations docs and its embedding/extraction code before writing this. I did **not** read its results CSVs or results doc. I know its headline numbers (UBM 0.650, HAND 0.637, PERM 0.688 pooled LOCO site AUC; p = 0.095; Moreton 0.49; restored = healthy) and its date-block flag. This run is an **independent replication and audit with new analysis code**, plus the W2 additions: a stronger HAND, UBM+HAND vs HAND, Holm correction, date matching, a domain-model arm (SurfPerch), a positive control and a phase-randomisation kill test. My envelope route and UBM harness deliberately follow R3-1/round 1 conventions so the two runs are comparable.
- Metadata seen before hashing: the HF file tree; parquet footers (row-group min/max of `filename`, i.e. site, date and time ranges); the MARRS card; the Moreton file list and card; the SurfPerch schema (`filename`, `window_start`, `embedding[1280]`) and the row count for mexico_H1. No audio, no embeddings values, no label-outcome association.
- **Data check (wave-1 lesson):** both datasets are reachable and carry the labels. MARRS labels are in the config names (`raw_<country>_<H|D|R|N><k>`), and footer filenames confirm site prefixes match configs (0 mismatches over 5,761 row groups). Moreton labels are folder names (`healthy/myora_*`, `degraded/goat_*`). No dataset swap.
- Round 1's `code/common.py` zip (6.9 MB) could not be pulled into the container: the Drive connector returns file bytes inline, which is too large. The PERM control and the UBM harness are re-implemented to the documented round 1/R3 convention (each weight tensor permuted with seed 7; MNE Raw with 10-20 names; per-window, per-channel median/MAD scaling to 20 µV; the library's own processor; token mean+SD).

## 1. Hypotheses

- **H1 (primary, idea #1).** On leave-one-country-out (LOCO) site-level prediction of healthy (H) vs degraded (D) reefs, frozen UBM features (route B) give a higher within-country AUC than the strongest handcrafted set (HAND-MAX).
- **H1b.** UBM adds to HAND-MAX: UBM+HAND-MAX > HAND-MAX.
- **H1c.** UBM beats its own scrambled-weight twin: UBM > PERM.
- **H0-gate.** UBM's LOCO within-country AUC exceeds the within-country label-permutation null.
- **H2 (second dataset).** A model trained on all MARRS H/D sites transfers to Moreton Bay (different team, hydrophone and bay): file-level AUC > 0.65 and > HAND-MAX.
- **H3 (idea #2, secondary).** Restored (R) sites score between their country's H and D means on the axis learned without them.

## 2. Data

- **Primary.** `bens-bots/marrs-global-coral-reef-soundscapes` (CC BY 4.0; Williams & Jones 2025, doi 10.5522/04/29958062.v2): 31 H/D sites (Australia 3H/3D, Indonesia 6H/6D, Kenya 2H/2D, Maldives 2H/2D, Mexico 3H/2D) + 8 R sites. N sites are never used.
- **Shard selection** (code/select_shards.py, metadata-only, already run, output hashed). Per country, the *common cells* are the (date, hour) cells covered by every H and D site, excluding each site's first and last recording day. Each H/D site gets the 2 shards with the most 4-min slots in common cells (ties go to the lower index). Each R site gets 1 shard. That's 70 shards, 49.0 GB (over the ~40 GB guide because Indonesia shards are 0.75 GB; logged). Every shard is saved as `<config>__<shard>.parquet` (filenames repeat across configs), processed, then deleted.
- **Clip selection.** Within a country, keep clips whose (date, hour) cell has ≥ 1 clip at **every** H and D site of that country in the downloaded shards (strict date+hour matching). Cap at 300 clips per H/D site, drawn round-robin over cells in a seeded shuffle (seed 0). R sites keep clips in the same common cells, capped at 200. Fallback: if a country has < 60 matched clips at any H/D site, it uses hour-only matching (R3-1's rule) on its downloaded clips, and this is logged.
- **SurfPerch embeddings** (`embeddings/surfperch/raw/<country>_<site>.lance`, 1280-d per 5-s window, provided with MARRS): downloaded per site, reduced to the selected clips (mean over a clip's 12 windows), then deleted. Moreton has none, so SurfPerch is MARRS-only.
- **Second.** `mikulrai/coral-reef-bioacoustics` (CC BY 4.0; Rai 2025): 11 healthy (Myora) and 8 degraded (Goat Island) WAVs, CRT-40P hydrophone. Resampled to 16 kHz from the header rate and cut into whole 1-min clips.

## 3. Features (arms)

Per 1-min clip at 16 kHz (DC removed):
- **UBM (route B, primary input).** 5 band-pass envelopes (50-200, 200-800, 800-2,000, 2,000-5,000, 5,000-7,900 Hz; 4th-order Butterworth SOS zero-phase; Hilbert magnitude; polyphase ÷80 to 200 Hz; floored at 0) as channels F3, F4, C3, C4, Pz. Seven 8-s windows (2-58 s), each robust-scaled per channel (median/MAD → 20 µV), through `load_processor("small", device="eeg")` and the frozen `load_encoder("small", device="eeg")`. Window feature = token mean ‖ token SD (768). Clip feature = mean over windows.
- **PERM.** Identical, with every weight tensor permuted (seed 7).
- **ROUTE-A.** Raw audio ×100 slow-down (16 kHz read as 160 Hz), single channel Cz, seven 8-s windows. Secondary (K5) only.
- **UBM-PR** (kill test K6). Route B with each envelope window phase-randomised independently per channel (keeps each band's modulation spectrum, destroys cross-band and non-linear temporal structure). Seed = clip index.
- **HAND-ECO (13).** ACI, ADI, AEI, BI, NDSI, spectral entropy Hf, temporal entropy Ht (scikit-maad), log-RMS of the 5 bands, snap rate (2-5 kHz band peaks > median + 6 robust SD, ≥ 5 ms apart, per s). R3-1's HAND.
- **HAND-MAX (108, primary comparator).** HAND-ECO + 21 third-octave levels (63 Hz-6.3 kHz; median over 1-s frames) + their 10-90 percentile spread (21) + per-envelope log-mean, CV, skewness, kurtosis (20) + per-envelope relative modulation power in 0.1-1, 1-4, 4-16 and 16-60 Hz (20) + 10 pairwise log-envelope correlations + spectral centroid, flatness and flux.
- **UBM+HAND-MAX.** Concatenation (876).
- **LEVEL (6).** The 5 band log-RMS + snap rate (twin T1).
- **SURF (1280, diagnostic).** SurfPerch clip mean.

## 4. Model (identical for every arm)

Clip-level ridge regression on ±1 labels. Every site gets equal total weight (each clip's weight is 1/clips at its site). Features are standardised with the training fold's weighted mean/SD. α = a × (number of training sites), with a ∈ logspace(−3, 3, 13). a is chosen by **inner** LOCO on the training countries, maximising inner within-country AUC (ties go to larger α). Site score = mean clip decision value. Held-out unit = whole country.

## 5. Metrics and tests

- **Primary metric: within-country site AUC (WC-AUC).** The fraction of within-country (H site, D site) pairs, pooled over the 5 held-out countries, in which the H site scores higher (ties 0.5); 59 pairs. Cross-country offsets cannot affect it. Pooled cross-country AUC (R3-1's metric) and per-country AUCs are also reported.
- **Null.** Permute H/D labels across sites within each country (keeping counts), redo the full nested LOCO (inner α selection included). **1,000 reps** per arm. p = (1 + #null ≥ observed)/(1 + 1,000).
- **Differences.** Δ = WC-AUC(A) − WC-AUC(B) from the held-out site scores. Stratified (country × label) site bootstrap, 2,000 reps. 95% CI; one-sided p = fraction of bootstrap Δ ≤ 0.
- **Holm family (α = 0.05, one-sided), three tests:** P1 UBM > HAND-MAX; P1b UBM+HAND-MAX > HAND-MAX; P1c UBM > PERM.
- **Minimum detectable effect.** The 99th percentile of the UBM null is reported as the WC-AUC needed for p < 0.01 (expected ≈ 0.8).

## 6. Predictions (pass thresholds)

- **P0 (gate):** UBM WC-AUC > null, p < 0.01.
- **P1:** UBM − HAND-MAX ≥ 0.05 and Holm-adjusted p < 0.05.
- **P1b:** UBM+HAND-MAX − HAND-MAX ≥ 0.03 and Holm-adjusted p < 0.05.
- **P1c:** UBM − PERM ≥ 0.05 and Holm-adjusted p < 0.05.
- **P2 (Moreton):** model trained on all 31 MARRS H/D sites (α by 5-fold LOCO on MARRS). File score = mean clip score. UBM file-level AUC (11 vs 8) > 0.65 **and** > HAND-MAX's. Label-permutation p (10,000 file shuffles) reported. Caveat stated in advance: Moreton is one H site vs one D site.
- **P3 (#2):** each R site is scored by its country's LOCO model (trained without that country and without any R). "Between" means strictly between that country's H and D site-score means. Pass if the R mean is between in **all 3** countries with R sites (Australia, Indonesia, Mexico). The per-site fraction is also reported.

## 7. Kill tests and twins (pre-registered; any one changes the verdict as stated)

- **K-int (integrity, abort):** every kept clip's `site` column and filename prefix must match its config, and no filename may appear under two configs. Failing is a fix-or-abort before analysis.
- **K0 (positive control):** day (10:00-15:59) vs night (22:00-03:59) clips, LOCO by country, clip-level AUC with the same ridge (site-balanced). If UBM < 0.80, the pipeline is broken: stop and report BLOCKED/broken. Reported for every arm.
- **K1:** HAND-MAX WC-AUC ≥ UBM WC-AUC means verdict at most WEAK. (A NULL also needs P0 to fail.)
- **K2:** Moreton UBM AUC < 0.6, or below HAND-MAX, means "doesn't generalise" (caps at WEAK).
- **K3 (fingerprint):** site-ID decodability within country. Multinomial logistic on PCA-50 (fit on train), trained on one shard's clips and tested on the other's, scored as balanced accuracy normalised above chance, averaged over countries. If UBM ≥ 1.5 × HAND-MAX while P1 fails: "fingerprint", NULL.
- **K4 (one country carries it):** drop each country in turn (not as train or test). If UBM − HAND-MAX goes from ≥ 0.05 to ≤ 0 on any drop: "fragile", caps at WEAK.
- **K4b (date block):** rerun with hour-only matching (all downloaded clips, hour cells present at every H/D site, same cap). If the UBM hour-only WC-AUC exceeds the date-matched one by ≥ 0.10: "date block inflates", reported as a warning about R3-1-style designs.
- **K5:** ROUTE-A and route B WC-AUC on opposite sides of 0.5 means a preprocessing artefact. Report both.
- **K6 (spectrum only):** if UBM − UBM-PR < 0.03, UBM is reading per-band modulation spectra, which HAND-MAX covers. Interpretive; caps a positive at WEAK.
- **T1 LEVEL twin:** if LEVEL ≥ UBM, loudness/shrimp explains UBM's performance.
- **T6 boat noise:** drop clips above their site's 95th percentile of 50-200 Hz log-RMS, refit UBM and HAND-MAX, report.

## 8. Verdict rules

- **STRONG:** P0, P1, P1b and P1c pass (Holm), P2 passes, no kill fires.
- **WEAK:** P0 passes and at least one of P1/P1b passes, but P2 fails or a capping kill fires (K1, K2, K4, K6). Or: P0 passes and SURF/HAND show signal, but UBM adds nothing.
- **NULL:** P0 fails, or P1 and P1b both fail.
- **KILLED:** an effect passes P0+P1 but K3 or T1 attributes it to a fingerprint or loudness.
- **BLOCKED:** data unreachable, or K0 fails.

## 9. Predicted numbers (before data)

WC-AUC: UBM 0.62, PERM 0.62, HAND-ECO 0.62, HAND-MAX 0.66, UBM+HAND-MAX 0.65, SURF 0.70, LEVEL 0.60, ROUTE-A 0.58. Null 99th percentile ≈ 0.80. P0 fails. Moreton: every arm in 0.3-0.7. P3: not between in all 3. K0: ≥ 0.85 for every arm. **Predicted verdict: NULL.**

## 10. Compute and rules

CPU only, $0 GPU. One process per shard (≤ 3 in parallel); downloads stream and audio is deleted after extraction; atomic writes; embeddings cached once. UBM weights CC BY-NC 4.0 (non-commercial research). Public data with no people in it.
