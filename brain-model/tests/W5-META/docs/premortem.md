# Skeptic's demands, boring twins, premortem and kill tests

Written with the pre-registration, before any score was computed.

## Skeptic's demands

1. **One baseline, fixed before seeing data.** Earlier estimates used HAND, HANDz or HAND+HANDz, with and without context. Here it is HAND+HANDz with ±2-epoch context, the same probe for every arm, and settings that are never tuned per arm.
2. **People held out, inside one lab.** GroupKFold by person, one night per person, the same folds for every arm.
3. **More than two labs, pooled honestly.** Five labs on three hosts, a random-effects model with Hartung–Knapp intervals (wide when k is small), and heterogeneity reported.
4. **Learned weights, not width.** Every UBM arm has a PERM twin with the same width, so a gain from extra columns or random projections shows up in PERM too.
5. **No label-dependent normalisation.** HANDz, EXGz, UBMz and PERMz statistics come from label-free whole-night samples. W4 UBMz showed the label-balanced sample inflates z-scored arms by 0.01–0.02.
6. **A tuned non-linear baseline.** A linear probe on HAND may leave signal on the table that UBM simply re-expresses. The tuned GBM arm checks this.
7. **Not N3 in two people.** The W4 edges finding was that half the BOAS-old gain was N3 in two people, where z-scoring had erased amplitude. The baseline keeps raw HAND, and per-person gains, leave-two-out and per-stage F1 are reported.
8. **Not EOG/EMG and not clock time.** UBM sees only scalp EEG, but REM and wake are partly an eye and muscle problem, and stage mix changes over the night. K4 and K5 add those to the baseline.
9. **Not one lab.** Leave-one-lab-out on the pooled estimate.
10. **Predictions and the verdict rule written down first.** See preregistration §5 and §7.

## Boring twins: what else could produce a "UBM gain"

| twin | how it would fake the gain | control |
|---|---|---|
| T1 width / regularisation | Adding ~3,800 standardised columns changes the effective L2 penalty and can shift class boundaries | PERM-base and PERM-small arms with identical width; P2 |
| T2 amplitude/scale | UBM's processor rescales signals, so a gain could come from normalisation, not content | HAND keeps raw µV and HANDz adds per-night scaling, so both are already in the baseline; UBMz vs UBM |
| T3 context | UBM windows span 16 s and could carry neighbour information that the baseline lacks | every arm gets the same ±2-epoch context |
| T4 EOG/EMG leakage into frontal EEG | F3/F4 pick up eye movements, so UBM may just be a better eye-movement detector | K4: EXG+EXGz in the baseline |
| T5 time-of-night | Embedding drift over the night (electrode impedance) correlates with stage mix | K5: time features in the baseline |
| T6 a few people | A handful of nights with unusual amplitude dominate kappa | per-person Δ distribution, leave-top-two-out, all leave-two-out pairs (K3) |
| T7 one lab | One lab with a weak montage (e.g. HMC's 4 channels) or a special population drives the pool | K6 leave-one-lab-out; per-lab forest plot |
| T8 under-fit baseline | A linear probe on HAND is weak; UBM supplies non-linear combinations HAND could provide with a better probe | K2 / S4 tuned GBM |
| T9 filter setting (HMC) | HMC's 35 vs 128 Hz hardware filters could separate patients, not stages | all HMC EEG/EOG low-passed at 35 Hz before both HAND and UBM |
| T10 label noise floor | Scorer disagreement caps kappa near 0.75–0.8, so small Δ may be within noise | bootstrap CIs, shuffled-label null, SESOI with equivalence reporting |

## Premortem: it's a month from now and the result was wrong. Why?

1. **"It was the probe."** C = 0.1 with balanced classes might favour high-dimensional arms. PERM twins guard against this. If PERM also gains, the result is width (K1).
2. **"Kappa is unbalanced, and it was mostly N2."** With natural proportions, N2 dominates kappa, so a gain that only improves N2/N3 borders would look big. Per-stage F1 is reported for all five stages.
3. **"The sampling rule over-sampled transitions."** Runs are placed label-free, so they should reflect the night's natural mix. Stage counts per lab are reported against the full-record counts.
4. **"UBMz used the evaluated epochs for its statistics."** True, but it is label-free: the statistics use no labels, the same as HANDz using the whole night. This is stated plainly.
5. **"HMC's 35 Hz low-pass handicapped UBM."** Possible. This shows up as a smaller HMC Δ and possibly heterogeneity, and K6 checks whether dropping HMC changes the answer.
6. **"EESM19's QC rule picked later sessions."** Nights failing the finite-channel check are skipped by a fixed rule, and which session was used is recorded.
7. **"Fewer people than planned."** If EESM19 or SURREY loses people to QC, SEs grow. Lab size and its weight are reported.
8. **"A bug made A1 and A3 identical, or a fold leak."** The `--dry` run on synthetic data checks that a planted signal is found and that a no-signal block gives Δ ≈ 0. Folds are by person, with assertions.
9. **"The null was mis-specified."** The shuffled-label null permutes stages within a person, which keeps each person's stage mix and tests only whether extra columns create Δ out of nothing. The PERM contrast is the real control.
10. **"Power."** At a true Δ of +0.015, P1 has about 0.3–0.4 power. A NULL would therefore not show the gain is absent. Equivalence-style reporting says which it is.

## Kill tests (fixed thresholds, see preregistration §5)

- **K1:** PERM-base matches UBM-base (the P2 CI includes 0).
- **K2:** a tuned GBM HAND leaves less than half the gain (κ(G1) − κ(G0) < ½·Δ_P).
- **K3:** N3 has the largest F1 gain *and* dropping the top two people per lab halves the gain.
- **K4:** with EOG/EMG features in the baseline, less than half the gain remains.
- **K5:** with time-of-night features in the baseline, less than half the gain remains.
- **K6:** dropping any one lab moves the pooled estimate below half (or below 0).
