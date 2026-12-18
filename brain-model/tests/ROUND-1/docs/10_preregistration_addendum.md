# Pre-registration addendum: trying to kill the rain finding

**Written 2026-12-10, before any of the analyses below were run.** This addendum is committed to git and its SHA-256 is recorded in `docs/10_preregistration_addendum.sha256` before the analysis code for it is written or run.

## What I had looked at before writing this

- **Weather data only.** The station has wind, wind direction, temperature, relative humidity, global radiation, precipitation, dew point, and an almost empty evaporation column. It has **no air pressure**, so the timing analysis can't test pressure changes. Counting from the weather file alone gives 69 rain onsets after at least 6 dry hours (94 after 3 dry hours).
- **Second-site candidates, structure only.**
  - The Vitis vinifera vineyard dataset (Chiolerio, Taranto and Brandino, Zenodo 16270285, CC BY 4.0). It has 8 voltage channels at 1 Hz, and recordings run from April to September 2023 in 16 CSV files. The hourly station sheet has temperature, humidity, wind, estimated leaf wetness, measured leaf wetness, wet-bulb temperature and a rain gauge (mm). Per the abstract, the recorded plants include healthy vines, infected vines, recovering vines and dead stumps. I couldn't read the full methods (mdpi.com is blocked from this container), so **I don't know which channel belongs to which plant**.
  - The Phyclops ConiferC sample (Zenodo 10557078, CC BY 4.0). One wild conifer, 2 electrodes at 400 Hz, 72 hours of signal (2–5 August 2023), plus a notes file listing rain times by hand.
- **No plant signal, embedding or probe output** has been computed for any analysis in this addendum. Two existing outputs are already known: the Exp 1 results, and the original Figure 5 example, which showed step-and-recovery shapes in one rainy window. That's where the electrode-pop idea came from.

## Shared methods

Everything below reuses the pre-registered pipeline unchanged.

- **Pipeline.** UBM-small, frozen, with the official processor. Ivy is mapped at 1 sample = 1 EEG sample at 200 Hz, with CH1 at C3 and CH2 at C4, in 1,600-sample windows. Features are mean-pooled tokens.
- **Comparators.** PERM seeds 0, 1 and 2 (the pretrained model is compared against the best of the three, chosen on the test metric, which is conservative) and HAND (the 9 features).
- **Probe.** The same probe as before, with C tuned by inner CV.
- **Weather times.** Each 10-minute stamp *t* is taken to cover (t − 10 min, t].
- **"LOPMO" folds.** Train on the other three plants in the other months, and test on the held-out plant in the held-out month, as in exploratory check E1. Every new ivy analysis scores its test windows with LOPMO probes trained on the pre-registered T2 rain/dry labels. That means no test window shares a plant or a calendar month with the probe's training data.
- **Statistics.**
  - Cluster bootstrap with 2,000 resamples and a one-sided p.
  - Clusters are plant × 12-hour file unless stated otherwise.
  - Holm correction runs over the **12 tests K1–K12** below, at α = 0.05 family-wise.
  - Every AUC is reported whatever its p.

## Part 1. Cheap kills on the existing ivy data

### 1a. Timing (K1, K2)

- **Onsets.** The first 10-minute stamp with precipitation > 0 after at least 6 hours with none. Onset time T0 is the stamp minus 10 minutes.
- **Windows.** For each onset and each plant with continuous signal from T0 − 3 h to T0 + 1 h in one processed segment, take 1,600-sample windows ending at T0 + τ, for τ ∈ {−120, −90, −60, −40, −20, 0, +10, +20, +30, +40, +60} minutes. Each one goes through the official processor, using the same segment-level preprocessing as before, with new window starts. A window ending at τ = 0 contains no rain by construction.
- **Reference.** T2 dry windows from the same plant and month with mean RH ≥ 85% ("humid dry").
- **K1, lead.** AUC of the UBM rain-probe score for τ = 0 windows vs humid-dry reference windows > 0.5. Bootstrap clusters are onset events, with reference windows resampled by file.
- **K2, onset.** The same, for τ = +10 windows (about 10 minutes of the 26.7-minute window can contain rain).
- **Reported descriptively.** The full score curve over τ for UBM, best PERM and HAND, plus the RH and wind curves.
- **Interpretation, fixed now.**
  - K1 significant means the probe responds before any rain falls, which points to the atmosphere or plant physiology rather than water on electrodes.
  - K2 significant with K1 null means detection starts with the first drops, which is consistent with wetting.
  - Both null, with scores rising only by +30 to +60 minutes, means detection lags.

### 1b. Dew (K3)

- **Dew-likely windows (D).** All of these must hold:
  - no precipitation within ±6 h
  - mean radiation < 1 W/m²
  - start hour between 00:00 and 08:59
  - mean (air temperature − dew point) ≤ 1.0 °C
  - mean wind ≤ 0.5 m/s
- **Comparison windows (H).** The same, except that they're not D. They're re-weighted to D's RH distribution in 2%-RH bins, and bins without D windows are dropped. In practice H windows are humid, rain-free nights that are windier or less saturated.
- **K3.** Weighted AUC of the UBM rain-probe score for D vs H > 0.5. Bootstrap clusters are nights (calendar date of the window start).
- **Reported.** The share of D windows above the probe threshold that gives 95% specificity on all T2 dry windows of the same test fold, for UBM, PERM and HAND.
- **Interpretation.** If K3 is significant, the rain probe also flags probable leaf wetness from dew.

### 1c. The electrode-pop idea (K4–K7)

- **Pop detector.** Run per channel on the 1-Hz ivy signal, within each processed segment, label-blind.
  - d(t) = x(t+3) − x(t). σ = 1.4826 × MAD(d) over the segment.
  - A candidate step is |d(t)| > kσ, with k = 8. Candidates within 30 s are merged, keeping the largest.
  - Step size A = x(t+3) − median(x over the 30 s before t).
  - A **pop** is a step after which the signal comes back to within 0.5|A| of the pre-step median within 600 s. A step that doesn't come back is a **shift**.
  - Per-window features are pop count, the sum of |A|/σ over pops, and shift count, summed over both channels.
- **Label-blind calibration rule.** If fewer than 2% or more than 60% of all 13,683 ivy windows contain at least one pop at k = 8, k is reset to the value that puts at least one pop in 20% of windows, without using labels.
- **K4.** AUC of pop count for T2 rain vs dry > 0.5.
- **K5.** Does the pop count explain the gap? UBM AUC > AUC of a probe on PERM features plus the three pop features (best PERM seed, LOPMO). "Gap explained" = (AUC of PERM+pop − AUC of PERM) / (AUC of UBM − AUC of PERM), reported with a CI.
- **K6.** UBM > best PERM within windows with zero pops on both channels (LOPMO).
- **Interpretation.** If K5 and K6 are both null and the share of the gap explained is at least 0.5, pops explain the brain model's advantage. If K5 and K6 are significant, they don't.
- **Annotated human artifact corpus.** TUAR (Temple University) annotates electrode pops but needs a registration with the Neural Engineering Data Consortium, so I can't use it in this run. Steps for Claire are in the results. As a substitute that can run now:
  - Train a "pop probe" on **human EEG with synthetic electrode pops**. Use the Helsinki neonatal recordings, channels C3 and C4, in 40-s consensus non-seizure stretches, with up to 100 per baby (seed 2000 + baby id).
  - Half of the stretches get 1 to 3 synthetic pops in the central 8 s. Each pop is on one channel, or on both with probability 0.3. It's a step of ±U(5, 20) × the channel's robust SD that decays exponentially with τ ~ U(0.2, 2.0) s.
  - Everything goes through the official processor. The probe is trained on the Exp 3 training babies and checked on the held-out babies (sanity check S2 requires AUC ≥ 0.80, or K7 is declared uninterpretable).
  - It's then applied **zero-shot** to the T2 ivy windows, using the cached Exp 1 embeddings.
- **K7.** UBM pop-probe AUC for rain vs dry > best PERM pop-probe AUC. The PERM pop probes are trained identically. Also reported are a label-permutation p for UBM AUC > 0.5 (2,000 permutations) and HAND.

### 1d. Maintenance confound (K8, K9)

- **Signs of a possible site visit, per plant and calendar day.** Detected label-blind from the plant signal and timestamps only.
  - (a) **Gaps.** Any missing stretch of 5 minutes or more inside a plant's record, including between consecutive files. The days the gap starts and ends are flagged.
  - (b) **Baseline shifts.** At 1-minute steps, compare the median of the next 10 minutes with the median of the previous 10 minutes. A shift is flagged when it exceeds 10 × the robust SD of that series across the file, and the median 50 to 60 minutes later is still more than half the shift away from the pre-shift level.
  - (c) **Channel swaps or flips.** In consecutive 2-hour blocks, the CH1–CH2 correlation changes sign with |r| > 0.5 on both sides. Also flagged is a file whose per-channel robust SD differs from the previous file's by more than 5× either way.
- **Exclusion rule.** Every flagged plant-day is excluded for that plant. Days flagged on at least 2 plants are excluded for all plants.
- **Analysis.** The T2 rain task is rerun with LOPMO folds on what remains.
- **K8.** UBM > best PERM.
- **K9.** UBM > HAND.
- **Also reported.** How many rain windows and rain days are lost, and a Fisher test of whether flagged days are enriched for rain days.

## Part 2. Second site (K10–K12)

### Vitis vinifera vineyard (primary)

- **Signal.** The 8 channels are taken as four fixed pairs (1–2, 3–4, 5–6, 7–8). Each pair is one "unit", mapped to C3 and C4 exactly as for ivy, at 1 sample = 1 EEG sample, declared 200 Hz. Files are split at gaps over 60 s, shorter gaps are interpolated as for ivy, and segments under 8,000 samples are dropped.
- **Labels.** These are conservative, because the gauge is hourly and its timestamp convention and time zone are unknown.
  - **Rain** means precipitation > 0 in every hourly stamp within [window start − 1 h, window end + 1 h].
  - **Dry** means zero precipitation in every hourly stamp within [start − 3 h, end + 3 h].
  - Everything else is dropped.
- **Probe.** The final ivy rain probe is trained on **all** ivy T2 windows (all plants, all months, C tuned by inner CV) and applied **unchanged**. That's one probe each for UBM, PERM0, PERM1, PERM2 and HAND.
- **Tests.**
  - **K10.** UBM AUC for rain vs dry > 0.5. The p-value comes from a cluster bootstrap over unit × calendar day, on AUC − 0.5.
  - **K11.** UBM > best PERM.
  - **K12.** UBM > HAND.
- **Secondary, not in the Holm family.**
  - Per-pair AUCs. These matter because some channels may be on dead stumps; the channel map has been requested from the authors.
  - An AUC for measured leaf wetness > 0 vs = 0 in rain-free hours (no rain ±3 h), using the same probe.
  - A within-site probe, refit on vineyard labels with leave-one-pair-out folds, as a reference for what the site allows.

### Phyclops conifer (descriptive only, no test)

The 400-Hz signal is averaged to 1 Hz and the pipeline runs unchanged. I'll report the UBM rain-probe score time course with the hand-noted rain times marked. One tree and one or two noted showers in the 72 hours of signal is too little for a test.

### Search

The second-site search is logged in `docs/11_second_site_search.md`. It covers Zenodo API queries, web searches, and the datasets named in PhytoNode and related papers.

## Verdict rule (fixed now)

- **Died.** K8 fails after Holm, so the result doesn't survive excluding possible maintenance days.
- **Weaker.** K8 holds but K9 fails, **or** K10 fails, meaning the probe doesn't transfer to the second site.
- **Stronger.** K8, K9 and K10 hold, and at least one of K11 or K12 holds.
- **Otherwise unchanged.**

Timing, dew and pop results (K1–K7) change the *explanation*, not whether the finding survives. They're reported as such.

## Limits stated in advance

- **Different setup at the second site.** The vineyard differs in species, country, year, logger, electrode type and gauge resolution. A null there can't tell "the finding is local" apart from "the sensor setup is different".
- **Synthetic pops.** These are a weaker test than expert-annotated human artifacts.
- **No pressure data.** Pressure isn't recorded at the ivy site, so the timing analysis can't test it.
