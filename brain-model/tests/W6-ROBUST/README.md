# W6 robustness under signal damage

**Verdict: NULL.** When sleep recordings are damaged on purpose, Meta's Universal Brain Model (UBM, frozen, encoder only, CPU) doesn't hold its sleep-staging accuracy better than z-scored handcrafted features. That holds in both labs and with both probes. Its one large win, on missing electrodes, is matched by a copy of UBM with shuffled weights, so it isn't learned. Full paragraph in `verdict.md`. The plain-English version is in `dinner_version.md`.

**Another round in this direction?** No. Damage robustness doesn't separate UBM from a shuffled copy of itself. The test didn't pass, so there are no "next 3 tests". The one exploratory lead (a small artefact-tolerance edge, with LightGBM only) is described in `docs/results.md`, weird result 2.

## What's here

| File | What it is |
|---|---|
| `verdict.md` | One paragraph, starting with the call |
| `dinner_version.md` | Three short paragraphs, no jargon |
| `docs/preregistration.md` | Design, hypotheses, power, kill tests, thresholds and predictions, written before any real fit |
| `docs/00_hashes.txt` | SHA-256 of the pre-registration, premortem and code, written 2026-12-17T23:08Z before the first real build. The pre-registration hash still matches (9aa63cbc…b0b1). |
| `docs/premortem.md` | Five ranked ways this could fail or mislead, each with its kill test |
| `docs/deviations.md` | Everything that changed after the hash, each logged before the affected results were read |
| `docs/results.md` | Every headline number, per-type breakdown, nulls, secondary analysis, and weird results ranked by danger |
| `results/HMC/`, `results/ZAN/` | `results.json` (all contrasts, CIs, nulls, kill tests, clamp stats), `arm_summary.csv`, `kappa_by_condition.csv` |
| `results/verdict_mechanical.json`, `results/tables.md` | Cross-lab decision rules applied by code, and full tables |
| `code/` | `rerun_all.sh` runs everything after `download.sh`. The library, damage, prep, build, analysis and verdict scripts are alongside it. |

## Design in brief

- **Data.** HMC sleep staging (Hugging Face mirror dronefreak/HMC-Sleep-Staging, CC BY 4.0), 24 nights. OpenNeuro ds007181 (CC0), 20 nights. One night per person, manual AASM labels, and 48 label-free, evenly spaced epochs per night. Each lab is analysed separately, with 5-fold cross-validation grouped by person.
- **Damage.** Applied to the test nights only, before each arm's preprocessing. There are 7 types at 3–4 levels each, 26 damaged conditions plus clean:
  - pink noise
  - channel dropout
  - electrode-label swaps
  - cheap hardware (64/100 Hz and 8-bit)
  - 50 Hz line noise
  - real EOG and EMG artefacts from another person's night
  - 0.5–2 Hz baseline wander
- **Arms.** Handcrafted sleep features, raw (HAND) and z-scored per recording (HANDz). A robust median/IQR version (HANDrob). UBM small and base, raw and z-scored, alone and added to HANDz. A shuffled-weights twin (PERM) for every UBM arm.
- **Probes.** Logistic regression and LightGBM, trained on clean nights. LightGBM was the pre-registered primary, picked by its higher clean kappa for HANDz.
- **Primary metric.** Retention, meaning the share of each arm's own clean kappa kept under damage, averaged over the 7 types. A pass needed UBM to beat HANDz by more than +0.02 in both labs (bootstrap over nights, Holm) and to beat its shuffled twin.

## Main numbers (LightGBM)

| | HMC | ds007181 |
|---|---|---|
| D1 (UBM+HANDz minus HANDz retention) | −0.049 (−0.079, −0.016) | −0.007 (−0.041, +0.027) |
| D2 (UBMz minus HANDz retention) | +0.013 (−0.012, +0.041) | −0.005 (−0.030, +0.020) |
| UBMz minus PERMz retention | −0.003 | +0.001 |
| Dropout retention, UBMz / PERMz / HANDz | 0.69 / 0.86 / 0.41 | 0.71 / 0.83 / 0.53 |
| Clean kappa, HANDz / UBM+HANDz | 0.619 / 0.628 | 0.658 / 0.655 |

## What's not included

- **Secondary conditions.** White noise and the robust tricks (median filter, re-referencing) were only partly built, after container restarts and out-of-memory kills cost about 5 hours. They aren't reported (see deviations.md). The trained-on-corrupted secondary analysis is reported.
- **Large files.** Raw data, preprocessed arrays and embeddings (several GB) stay in the container. The Drive upload is text only. Rerun with `code/download.sh` then `code/rerun_all.sh` (CPU only, roughly 5 hours on 4 cores).

## Rules followed

Public, consented, de-identified data only, and no re-identification or subject matching. No diagnosis claims. UBM weights are CC BY-NC, so this is non-commercial research. Encoder-only weights, CPU only, $0 GPU spend. Nothing was posted, emailed or submitted. No registration forms were needed.
