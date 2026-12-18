# Preregistration: W2 #76 (improvisation), with the logged dataset swap

Frozen 2026-12-16, before any EEG sample from ds003570 was downloaded. Its SHA-256 is in docs/00_hashes.txt. Metadata already seen: participants.tsv (group, sex, age, handedness), channels.tsv, eeg.json, one events.tsv (sub-005) and S3 file sizes. No EEG signal was seen.

## A. The idea as posed: BLOCKED

H0-idea: within performer, improvised vs composed/memorised passages separate on frozen UBM features better than PERM and HAND, with the movement-matched design, and transfer ds003570 → ds008427.
- ds003570 has no performance conditions (it's a listening oddball task; "improvisation" is a between-group trait).
- ds008427's EEG, events and README return 403 on S3.
- A search of all 2,584 OpenNeuro READMEs and Hugging Face found no replacement with that contrast (docs/01).

**Verdict for the idea as posed: BLOCKED. This is fixed now and won't change with any result below.**

## B. Logged swap: substitute question on ds003570 (labelled SUBSTITUTE)

**S-H1 (primary):** person-level classification of group (Imp = 1, Cl = 0) from passive-listening EEG. UBM-small frozen features beat HAND.
**S-H2:** UBM beats PERM (the same encoder with each parameter tensor's entries permuted, seed 0; round 1's `permuted()`).
**S-H3:** UBM beats the shuffled-label null (200 reps; group labels permuted across people, whole pipeline re-run).
**S-H4:** UBM+HAND (concatenated) beats HAND.
**Second-dataset test: BLOCKED** (no second public set with this label). Declared now.

### Data and screening (applied before labels are joined)
- All 40 subjects, `sub-XXX_task-AuditoryOddballChords_eeg.set/.fdt`, downloaded one at a time, windowed, then the raw file deleted.
- Include a subject if, after loading: sample rate ≥ 200 Hz, duration ≥ 600 s, and at least 10 of the 13 montage channels are non-flat (std > 1e-7 V) and not railed. Exclusions are logged to results/screening.csv, and the script that writes it never reads participants.tsv.
- Montage (13 channels): Fp1, Fp2, F3, Fz, F4, C3, Cz, C4, P3, Pz, P4, O1, O2.
- Signal: data as stored (common reference), passed through the official UBM processor (resamples to 200 Hz, notch, low-pass), using round 1's common.py `make_raw`/`preprocess`.
- Windows: 8 s, non-overlapping, starting 10 s into the file. **Up to 150 windows per person**, spaced evenly across the whole recording (a budgeted subset). The index of each window within the session is kept for K5.

### Features
- **UBM:** encoder("small") tokens, mean over tokens → 384-dim per window.
- **PERM:** the same with permuted weights (seed 0) → 384-dim.
- **HAND** (a music-cognition / EEG lab set, per window; regions: frontal = Fp1, Fp2, F3, Fz, F4; central = C3, Cz, C4; parietal = P3, Pz, P4; occipital = O1, O2):
  - log relative band power, delta 1-4, theta 4-8, alpha 8-13, beta 13-30, EMG/gamma 30-75 Hz, per region: 25
  - frontal theta/alpha ratio, frontal alpha asymmetry log(F4α) - log(F3α), Fp delta 0.5-3 Hz (blink proxy): 3
  - 1/f aperiodic slope (log-log fit, 2-40 Hz, excluding 7-14 Hz) per region: 4
  - Hjorth mobility and complexity (channel mean): 2
  - line length and log variance (channel mean): 2
  - 40 features in all.
- **Nuisance (K7):** 60 Hz residual ratio from the raw data before the processor, log total variance before scaling, flat-channel count, original sample rate, recording duration (per person).
- **Behaviour (K6):** per person, counts of the event values that start with "Correct" divided by the number of deviant trials. Taken from events.tsv.

### Probe and evaluation
- Window-level probe: round 1's `make_probe` (StandardScaler + balanced logistic regression, C grid 1e-3..100, inner 5-fold CV). The inner folds are grouped by person, which deviates from round 1's StratifiedKFold so that no person is in both inner train and validation.
- **Outer split:** 5-fold stratified by group over *people*, repeated 10 times (seeds 0-9). Person score = mean window P(Imp) on held-out folds, averaged over repeats.
- **Metric:** person-level ROC AUC (n = included people).
- Person-level models (sex-only, age+handedness, behaviour, nuisance) are logistic on person rows with the same outer splits.
- **Comparisons:** person-bootstrap (2,000 resamples of people) of the AUC difference, giving a one-sided p. The null for S-H3 is p = (1 + #null AUC ≥ obs)/(1 + 200).
- **Holm** across the four primary-family p-values (S-H1..S-H4), α = 0.05.

### Kill tests (all run, all reported, UBM and PERM side by side)
- **K1 sex:**
  - (a) sex-only model AUC;
  - (b) within-sex AUC = mean of UBM person AUC among men and among women (strata with ≥ 3 per group are used; otherwise the stratum is reported as n/a);
  - (c) re-fit with features z-scored within sex using training-fold statistics.
  - **Kill if** (b) < 0.60, or (c) < 0.60, or UBM AUC ≤ sex-only AUC + 0.05.
- **K2:** age+handedness model. Kill if ≥ UBM.
- **K3 EMG gate:** drop windows with HAND 30-75 Hz frontal+temporal-proxy relative power above the pooled 80th percentile, then re-run UBM. Kill if AUC falls below 0.60.
- **K4 eye gate:** the same for Fp delta.
- **K5 time in session:** first-half windows only, and second-half only. Kill if either is < 0.60.
- **K6 behaviour:** behaviour-only model. Kill if ≥ UBM.
- **K7 nuisance:** nuisance-only model. Kill if ≥ UBM. Also report UBM+nuisance vs nuisance.
- **K8:** the 200-rep shuffled null (S-H3).

### Thresholds for the substitute verdict (it is reported separately from the idea's BLOCKED)
- **STRONG:** S-H1..S-H4 all pass Holm, UBM AUC ≥ 0.75, and no kill fires.
- **WEAK:** UBM beats null and PERM, but not HAND, or one kill fires partially.
- **NULL:** UBM doesn't beat the null.
- **KILLED:** UBM beats the null but K1, K6 or K7 fires.

### Predicted numbers (mine, before data)
UBM 0.68, PERM 0.63, HAND 0.70, UBM+HAND 0.71, sex-only 0.79, within-sex UBM 0.55, behaviour 0.65, nuisance 0.60. **Predicted substitute verdict: KILLED by sex (K1), or NULL.** Predicted idea verdict: BLOCKED (fixed).

### Budget
40 people x 150 windows x 2 encoders. Raw data is streamed (about 39 GB in all) and deleted after windowing. If total time is over 3 h, cap at 100 windows per person and log it as a deviation before analysis.
