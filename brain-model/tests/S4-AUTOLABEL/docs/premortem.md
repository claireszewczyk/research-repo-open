# S4 premortem: what the skeptics demand, boring twins and ranked failure modes

Written before the pre-registration hash and before any label was scored.

## 1. What a skeptical reviewer would insist on (and how it's folded in)
1. **"S2's κ 0.69 vs 0.53 was one post-hoc pair, and the LR had no domain adaptation."** The primary is now
   leave-one-lab-out over 4 labs. The comparator is the best of four supervised handcrafted classifiers (LR and
   LightGBM on HANDz, each with and without CORAL), picked per target lab on the test data. That oracle favours HAND.
2. **"You're comparing a vote to a classifier on different features."** Report kNN-HANDz and kNN-HAND+ART+AMP (same
   vote, handcrafted space), and LR-UBM* and LR-HANDz+UBM* (same classifier, UBM space). If kNN-UBM* wins, this shows
   whether the win comes from the vote or from the space.
3. **"Cohen's κ moves with stage prevalence. kNN may just inherit the archive's priors, which happen to match the
   target."** K-PRIOR: (a) a source-prior classifier (draws labels from the archive's stage mix) must stay far below
   kNN-UBM*; (b) the supervised arms also get label-free EM prior adaptation (Saerens et al. 2002), and kNN-UBM*
   must still beat the best of those (CI > 0).
4. **"Night-level dependence."** Every CI is a bootstrap over target nights. The paired permutation swaps the two
   arms' predictions night by night. Holm across the 4 target labs.
5. **"Multiple arms and k values."** k = 10 and the S2 majority vote (ties go to the lowest class index) are fixed in
   advance. k = 5, k = 20 and the distance-weighted vote are reported only.
6. **"Wake drives it again."** K-WAKE: rerun everything 4-class with Wake removed from the archive and from target
   scoring. Per-stage F1 is reported.
7. **"One lab carries it."** The pass needs 3 of 4 target labs. K-SOURCE drops each source lab from the archive in
   turn. The 12 ordered single-lab pairs must favour kNN-UBM* in at least 7 of 12.
8. **"Hubness."** K-HUB: CSLS re-ranking (archive-item penalty from the target lab's own windows) must keep kNN-UBM*
   ahead of the best supervised arm. k-occurrence skew is reported.
9. **"Label leakage through normalisation."** Normalisation uses per-night z over all kept epochs (scored or not),
   with no label. Global standardisation is fitted on the archive only. CORAL uses only unlabelled target-lab
   statistics. Each night is processed in its own process.
10. **"Is UBM doing anything?"** kNN-PERM (permuted weights, seed 7) must be beaten with CI > 0. A label-permutation
    null (archive labels shuffled within each archive night, neighbour lists fixed, 1,000 reps) must give p < 0.05.

## 2. What an artifact-hunting signal engineer would insist on
1. **EOG/EMG leaking through frontal EEG.** K-ART compares kNN-UBM* with the best supervised classifier on
   HANDz + ART + AMP: artifact features from a 0.3 Hz high-passed, un-notched, un-low-passed signal, plus EOG1 and
   amplitude/line noise. S2's post-hoc dent came exactly from HAND+ART, so here it is a kill.
2. **Channel/montage mismatch between labs.** Every lab gives F4, C3, C4 and O2, mastoid-referenced. K-CHANNEL
   re-embeds UBM from C4 alone and restricts HAND to the C4 columns.
3. **Sampling-rate and filter differences.** Everything is resampled to 256 Hz, and UBM input is band-passed
   0.1-35 Hz. HMC is hardware low-passed at 35 Hz, so its 30-45 Hz ART features are mostly noise floor. Per-night z
   absorbs level, but this is noted. ZAN and BOAS go up to 100+ Hz.
4. **Lab fingerprint.** UBM identifies the lab at 0.78-0.97 (W3/W5). A neighbour vote can only exploit that if
   archive and target share a lab. Leave-one-lab-out forbids that by construction. Lab-ID accuracy is reported for
   UBM*, PERM and HANDz.
5. **Unscored or edge epochs.** Only epochs with expert stages are scored or piled. Unscored epochs (lights-on,
   artefact) stay in the per-night z only.
6. **Record length.** Every 3rd epoch is used (frozen W6/S2 stride), so every night contributes about 250-350
   epochs. Pooled κ weights nights by length. This is noted.

## 3. Boring twins (what could produce a "UBM wins" result without UBM understanding sleep)
- **T1 prior match:** kNN reproduces the archive's stage mix, which suits κ when the target's mix is similar. → K-PRIOR.
- **T2 artifact/EOG:** Wake and REM recognised from eye movement and muscle that leak into F4/O2. → K-ART, K-WAKE.
- **T3 random-feature kNN:** any high-dimensional random projection with per-night z plus kNN might transfer well. →
  kNN-PERM and the label null.
- **T4 classifier miscalibration under shift:** supervised arms trained on z-features may be off under label shift, and
  kNN is not. → EM prior adaptation and CORAL.
- **T5 one odd lab:** e.g. HMC's 35 Hz hardware filter makes HAND's beta/SEF features shift between labs. → 3-of-4
  rule, K-SOURCE, pairs condition.
- **T6 hub items:** a few archive epochs dominate the neighbour lists. → CSLS.

## 4. Premortem: "it is 6 months later and this result fell apart. Why?" (ranked by likelihood)
1. **CORAL/LightGBM closes the gap.** S2's LR had no adaptation and only one source lab. With 3 source labs and an
   oracle pick of 4 supervised variants, the supervised side probably catches up (W3: tuned GBM-HAND LOLO κ 0.635).
   Most likely outcome: kNN-UBM* ≈ best supervised (|Δ| < 0.05) → NULL or WEAK.
2. **The S2 hint was Surrey→BOAS-specific.** BOAS→Surrey was only 0.505 vs 0.488. A pair-specific effect fails the
   3-of-4 rule.
3. **The Wake share of κ.** UBM's retrieval edge was largest for Wake (S2: +0.15 BOAS). κ gains may vanish 4-class.
4. **ART catches it.** BOAS and ZAN have high-bandwidth EEG, so artifact features are informative there.
5. **Pipeline issue in a new loader** (ZAN or HMC). Pre-flight checks label counts per lab; any loader fix is logged in
   deviations.md before looking at metrics.
6. **HMC was the W6 development set** on which the UBM* recipe (base, per-channel, z) was chosen, and ZAN (ds007181)
   was a W6 test set. So these labs are not "fresh" for UBM* as a retrieval recipe. They are fresh for cross-lab
   auto-labelling. The BOAS nights (persons 26-41) are disjoint from S2's; the Surrey nights are the same 19 as S2.

## 5. Predictions (before looking)
Most likely verdict: **NULL or WEAK.** kNN-UBM* L0 LOLO κ ≈ 0.60-0.65 per lab. The best supervised HANDz arm (with
CORAL) is ≈ 0.60-0.66. Δ is in [−0.03, +0.04] in most labs, with perhaps one lab ≥ +0.05. K-WAKE is likely to remove
most of any gain. Supervised arms catch up by L3 at the latest.
