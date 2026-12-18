# Premortem: W6 BCI calibration with few trials

Written before any real fit. Assume the test failed or misled. These are the likeliest reasons, ranked.

## Boring twins (what could fake a UBM gain) and how each is ruled out

| twin | how it would fake a gain | ruled out by |
|---|---|---|
| Eye movements / blinks and temporal-muscle EMG time-locked to the cue or the flashed target | UBM tokens over frontal/temporal sites pick up EOG/EMG that differs L vs R or target vs non-target | Kill montage re-embedded without frontal/temporal channels. ds007221 HEO/VEO/EMG-only classifier, plus correlation of its accuracy with the UBM gain |
| Within-session drift (fatigue, electrode drying) with uneven class timing | Classes drift together with time; random splits reward drift trackers | Primary split is early → late. Random-split comparison is reported |
| Label-aware normalisation | z statistics computed on class-balanced subsets inflate z arms | z statistics use every task trial / flash of the subject, labels never touched; HAND gets the same privilege |
| Feature width at small k | A wide feature set plus LR behaves differently at k = 2 regardless of content | PERM twin has identical width and identical probe |
| Neighbour-flash contamination (ERP, 0.3-s SOA) | The token after a target also carries the target's P300 | Affects HAND epochs equally (0–0.8 s overlaps the next flashes); same epochs and test set for all arms |
| Selection on the same data | Picking the best of 12 arms on the test subjects | Selection on odd ds004362 subjects only; confirmation on even subjects, another lab and another paradigm |
| Oracle HAND choice | (works against UBM) | Declared; it makes any UBM pass conservative |

## Ranked failure modes

1. **UBM readout throws away what MI needs (spatial lateralisation, C3 vs C4).** tm and tt average over channels. Kill test: none needed, since this is the expected null. Diagnostic: the ch readout vs tm/tt on the selection half. If ch ≫ tm, the information is spatial, and UBM's tokens add little beyond per-channel band power.
2. **0.5-s patches are too coarse for the P300 (300–600 ms).** The flash-to-token alignment error is up to ±0.125 s, and two tokens = 1 s smears neighbouring flashes. Diagnostic: UBM-tt vs WM on ERP. A large UBM loss with UBM ≈ PERM means a timing-resolution failure, not missing information. The warm-start pooled UBM check tells whether information exists at all.
3. **k = 2 is so few that every arm sits near chance and differences are noise.** Kill test: the shuffled-label null (200 reps) must lie clearly below every arm, and per-k curves must rise with k. If HAND at k = 10 is not above the null 95th percentile, the dataset is uninformative and is reported as such.
4. **ds004362 has many poor MI performers (classic EEGMMIDB "BCI inefficiency"), so test sets of about 7 per class are very noisy.** Mitigation: 54 confirmation subjects × 30 draws. Diagnostic: report the gain separately for subjects whose HAND k = 10 BA ≥ 0.6. If UBM helps only in poor performers, that is noise.
5. **Plumbing: wrong cue timing, label coding or token indices.** Kill test: HAND must reach plausible published accuracies:
   - ds007221 graz L/R ≥ 0.65 at k = 20.
   - ds006593 xDAWN ≥ 0.70 at k = 20.
   - ds004362 L/R ~0.55–0.65.
   
   If HAND fails the sanity gate, the dataset result is BLOCKED rather than interpreted.

## Secondary risks
- **Graz runs span two sessions for 2 subjects (13 runs).** The early/late split is by sorted (session, run), so a session change can land in the test half. This is drift, and the early → late design accepts it.
- **CSP with 2 trials per class is degenerate.** Ledoit-Wolf covariances keep it defined; MDM and TS usually win at k = 2. The oracle best-HAND choice handles this.
- **Re-centring uses unlabelled test trials (transductive).** This is standard in BCI transfer (Zanini 2018) and is given equally to UBMz.
