# R3-1 Pre-registration: reef soundscapes read by a frozen human-EEG model

Written 2026-12-16 ~03:35 UTC, before any reef audio was downloaded or inspected. SHA-256 of this file is in `docs/00_hashes.txt` and committed to the local git repo before the first data download. Any change after the hash is logged in `docs/05_deviations.md`.

Idea #1 (primary) and #2 (secondary) from `idea scout/ideas.md`; feasibility section 5. W=8, T=H.

## Hypotheses
- **H1 (P1).** Reef soundscapes recast as 5-channel "EEG" (band envelopes) separate healthy (H) from degraded (D) sites better on frozen Universal Brain Model (UBM, `small`, `device="eeg"`) features than on standard ecoacoustic indices (HAND), when one country is held out at a time.
- **H2 (P2).** A model trained on all MARRS H/D sites transfers to Moreton Bay (different bay, team, hydrophone).
- **H3 (P3, idea #2).** Restored (R) sites score between H and D on the H-D axis learned without them.

## Data
- MARRS global coral reef soundscapes (Williams & Jones 2025, HF `bens-bots/marrs-global-coral-reef-soundscapes`, CC BY 4.0). H/D configs: Australia 3H/3D, Indonesia 6H/6D, Kenya 2H/2D, Maldives 2H/2D, Mexico 3H/2D = 31 sites. R configs: Australia R1, Indonesia R1-R6, Mexico R1 (8 sites). N sites are not used.
- **Shard choice (fixed now):** for each H/D config, shard index 0 and shard index floor(M/2) (M = number of shards), to span two date blocks. For each R config, shard floor(M/2) only. Each shard is saved under a config-specific filename.
- Moreton Bay (Rai 2025, HF `mikulrai/coral-reef-bioacoustics`, CC BY 4.0): `healthy/myora_01..11.WAV` (H, n=11), `degraded/goat_01..08.WAV` (D, n=8). Resampled 32 -> 16 kHz (polyphase), cut into consecutive 1-min clips (trailing partial minute dropped).

## Input routes
- **Route B (primary).** 5 band-pass envelopes, 4th-order Butterworth (zero-phase SOS), Hilbert magnitude, bands 50-200, 200-800, 800-2000, 2000-5000, 5000-7900 Hz, downsampled to 200 Hz (polyphase, factor 80), mapped to channels F3, F4, C3, C4, Pz. Each 60-s clip gives 7 non-overlapping 8-s windows (2-58 s). Each window, each channel: robust scaling (subtract median, divide by MAD, x20 uV), which removes level. Then the UBM processor (its own resample/notch/low-pass) and the frozen encoder. Window feature = mean and SD over the encoder's output tokens (768-d).
- **Route A (secondary only).** Raw 16 kHz audio slowed x100 (treated as 160 Hz), single channel Cz, 7 windows of 8 s (= 80 ms of audio each) evenly spaced through each clip, same robust scaling. Known flaw: the processor's 50/60 Hz notch lands on 5/6 kHz audio.

## Selection and time matching
- Labels: site class H vs D. R and N sites are never used in training.
- Hour matching: within each country, a clock hour (from the `time` column) is kept if every H and every D site in that country has >= 5 clips in that hour across its downloaded shards. If fewer than 4 hours survive in a country, the rule relaxes to ">= 5 clips in at least one H site and at least one D site". Per-country, per-hour counts are reported (`results/hour_counts.csv`).
- Cap: up to 400 hour-matched clips per H/D site and 200 per R site (R uses its country's kept hours), sampled as evenly across kept hours as possible (seed 0). Envelopes and HAND are computed for all clips; the cap applies to everything downstream so all arms see the same clips.

## Features (arms)
- **UBM:** route B windows -> frozen pretrained encoder.
- **PERM:** same, encoder weights permuted within each tensor (seed 7).
- **HAND (clip level, scikit-maad on the 16 kHz clip):** ACI, ADI, AEI, BI (2-7.9 kHz), NDSI (anthrophony 50-1000 Hz, biophony 2000-7900 Hz), spectral entropy (Hf), temporal entropy (Ht), log RMS of each of the 5 bands, snap rate (peaks of |x| in the 2-5 kHz band above 6 robust SDs of that clip's band signal, min 5 ms apart, per second). 13 features.

## Classifier and scores (all arms identical)
- Ridge classifier on +-1 labels: features z-scored with the training fold's mean/SD; ridge alpha = 1.0 on per-site-mean-normalised Gram (each training site weighted equally regardless of its clip count). UBM/PERM are trained on windows; HAND on clips (its features are clip-level).
- Clip score = mean decision value over the clip's windows (HAND: the clip's decision value). Site score = mean over the site's clips. Moreton file score = mean over the file's clips.

## Tests
- **P1 (primary).** Leave-one-country-out (LOCO): train on the H/D sites of 4 countries, score the held-out country's sites. Primary statistic: **pooled site-level AUC over all 31 held-out sites**. Pass if (a) AUC_UBM - AUC_HAND >= 0.05 with the 95% bootstrap CI (2,000 resamples of sites, stratified by class, both arms on the same resample) excluding 0, and (b) AUC_UBM exceeds the site-label permutation null with p < 0.01. Secondary: per-country AUCs and their mean.
- **Shuffled null:** permute H/D labels across sites within each country (keeping counts), refit all LOCO folds, 200 reps; p = (1 + #null >= observed) / 201. Run for UBM and HAND.
- **P2.** Train on all 31 MARRS H/D sites; Moreton file-level AUC (11 vs 8). Pass if AUC_UBM > 0.65 and > AUC_HAND.
- **P3.** For each country with R sites (Australia, Indonesia, Mexico), score its H, D and R sites with that country's LOCO model. Pass if mean R score lies strictly between mean H and mean D score in at least 3 of these 3 countries.

## Boring twins
1. Loudness / snapping shrimp: robust scaling per window; HAND includes band RMS and snap rate.
2. Indices already do it: UBM must beat HAND (P1).
3. Site/hydrophone fingerprint: no clip-level splits; LOCO and Moreton test new sites and gear. Site-ID decodability reported for UBM vs HAND: within each country, multinomial logistic on clip-mean features (PCA 50 for UBM), train on one shard (date block) and test on the other, balanced accuracy over chance; compared with health decodability.
4. Time of day / season: hour matching; sensitivity analysis with date as covariate (clip scores residualised on sin/cos day-of-year within each country, then LOCO AUC recomputed).
5. Boat noise: sensitivity analysis excluding clips whose 50-200 Hz band RMS exceeds that site's 95th percentile.

## Kill tests (premortem)
- K1: AUC_HAND >= AUC_UBM in LOCO -> at most WEAK.
- K2: Moreton transfer AUC_UBM < 0.6 -> does not generalise.
- K3: UBM decodes site ID much better than HAND (balanced-accuracy-over-chance ratio > 1.5x) while health does not beat HAND -> fingerprint, NULL.
- K4: dropping any one country's sites from the pooled LOCO AUC removes the effect (Delta UBM-HAND < 0.02) -> fragile.
- K5: route A and route B LOCO AUCs on opposite sides of 0.5 -> preprocessing artefact; report both.

## Verdict rules
- STRONG: P1 passes, P2 passes, no kill fires.
- WEAK: P1 (a) or (b) fails but UBM AUC > 0.5 and beats PERM, or P1 passes with K2/K4/K5 firing.
- NULL: UBM LOCO AUC not above the permutation null (p >= 0.05), or K3 fires.
- KILLED: K1 with HAND clearly ahead (Delta <= -0.05) and K2.
- P3 is reported separately (idea #2) and does not change the P1 verdict.

## Time box
8 h; freeze at hour 6 (~09:30 UTC). Anything not done by then is reported as not done.
