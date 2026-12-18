# Results

Every number is in results/analysis/main.json; the tables are in results/results_table.md.

## 0. The idea as posed: BLOCKED (decided before any data)

No reachable public EEG has improvised vs composed/memorised passages within a performer:
- ds003570 is a listening task with a group label.
- ds008427 is 403 on S3.
- I searched 2,584 OpenNeuro READMEs and Hugging Face.

The movement-matched, within-performer, cross-dataset design couldn't be built. Everything below is the **logged SUBSTITUTE** test.

## 1. Sample

- 40 subjects screened (results/screening.csv). The screening script never read labels.
- **10 excluded**, all because of broken uploads:
  - 6 unreadable .set headers: 003, 004, 005, 013, 019, 022
  - 4 truncated to under 200 s: 007, 010, 025, 026
- Two included files are about 8% short (001, 030).
- Final n = 30: 18 Imp (14 M, 4 F) and 12 Cl (4 M, 8 F).

## 2. Pre-registered primary family (person-level AUC, Imp positive)

| | AUC [95% CI] | predicted |
|---|---|---|
| UBM | **0.505** [0.29, 0.72] | 0.68 |
| PERM | 0.449 [0.23, 0.66] | 0.63 |
| HAND (31 features) | 0.440 [0.23, 0.67] | 0.70 |
| UBM+HAND | 0.491 [0.28, 0.70] | 0.71 |

| Hypothesis | ΔAUC [95% CI] | p | Holm |
|---|---|---|---|
| S-H1 UBM > HAND | +0.065 [-0.12, +0.23] | 0.24 | 0.95 |
| S-H2 UBM > PERM | +0.056 [-0.16, +0.28] | 0.30 | 0.95 |
| S-H3 UBM > shuffled null (200 reps) | obs 0.458 (seed-0 split) vs null mean 0.507, 95th pct 0.732 | 0.66 | 0.95 |
| S-H4 UBM+HAND > HAND | +0.051 [-0.12, +0.21] | 0.27 | 0.95 |

PERM against its own null: obs 0.292, p = 0.91.

**Substitute verdict by the pre-registered rule: NULL** (UBM doesn't beat the null). The second-dataset test is BLOCKED (declared in advance).

## 3. Kill tests (they can't "kill" a null, but they're reported as pre-registered; 3 repeats)

| Test | UBM | PERM | HAND |
|---|---|---|---|
| K3 EMG gate (80% windows kept) | 0.440 | 0.370 | 0.352 |
| K4 eye/blink gate (80% kept) | 0.495 | 0.394 | 0.380 |
| K5 first half of session | 0.491 | 0.440 | 0.361 |
| K5 second half | 0.444 | 0.440 | 0.454 |
| K1c features z-scored within sex | 0.481 | 0.403 | 0.398 |
| K1b within men (14 Imp / 4 Cl) | 0.518 | 0.607 | 0.607 |
| K1b within women (4 Imp / 8 Cl) | 0.438 | 0.219 | 0.219 |

Person-level twin models (CV): sex-only 0.519, age+handedness 0.583, behaviour 0.153, nuisance 0.301. See §5, item 1, before reading anything into these.

## 4. Post-hoc diagnostics (exploratory; deviations #13-14)

- **Fit-free univariate person AUCs:**
  - Sex (M) separates the groups at **0.722**.
  - Behaviour (deviant-detection accuracy) 0.461, age 0.447, 60 Hz residual 0.565, truncation 0.484.
- **Best single HAND feature:** occipital 30-75 Hz relative power at 0.731. Max-T permutation over all 31 HAND features gives p = 0.43 (1,000 perms), so no single handcrafted feature separates the groups beyond chance either.
- **Mean within-fold AUC for the UBM window probe:** 0.486 (sd 0.28, 15 folds). This confirms the pooled null isn't a pooling artefact hiding a UBM signal. The PERM and HAND within-fold runs were stopped for time (deviation #15). The UBM one is the one that matters.

## 5. Weird things, ranked by danger (could-be-silently-wrong first)

1. **Pooled cross-validation produces below-chance AUCs on person-level models (n = 30).**
   - Sex-only scores 0.52 in CV but 0.72 fit-free. Behaviour scores 0.15 in CV against 0.46 fit-free. PERM's seed-0 split gives 0.29.
   - This is the known small-n "anti-learning" artefact: class-balanced refits shift each fold's intercept with its held-out class mix.
   - **Consequence:** the pre-registered comparisons "UBM vs behaviour" (p = 0.006) and "UBM vs nuisance" (p = 0.03) look significant but are artefacts of depressed baselines. **Don't cite them.**
   - It doesn't rescue UBM: UBM's within-fold mean, which isn't affected by pooling, is also at chance (0.49).
   - Any future person-level study at this n should report within-fold or leave-one-out-with-fixed-C AUCs.
2. **Non-random exclusion.** 10 of 40 uploads are broken (6 Imp, 4 Cl). The surviving sample is still unbalanced and smaller than the dataset claims. Someone using this dataset with MNE's default reader would also lose sub-001 and sub-030, which MNE refuses because they're truncated.
3. **Group ≈ sex** (fit-free AUC 0.72). If any model had "worked", the sex twin would have been the first explanation. Within-sex cells are tiny (4 Cl men, 4 Imp women).
4. **Occipital 30-75 Hz power is the top HAND feature** (higher in improvisers). It isn't significant after max-T, and in this band it's most likely muscle or sex-linked, not musical training.
5. **Line-noise residual varies a lot between people** (log ratio -2.7 to -5.1). That points to inconsistent recording conditions, but it doesn't track group (0.565).

## 6. Predictions vs outcome

I predicted UBM 0.68 / HAND 0.70 / sex-only 0.79 and a KILLED-by-sex verdict. The reality was flatter: nothing separated the groups at all, so the sex twin never got the chance to explain a win. HAND didn't tie UBM at a high level as in wave 1; both sit at chance.
