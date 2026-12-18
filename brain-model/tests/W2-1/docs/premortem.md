# W2-1 premortem: reef soundscapes through a human brain model

Written 16 Dec 2026, before any MARRS audio, SurfPerch embedding or Moreton audio was downloaded in this session (one SurfPerch table, mexico_H1, was downloaded only to read its schema and row count; nothing was scored).

## Context that shapes everything below

This idea already ran once today, as **R3-1 reef soundscapes** (same Drive folder, 03:26-06:33 UTC). Its verdict was NULL. Before writing this I read its README, verdict, data, methods and deviations docs. Its headline numbers were: pooled leave-one-country-out (LOCO) site AUC of UBM 0.650, HAND (ecoacoustic indices) 0.637 and PERM 0.688; shuffle p = 0.095; Moreton transfer 0.49; restored sites scored as healthy. Its open flags were a date-block confound (residualising on day-of-year dropped every arm to 0.52-0.56), a wide null (31 sites) and PERM ≥ UBM. This run is therefore an **independent, pre-registered replication and audit** with new code. It is not a fresh discovery attempt. My priors are informed by R3-1 and I say so.

## 1. What two hostile reviewers would insist on

**A skeptical reviewer of foundation-model transfer claims would say:**
- "Frozen features plus a linear probe beat 13 indices" is not evidence that the model learned anything brain-specific. It might just have more dimensions. You need (a) a scrambled-weight encoder (PERM) with the same dimensions and the same probe, (b) the *strongest* handcrafted set a reef acoustician would build, not the weakest, and (c) a domain foundation model trained on reef audio (SurfPerch, whose embeddings ship with MARRS). If a reef model does no better, the limit is the labels and the sites, not the brain model.
- The test unit is the site, not the clip. With 31 sites the null is wide. State the minimum detectable effect in advance and don't celebrate an AUC inside the null's spread.
- Report "UBM adds to HAND" (UBM+HAND vs HAND), not just "UBM vs HAND". In practice, a model only matters if it adds information.
- One positive control, so a null can't be blamed on a broken pipeline: the features must decode something reef acoustics certainly carry, such as day vs night.

**An artifact-hunting signal engineer would say:**
- Within a country every site is either H or D, so anything site-specific is a perfect label proxy: hydrophone unit, mounting depth, a nearby boat lane, recorder gain, deployment date, the days a site happened to be recorded. Hold out whole countries, match H and D on **calendar date and clock hour**, and measure how well each feature set decodes *site identity*.
- Loudness: robust scaling removes level from the UBM input. But the *shape* of the envelopes (snapping-shrimp impulsiveness, the 50-200 Hz boat band) still passes through. HAND must include level, snap rate and envelope statistics computed on the **same 5 envelopes** the UBM sees. Otherwise "UBM wins" may just mean "UBM sees envelope kurtosis and HAND doesn't".
- The processor notches 50/60 Hz and low-passes. On route B (200 Hz envelopes) that removes envelope modulation at 50/60 Hz, which is harmless. On route A (x100 slow-down) it removes 5-6 kHz audio, so route A is secondary only.
- Shard filenames repeat across configs, so a silent overwrite could swap a site's audio. Check that the `site` column and the filename prefix match the config for every clip.
- Phase-randomise the envelopes (independently per channel). If UBM's AUC doesn't move, UBM is reading per-band modulation spectra, which HAND-MAX already summarises.

**What I folded in:** HAND-MAX (108 features) is the primary comparator. HAND-ECO (the 13 standard indices, R3-1's HAND) is secondary. SurfPerch is a diagnostic arm. UBM+HAND-MAX vs HAND-MAX is in the Holm family. H/D clips are matched on date and hour. Site-ID decodability is measured. There are config/site/filename integrity checks, a day-vs-night positive control and an envelope phase-randomisation kill test. The minimum detectable effect is computed from the null and stated.

## 2. Boring twins and exactly how each is ruled out

| # | Boring twin | What it would look like | How it is ruled out here |
|---|---|---|---|
| T1 | **Loudness / snapping shrimp.** Degraded reefs are quieter, with fewer snaps. | Any level or snap feature separates H/D. | UBM input is robust-scaled per 8-s window and channel (no absolute level). HAND-MAX contains 5 band log-RMS, 21 third-octave levels and snap rate. A LEVEL-only twin (6 features: 5 band log-RMS + snap rate) is reported. If LEVEL ≥ UBM, the twin explains whatever UBM does. |
| T2 | **Ecoacoustic indices already do it.** | HAND ≥ UBM. | Primary test P1 is UBM vs HAND-MAX (Holm). HAND-ECO is reported too. |
| T3 | **Site / hydrophone fingerprint.** Within a country, site = label. | High clip-level accuracy, collapsing on new sites. | Clip-level splits are banned. All tests are LOCO at site level, plus Moreton transfer (new team, new hydrophone). Site-ID decodability (train on one shard, test on the other, within country) is reported for UBM vs HAND-MAX (K3). |
| T4 | **Date / season block.** H and D sites recorded on different days, so the model learns the days. | Effect vanishes when H and D are compared on the same days. | Shards are chosen by a metadata-only rule that maximises the calendar days shared by all H and D sites of a country. Clips are matched on (date, hour) cells shared by all H/D sites of the country. A sensitivity run with hour-only matching (R3-1's rule) shows how much date matching changes things. |
| T5 | **Time of day.** Different hours sampled at H vs D. | Effect tracks the hour mix. | (date, hour) matching gives identical hour mixes across H and D within a country by construction. Per-cell counts are written to results/. |
| T6 | **Boat noise.** Degraded sites near harbours/boat lanes. | Effect carried by clips with loud 50-200 Hz. | Sensitivity: drop clips above their site's 95th percentile of 50-200 Hz log-RMS, refit. |
| T7 | **Envelope spectrum only.** UBM just reads each band's modulation spectrum. | Same AUC after phase randomisation. | K6: per-channel independent phase randomisation of each 8-s envelope window, re-embedded. HAND-MAX includes modulation-band powers and envelope correlations. |

## 3. Premortem: it's tomorrow and this failed. Why? (ranked by likelihood)

1. **HAND-MAX ties or beats UBM** (prob. ~75%). Every earlier test in this programme died this way, and R3-1 had UBM ≈ HAND-ECO with a weaker HAND. *Kill test:* P1 (UBM − HAND-MAX ≥ 0.05, Holm-adjusted bootstrap p < 0.05) and P1b (UBM+HAND-MAX − HAND-MAX ≥ 0.03, Holm). Either failing caps the verdict at WEAK; both failing means NULL.
2. **There is no robust H/D signal at the site level, for any features** (~60%). R3-1's AUCs were all inside the null, and date residualisation erased them. 31 sites in 5 countries gives a minimum detectable within-country AUC of about 0.8 at p < 0.01. *Kill test:* the within-country label-permutation null (1,000 reps). The **SurfPerch arm** is the diagnostic: if even a reef-trained model sits inside the null, the labels and sites are the limit, not UBM. The day/night positive control (K0) separates "pipeline broken" from "no signal".
3. **Whatever separation exists is a site or date fingerprint** (~40% conditional on any separation). *Kill tests:* K3 (site-ID decodability UBM ≥ 1.5x HAND-MAX normalised while P1 fails gives "fingerprint", NULL). K4b compares date+hour matching with hour-only matching: if the hour-only AUC exceeds the date-matched AUC by ≥ 0.10 for UBM, the date block was doing the work.
4. **The Moreton transfer fails or flips** (~70%). Moreton is one healthy site vs one degraded site, recorded on new gear at 48 kHz. Any two-site comparison is a coin toss for any feature set. *Kill test:* K2: UBM file-level AUC < 0.6, or below HAND-MAX, means "doesn't generalise". The danger noted in advance: an AUC near 0 or 1 here means "these two sites differ", not "health is detected".
5. **A silent pipeline error** (~10%, but the most dangerous). Examples: shard overwrite (same filenames across configs), H/D read from the wrong config, wrong sample rate, notch/low-pass destroying the envelope signal, NaNs dropped unevenly. *Kill tests:* K-int (every clip's `site` column and filename prefix must match its config; duplicate filenames across configs = abort). K0 positive control: day (10:00-15:59) vs night (22:00-03:59) clip AUC, LOCO, ≥ 0.80 for UBM and HAND-MAX; if UBM < 0.80 the pipeline is broken and the run stops. Finiteness and variance checks on every embedding batch.

Also: K5 (route A and route B disagree in sign means a preprocessing artefact, report both) and K-drop (dropping any one country flips UBM − HAND-MAX from ≥ 0.05 to ≤ 0 means "fragile").

## 4. My prediction (written before data)

NULL again. Expected within-country site AUCs: UBM 0.62, PERM 0.62, HAND-ECO 0.62, HAND-MAX 0.66, UBM+HAND-MAX 0.65, SurfPerch 0.70, LEVEL 0.60. None beats the null at p < 0.01. Moreton: all arms 0.3-0.7, essentially uninformative. Restored sites: not "between" in all 3 countries. Positive control passes (≥ 0.85 for all arms).
