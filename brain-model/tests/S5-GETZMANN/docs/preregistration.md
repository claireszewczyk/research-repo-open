# S5 pre-registration: label-free retrieval on a named held-out dataset (Getzmann lifespan rest, ds005385)

Written 2026-12-18 before any retrieval metric on real data existed. The SHA-256 of this file, the code and the unit
lists is in `docs/00_hashes.txt`. Label-free feature caching started before the hash (as in W6 and S2, logged as D-1).

## 0. Why this test

S2 confirmed the label-free retrieval effect on three labs absent from UBM pretraining. A1 found that UBM publishes no
held-out list, but the paper says NeuralBench primary datasets are left out of pretraining whole. ds005385
(Getzmann2024Resting) is the NeuralBench age/sex primary, so it is a *named* held-out set. It is also much larger
than S2's labs. This test asks: does UBM* beat the hardest handcrafted arm (HAND+ART+AMP) at finding other people's
windows in the same eye state, on data UBM provably never saw, at about 300 people?

## 1. Data (checked before hashing)

- **ds005385** from `https://s3.amazonaws.com/openneuro.org/ds005385/` (v1.0.3, CHANGES 2025-05-05). Licence **CC0**
  (dataset_description.json). 608 participants aged 20-70, Dortmund Vital Study, consented, de-identified BIDS.
- Layout: `sub-XXX/ses-{1,2}/eeg/sub-XXX_ses-N_task-{EyesClosed,EyesOpen}_acq-{pre,post}_eeg.edf`.
  Each file is one ~3-min condition (EC or EO), 1000 Hz, 64 EEG + Status, BrainAmp DC, FCz reference, 10-20 actiCAP.
  So **EC and EO are separate files.** events.tsv has only a `boundary` at 1 s.
- Checked on sub-001: EC file O1 alpha/theta ratio 12.8, EO file 0.38; Fp1 0.3-2 Hz power about 200x higher in EO
  (blinks). The file labels are right.
- EDF header start times are the 2024-05-22 BIDS-conversion stamps (EyesOpen always written ~3 s before EyesClosed,
  checked on 40 people). They are NOT acquisition times and are not used anywhere (they would leak the label).
  Real recording order (EO first or EC first) is not in the data. See premortem: session order is **untestable** here.
- participants.tsv: `session1`, `late_ses1` ("late triggers; datasets probably not continuous"). 91 session-1
  participants have late_ses1 > 0 and are excluded. 0 have missing files. 517 eligible.
- Units used: **ses-1, acq-pre** EyesClosed + EyesOpen (before the 2-h task battery). acq-post and ses-2 are not used.
- **Draw (code/make_lists.py, fixed now):** seeded (20261218) random draw stratified by age band [20,30) [30,40)
  [40,50) [50,60) [60,71), **60 per band = 300 people** (eligible per band 114/97/98/109/99). Ranked reserve per band
  replaces, in order, any unit whose files fail to load. Age is used only for this draw and for one descriptive
  group-level table (P1 delta by age band). Nothing about any person is predicted. No person-matching.
- **P2 reference labs (absent from pretraining per A1):** ds004148 (CC0; first 40 sorted subjects with ses-session1
  eyesclosed + eyesopen, 500 Hz, 5 min each, separate files) and ds003478 (CC0; S2's list, first 40 sorted
  subjects with run-01; EO/EC 1-min blocks inside one recording, S2 block table).

## 2. Frozen recipe (unchanged from S2)

- Channels: the 19 TEN20 channels (present in all three datasets; S2's eyes recipe).
- Windows: 8 s, tiling each file from 2 s, stride 8 s (S2 `eyes_unit`).
- **UBM\*** = UBM-base (`universal_brain.load_encoder("base", device="eeg")` + `load_processor`), per-channel pooled
  token mean, **z per unit over all its windows (label-free)**, then global standardisation, cosine, no training.
- **PERM** = same encoder with every tensor's weights permuted (torch generator seed 7).
- HAND, AMP, ART definitions copied unchanged from S2 `s2lib.py` (HAND: per-channel spectral/Hjorth + coherence;
  AMP: per-channel log RMS + line-noise ratio; ART: per-channel 30-45 / 20-30 Hz log power, kurtosis, max |diff|,
  frontal Fp1/Fp2/F7/F8 0.3-2 Hz absolute and relative power). ART is computed from EEG only (no EOG channels exist in
  ds005385; for consistency the ds003478 HEOG/VEOG are not used either).
- **Unit definition (the one adaptation, forced by the file layout).** In S2 one recording contained both states,
  so "z per recording" kept the state contrast. Here a per-file z would subtract each state's own mean and erase
  the label for every arm. So **unit = one person's ses-1 acq-pre EC file + EO file**. Each file is filtered and
  processed separately; the z statistics use all windows of both files, with no reference to labels. Same for
  ds004148. ds003478 stays one recording per unit, as in S2.
- Implementation note: z and standardisation are stored as float32 (memory); otherwise identical to S2.

## 3. Arms

UBM\*, PERM, HAND (raw/z/zw; HAND\* = best), ART (raw/z/zw; ART\* = best), AMP (raw/z), TIME (raw/z), FILE (raw/z),
**HAA = HANDz + ARTz + AMPz concatenated** (S2 posthoc.py's hardest arm; the primary comparator).
Reported only: UBM-base per-channel raw, UBM-base token-mean z, PERM raw.

New, pre-registered twins:
- **ART gets blink features:** frontal EOG proxy = mean(Fp1, Fp2) band-passed 0.5-8 Hz; per window blink count per
  minute (|peaks| above a per-unit threshold = 4 x robust SD over all windows of the unit, >= 0.3 s apart,
  width 0.025-0.5 s) and log peak-to-peak. EMG band power is already in ART (20-30, 30-45 Hz).
- **TIME twin:** position in the file (minutes; fraction of file).
- **FILE twin (file-ID / recording-block twin):** file-level, non-brain properties copied to every window of the
  file: log duration, channel count in the file, log absolute 50/60-Hz line power, log mean |DC offset| over
  posterior channels (electrode polarisation / impedance era), number of near-flat channels.

## 4. Hypotheses and primary outcomes

- **P1 (primary).** Getzmann, all labelled windows as queries, neighbours from OTHER people only (all 300 people in
  the pile). Metric macro P@5 over the two classes (EC = 0, EO = 1). Contrast Δ1 = UBM\* - HAA.
  **Pass** = Δ1 >= +0.03 AND Holm-adjusted p < 0.05, where p = max(subject-cluster bootstrap p, label-permutation
  p) AND subject-cluster bootstrap 95% CI lower bound > 0 AND UBM\* - PERM cluster-bootstrap CI lower bound > 0.
  - Bootstrap: 2,000 resamples of people with replacement, paired, macro recomputed each time.
  - Label-permutation null: 1,000 within-person permutations of the labels (keeps each person's composition),
    neighbour lists fixed; p = (1 + #null >= Δ1) / 1001.
- **P2 (secondary, frozen transfer).** Every Getzmann labelled window gets the majority label of its 10 nearest
  labelled windows drawn ONLY from ds004148 + ds003478 (80 people). Per arm: z per unit within each lab, global
  standardisation fitted on the union of query and pile, cosine. Metric balanced accuracy (pooled windows).
  Δ2 = BA(UBM\*) - BA(HAA). **Pass** = Δ2 >= +0.03 AND Holm-adjusted p < 0.05 (p = max(cluster-bootstrap p over
  Getzmann people, within-person label-permutation p, 1,000 reps)) AND cluster-bootstrap 95% CI lower bound > 0.
  UBM\* - PERM reported.
- **Holm** across {P1, P2} for the headline. Each reported separately.

## 5. Kill tests (on P1; comparator HAA; S2's set plus the file twin)

A kill fires if any of these holds:
1. **AMP (symmetric amplitude/line-noise residualisation):** residualise BOTH arms on AMPz (OLS with intercept);
   kill if the cluster-bootstrap CI lower bound of the residualised Δ is <= 0.
2. **ART (artifact twin incl. blink rate, EOG-proxy frontal power, EMG band power):** (a) as an arm: ART\* macro P@5
   >= UBM\* - 0.01; (b) as residualisation of both arms on ARTz: CI lower bound <= 0.
3. **TIME twin:** (a) TIME\* >= UBM\* - 0.01; (b) residualisation on TIMEz: CI lower bound <= 0.
4. **FILE twin:** (a) FILE\* >= UBM\* - 0.01; (b) residualisation on FILEz: CI lower bound <= 0.
5. **Hubness:** CSLS (k = 10) Δ <= 0, or mutual-NN Δ <= 0.
6. **Class:** leave-one-class-out Δ <= 0.01 for either class (with two classes = the other class's Δ).
7. **Equal count:** same number of windows per (person, class) (5 seeded subsamples); kill if mean Δ < 0.03.
8. **Leave-one-subject-out:** kill if the minimum LOSO Δ < 0.03.
Reported, not kills: residualisation on all twins jointly (AMP+ART+TIME+FILE), ART+AMP jointly, Spearman of per-person
Δ vs (EO - EC window count), per-person sign test, UBM vs HAND\*, mAP.

## 6. Verdict rule

- **STRONG:** P1 and P2 pass and no kill fires.
- **KILLED:** P1 passes before kills but a kill fires.
- **WEAK:** P1 passes with no kill but P2 fails; or P2 passes but P1 fails; or any primary Δ > 0 with Holm p < 0.05
  but below the +0.03 bar.
- **NULL:** none of the above.
- **BLOCKED:** data cannot be obtained.

## 7. Descriptive (pre-registered, no verdict weight)

- **Scaling curve:** P1 Δ when the pile holds only N random other people (N = 10, 30, 60; 5 seeds; up to 4,000 query
  windows from people outside the pile) and with all people (= P1).
- P1 Δ by age band (group level only).
- P2 per reference lab alone; supervised LR on HANDz trained on the reference labs (secondary comparison).
- Within-Getzmann label transfer: kNN-10 (UBM\*, HAA) vs LR and LightGBM on HANDz, 10 subject-grouped folds.

## 8. Power and predicted numbers

- About 300 people x ~45 windows (~13,500 windows). S2's eyes lab (40 people) had per-person Δ SD around 0.1-0.15;
  with 300 people the cluster-bootstrap SE of Δ1 should be about 0.007-0.01, so a true Δ1 of +0.04 passes the +0.03
  bar's CI condition with probability well above 0.8; a true Δ1 of +0.03 sits on the bar (about 50%).
- Predictions (written before seeing anything):
  - UBM\* macro P@5 ≈ 0.90; HAA ≈ 0.86; **Δ1 ≈ +0.04** (plausible range -0.01 to +0.07). Ceiling is a risk: EC/EO
    is an easy contrast and handcrafted alpha features are strong.
  - PERM ≈ 0.70; UBM\* - PERM ≈ +0.20.
  - P2: BA UBM\* ≈ 0.85, HAA ≈ 0.80, **Δ2 ≈ +0.05** (wide: lab fingerprints, 1000 vs 500 Hz).
  - ART\* (with blink rate) ≈ 0.80: blinks are a strong EO marker, so kill 2a is the most likely kill.
  - FILE\* ≈ 0.6-0.7 (line power and DC offset may differ between the two files of a person).
  - Most likely verdict before data: WEAK or STRONG, roughly evenly.
