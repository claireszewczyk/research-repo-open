# W2 #4 — Orca ecotypes through a human brain model: pre-registration

Written 2026-12-16, before any audio from either dataset was downloaded. Only the label CSVs, READMEs and file listings were read (needed to confirm that the labels exist; see §1). The SHA-256 of this file is in `docs/00_hashes.txt`.

## 0. What two critics would insist on (and how it is folded in)

**Skeptical reviewer of foundation-model transfer claims.**
- "Frozen features beat chance" is not a finding; any random network does that. → PERM (same architecture, every weight tensor permuted) is reported next to UBM everywhere, with 3 PERM seeds.
- The bar is what a domain expert would use. → HAND is the strongest honest bioacoustic set I can build (pitch contour statistics from two trackers, duration, bandwidth/centroid/roll-off/flatness, 20 MFCC means + SDs + delta, energy-envelope shape, 16 band-level means/SDs, an SNR proxy). "UBM beats HAND" is the primary test, and UBM is compared to the *better* of two HAND variants.
- Splits must hold out whole recording groups. → leave-one-provider-out (provider ⊃ site ⊃ day), so no provider, site or day is ever on both sides.
- Transfer must be to genuinely new gear. → DCLDE already contains an `OrcaSound` provider (bush_point, orcasound_lab, port_townsend) — the same hydrophones DORI uses. Those clips are **excluded** from every model used for the DORI transfer.
- Pre-register one input route, one probe, one metric; correct for multiple tests (Holm); shuffled-label null with 200 reps.

**Artifact-hunting signal engineer.**
- Sample rate tracks provider and ecotype (12 rates, 16–256 kHz). → every clip is resampled to 16 kHz first (polyphase, anti-aliased) and a kill test asks whether the original rate is still decodable *within* the three sites that mix rates.
- Ecotypes are recorded at different places and days. → the primary metric is computed **within site** (a held-out site's gear is constant, so a gear fingerprint cannot rank its clips), and a within-day test on the few days that contain two ecotypes.
- Clips are short (median 0.74 s) and padded to a fixed window, so padding length = duration. → duration is in HAND, a frequency+duration twin arm is a kill test, and a duration-matched re-analysis is a kill test.
- The UBM processor robust-scales each channel over the *recording*, clamps at ±20, band-passes 0.1–75 Hz with a 33-s FIR high-pass and notches 50/60 Hz (verified in this environment). → windows are concatenated into long recordings in a random order that ignores labels, so the scaler cannot carry label information; the band-envelope route keeps audio frequencies out of the notch (see §3).
- Level differences (distance, gain). → each clip's dB envelope has its own median removed before anything else.

## 1. Data (checked before this file was hashed)

**Primary — `ivangtorre/dclde2027-cuts` (Hugging Face).** Licence tag `cc-by-4.0` (card and API agree). 51,245 annotated clips with `label ∈ {SRKW 20,183, TKW 12,345, NRKW 8,266, SAR 8,078, OKW 2,373}`, `group = provider/site/recording-start-day` (422 groups), 9 providers, sample rates 16–256 kHz. Clips are the annotated interval only (no surrounding audio, so **no background class**).
- Ecotype mapping (pre-registered): Resident R = SRKW + NRKW + SAR (SAR read as *Southern Alaska Resident*, the DCLDE 2027 code for Gulf of Alaska residents; it comes only from `UAF_NGOS/Field_*`); Transient (Bigg's) T = TKW; Offshore O = OKW.
- Site = `provider/site`, except `UAF_NGOS`, whose site token is `<location>_<deployment>`; there the location (KB, MS, HE, RB, Field) is the site.
- Subsample (seed fixed, before download): per day-group at most 60 clips, then per site×ecotype at most 400 → **9,128 clips** (R 5,075, T 3,083, O 970; exact per-site counts written to `results/sample_counts.csv`). Sampling: `groupby(group).sample(min(n,60), random_state=1)` then `sample(min(n,400), random_state=2)` per site×ecotype.

**Second — `DORI-SRKW/DORI-Orcasound` (Hugging Face).** Licence tag `cc-by-nc-sa-4.0`; every row of `DORI.csv` that matches an audio file says `CC BY-NC-SA 4.0`. Non-commercial research only — compatible with this project (the UBM weights are CC BY-NC anyway); ShareAlike applies to any redistributed derivative of the audio, so no DORI audio or audio-derived arrays will be put in the zip. 1,585 60-s FLACs at 44.1 kHz (7.4 GB) from the Orcasound hydrophones (rpi-bush-point, rpi-orcasound-lab, rpi-port-townsend, OS_ = Orcasound lab 2019). `DORI.csv` gives labelled segments inside each file (`segment_start/end`, usually a 15-s quarter).
- **Correction to the brief:** DORI is not "resident calls only". Among segments with audio: ecotype `srkw` 1,063, `transient` 65, none 649. Human-labelled srkw/transient vs pseudo-labels are distinguished by `ecotype_label_source`.
- Positives (resident) = `ecotype_label_clean == 'srkw'` and `ecotype_label_source == 'DORI (human-generated)'`.
- Background = `species_label_clean` empty and `ecotype_label_clean` empty, species source human-generated, and `call_annotation_clean` not containing "uncertain". (These are human-reviewed segments with no species assigned; the paper is a positive-unlabelled curation, so this assumption is premortem risk #4.) Secondary background = segments labelled humpback/gray/minke only.
- Transient (for T2) = `ecotype_label_clean == 'transient'`, human-generated.

## 2. Hypotheses

- **H1 (UBM learned something):** on the primary metric, UBM > shuffled-label null and UBM > PERM.
- **H2 (primary, the one wave 1 kept failing):** UBM > HAND_best, where HAND_best is the better of HAND-PCA and HAND-full on the observed metric. The idea's own wording ("at least as well as") is checked as non-inferiority: lower 95% CI of UBM − HAND_best > −0.02.
- **H3:** UBM+HAND (concatenated) > HAND_best.
- **H4:** a resident detector trained only on DCLDE (OrcaSound provider excluded) separates DORI resident segments from background: UBM > PERM.
- **H5:** same transfer, UBM > HAND_best.
- Secondary (not in the Holm family): T2 = DCLDE R-vs-T model applied to DORI srkw vs transient segments; 3-class macro AUC with provider hold-out ignoring site; leave-one-site-out version of the primary metric.

## 3. Input route (one route, pre-registered): band envelopes as channels

1. Read the clip, convert to float mono, resample to 16,000 Hz (`scipy.signal.resample_poly`).
2. STFT: Hann 512 samples, hop 80 (5 ms → 200 frames/s, real time). Power summed into **16 log-spaced bands, 250–7,800 Hz**; 10·log10(power + ε). Subtract the clip's median dB over all bands and frames (removes level, keeps spectral shape).
3. Channels in band order map to `T7 C5 C3 C1 Cz C2 C4 C6 T8 TP7 CP5 CP3 CP1 CPz CP2 CP4` (fixed).
4. Window = **2.0 s = 400 frames**. Clips longer than 2 s: centre 2-s crop. Shorter: centred, padded on both sides with a synthetic floor = per-band 10th-percentile dB of the clip + Gaussian noise whose per-band SD is the SD of that band's frames below its 30th percentile (seeded per clip).
5. Multiply by 20e-6 (EEG-like volts). Windows are concatenated in a **random order (seed 7) that ignores labels and sites**, in recordings of 300 windows (600 s), passed through `load_processor("small", device="eeg")`, and cut back into windows. DCLDE and DORI are processed in separate recordings.
6. Why this route, not a slow-down: a slow-down that keeps 0–8 kHz in the 75-Hz pass-band needs ×100, which shrinks a window to 20 ms of audio and puts the 50/60 Hz notch on 5/6 kHz, inside orca harmonics. In this route the notch and the 75-Hz low-pass act on *envelope modulation* at 50/60/75+ Hz, which orca call contours don't carry; audio frequency lives in the channel axis and is never notched.
7. Embedding: frozen `load_encoder("small", device="eeg")`; tokens (64 per window) → mean and SD over tokens → 768-d. PERM = same with every parameter tensor's entries permuted (seeds 7, 8, 9; seed 7 is "PERM" in the headline).

DORI: each segment ≥ 2 s is tiled into non-overlapping 2-s windows (last partial dropped); shorter segments are handled like DCLDE clips. Segment score = max over windows for the detector (T1), mean for T2.

## 4. Feature arms

- **UBM**, **PERM** (768-d each).
- **HAND** (from the 16-kHz clip, unpadded, centre 2 s for long clips): duration (true annotated length); YIN f0 (300–4,000 Hz) and dominant-peak-frequency contours (250–7,800 Hz) → mean, SD, median, min, max, range, IQR, start, end, linear slope, quadratic curvature, voiced fraction; spectral centroid/bandwidth/roll-off(85%)/flatness mean+SD; −10 dB bandwidth of the mean spectrum; 20 MFCC means + 20 SDs + 20 mean |Δ|; RMS envelope mean/SD/skew/kurtosis, attack fraction (time to peak / duration), peak count, envelope modulation power in 2–10, 10–30, 30–80 Hz; the 16 band-level means and SDs (relative dB, as fed to UBM); SNR proxy (90th − 10th percentile frame dB).
- **TWIN-FD** (the frequency+duration boring twin): duration, median peak frequency, median f0.
- **UBM+HAND**: concatenation.

## 5. Probe and splits

- Probe (identical for every arm): StandardScaler → PCA(n = min(64, d)) → multinomial LogisticRegression (class_weight balanced), C ∈ {0.01, 0.1, 1, 10} chosen by inner 3-fold GroupKFold over providers within the training fold (macro OvR AUC). Sensitivity arms "-full": no PCA.
- **Primary split: leave-one-provider-out** (9 folds). Every clip gets an out-of-provider prediction.
- **Primary metric:** site-stratified pairwise AUC. For every site and every ecotype pair with ≥ 20 clips of each class in that site (18 cells from the subsample counts: 11 R/T — NorthBc, WVanIsl, CarmanahPt, StrGeoN1, StrGeoS1, StrGeoS2, SwanChan, BoundaryPass, HaroStraitSouth, StraitofGeorgia, Cpe_Elz; 5 O/T — NorthBc, WVanIsl, Quin_Can, UAF KB, UAF MS; 2 R/O — NorthBc, WVanIsl), AUC of the pairwise score p_a/(p_a+p_b); metric = mean over cells. A gear or site fingerprint cannot rank clips inside one site.
- Uncertainty: cluster bootstrap over sites (2,000 reps) for arm differences; one-sided p.
- **Shuffled-label null:** 200 reps; within each site, ecotype labels are permuted across day-groups (each day-group keeps a single label: its majority), the whole LOPO pipeline is re-fit with C fixed to the real run's modal choice, and the metric recomputed. p = (1 + #null ≥ observed)/(201). Run for UBM, PERM and HAND.

## 6. Transfer (second dataset)

- Training set: all subsampled DCLDE clips except provider `OrcaSound`.
- **T1 (H4, H5):** one-class resident detector. StandardScaler → PCA(32) → Gaussian with Ledoit-Wolf covariance, fit on DCLDE resident windows only; score = −Mahalanobis distance. Segment score = max over windows. AUC DORI resident vs background. Bootstrap over hydrophone-days (2,000).
- **T1b (secondary):** same AUC using the 3-class probe's P(R).
- **T2 (secondary):** 3-class probe, pairwise P(R)/(P(R)+P(T)), segment mean; AUC DORI srkw vs transient.
- Secondary background (humpback/gray/minke) reported for T1.

## 7. Kill tests (pre-registered thresholds)

- **K1 frequency+duration twin:** TWIN-FD on the primary metric. Fires if TWIN-FD ≥ UBM − 0.02 (then UBM adds nothing over "pitch and length").
- **K2 day fingerprint:** within-day AUC (R vs T) on the days that hold ≥ 20 clips of two ecotypes in the subsample (expected 2–3 days). Fires if UBM's mean within-day AUC < 0.55 while its primary metric ≥ 0.65. Low power; descriptive otherwise.
- **K3 site decoding (requested):** within TKW clips only (ecotype held fixed), sites with ≥ 3 TKW day-groups and ≥ 30 clips, 5-fold GroupKFold over days; balanced accuracy and macro AUC for UBM, PERM, HAND. Danger flag (not a kill) if UBM's site-decoding balanced accuracy above chance is ≥ 1.5× HAND's.
- **K4 duration match:** inside each primary cell, subsample so both classes have the same count per 0.1-s duration bin (0.2–2.0 s); recompute the metric. Fires if UBM drops by > 0.08 (UBM was reading duration/padding).
- **K5 time scramble:** permute frame order inside the real (unpadded) part of every window, re-embed with UBM. If the drop is < 0.02, UBM is using a bag of spectra, not contours (interpretive, reported).
- **K6 PERM seeds 7/8/9:** spread reported; H1 compares against seed 7, and is flagged if any PERM seed ≥ UBM.
- **K7 sample-rate residue:** within the three sites that mix original sample rates, decode original rate (5-fold, day-grouped where possible). Fires if UBM or HAND AUC > 0.75 (resampling did not remove the rate fingerprint; primary results get a danger flag).

## 8. Multiple testing and verdict rules

Holm (α = 0.05) over {H1 (UBM vs PERM), H2, H3, H4, H5}. H1 additionally requires null p < 0.05.

- **STRONG:** H1 and H2 pass (Δ ≥ 0.03), H4 passes with UBM T1 AUC ≥ 0.70, and K1, K2, K4, K7 don't fire.
- **WEAK:** H1 passes, and either H2 non-inferiority or H3 passes; K1/K2/K4 don't fire.
- **NULL:** H1 fails (UBM not above the null or not above PERM), or UBM is below HAND without adding to it.
- **KILLED:** H1 passes but K1, K2, K4 or K7 fires.
- **BLOCKED:** data cannot be read.

## 9. Predicted numbers (written before data)

Primary metric: UBM 0.72, PERM 0.68, HAND 0.79, UBM+HAND 0.80, TWIN-FD 0.68. Null 95th percentile ≈ 0.60. T1 transfer AUC: UBM 0.62, PERM 0.60, HAND 0.66. T2: UBM 0.60, HAND 0.62. K3: UBM decodes site better than HAND. Predicted verdict: **NULL** (UBM above PERM but below HAND, adding ≤ 0.01).
