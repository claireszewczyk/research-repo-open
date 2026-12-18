# W4 sleep onset base

One of the wave 4 sessions of the UBM discovery project. **Question:** does the frozen UBM **base** encoder pick up the drift from wake into light sleep (N1) better than expert handcrafted sleep features? This is a confirmatory test of the CHECK readout hint (BOAS N1 AUC 0.818 -> 0.855 with base). Each lab is analysed on its own, with people held out. Nothing crosses labs.

**Verdict: WEAK** (details in `verdict.md`, plain-language version in `dinner_version.md`).

| within-night AUC, wake vs N1 | ds007181 (59 nights) | HMC (52 nights) |
|---|---|---|
| HANDz (expert features, z-scored per night) | 0.908 | 0.902 |
| UBM-base + HANDz | 0.918 | 0.940 |
| **gain** [95% CI] | **+0.010** [+0.004, +0.017] | **+0.039** [+0.029, +0.049] |
| shuffled-label null p (200 reps) | 0.090, **fails** | 0.005, passes |
| primary passes? | **no** | **yes** |
| kill tests (PERM, eye channels, EOG/EMG twin, alpha twin, time of night, top-5 nights) | none fire | none fire |
| S1: N1 score rises earlier at matched 10% false alarms | +1.4 epochs (p 0.001) | +1.9 epochs (p 0.0001) |
| S2: N1 F1 in 5-stage staging | +0.029 (p 0.003) | +0.049 (p 0.0002) |

Things to keep in mind:
- UBM-small gives nearly the same gain as base (+0.009 / +0.036), so the bigger encoder isn't what matters.
- In ds007181, a gradient-boosted HAND (exploratory) closes most of the gap.
- UBM identifies the lab at 0.97 balanced accuracy.

**Another round?** Yes, one small one: a wider C grid for ds007181 (C hit the grid edge) and a third independent lab (Surrey ds005207). Within-lab only.

## Design in one paragraph
Primary data was **OpenNeuro ds007181** (CC0; 59 PSG nights, 19-channel 10-20 EEG, majority vote of 3 AASM scorers). The second lab was **HMC** (CC BY 4.0; approved Hugging Face mirror, data shards; 52 nights from the 35 Hz low-pass group so the filter is constant). BOAS ds005555, where the hint was found, was not used. Epochs are 30 s. Training on W and N1 of training nights; 5-fold night-grouped CV.
- **HAND**: home-turf per-channel block plus coherence, plus a sleep block: alpha attenuation, theta, vertex-wave proxies, slow and rapid eye movement proxies from EOG, EMG power and relaxation, spectral edge, Hjorth.
- **HANDz**: the same features z-scored per night using all scored epochs (label-free).
- **UBM**: the official processor on each whole night, one 30-s window per epoch, small / base / PERM-base (weights permuted, seed 7). Readouts are token mean + logistic regression, and attention pooling for base and PERM.
- **Metric**: within-night AUC averaged over nights.
- **Tests**: primary is base+HANDz vs HANDz in each lab (sign-flip test, Holm over the 2 labs, gain >= +0.010, 200-rep shuffled-label null; both labs must pass). Secondaries are onset timing and N1 F1 (Holm over 4). Kill tests K1-K6 are in `docs/premortem.md`.

## Layout
- `verdict.md`: one paragraph, starts with the call.
- `dinner_version.md`: the same for a non-specialist.
- `docs/preregistration.md`, `docs/premortem.md` (skeptic's demands, boring twins, kill tests) and `docs/00_hashes.txt`: hashed at 02:27 UTC, before any model fit.
- `docs/deviations.md`: D1-D10, each dated and marked before or after results. D8 and D10 are results-informed exploratory checks.
- `docs/results.md`: every number, kill-test table, predicted vs observed, and things that could be silently wrong.
- `results/all_results.json`: everything, including per-night gains.
- `results/tables.md`: every arm and contrast.
- `results/arm_table.csv`: within-night and pooled AUC and the chosen C for every arm.
- `results/gains.csv`, `results/primary_per_night.csv`, `results/null_gains.csv`: the 400 null reps.
- `results/logs/`: build and analysis logs.
- Out-of-fold scores for every arm (`results/arms/*.npz`) are in the two `w4_oof_scores_*.zip` files only.
- `code/rerun_all.sh`: one script that reruns everything (about 10 h CPU, about 40 GB of transient downloads; resumable). It calls:
  - `s3list.py`
  - `run_build.sh`: one fresh process per night
  - `build_night.py`: HAND + UBM tokens per night, written atomically
  - `common.py`: features, encoders, PERM
  - `analyze.py`: models, tests, kill tests, report; has `DRY=1` for a shuffled-label dry run
  - `tables.py`
  - `after_build.sh`: the orchestration actually used
- `w4_sleep_onset_base.zip`: all of the above, including logs. The out-of-fold scores of every arm are in `w4_oof_scores_ds007181.zip` and `w4_oof_scores_hmc.zip`, split to fit the Drive upload cap. The per-night caches (about 20 GB of tokens) are left out because of the Drive upload cap; `rerun_all.sh` rebuilds them.

## By-hand items for the project owner
- None needed. Every dataset came from s3.amazonaws.com/openneuro.org or huggingface.co. No blocked host was used or worked around, and no form was filled in.
- Nothing was emailed, submitted or posted.

## Ground rules
Public, consented, de-identified data only. ds007181 is a clinical cohort (zoster-associated neuralgia and controls) and HMC is sleep-clinic referrals. Only sleep stages were used: no group comparisons, no clinical or diagnostic claims, no re-identification. UBM weights are CC BY-NC 4.0, so this is non-commercial research only. CPU only, $0 GPU.

## Overlap with other sessions
This session did only within-lab wake vs N1 and onset timing. It did no cross-lab 5-stage staging (W3 cross-lab human sleep), no drowsy driving (W3), and no label efficiency (the other wave 4 session). The 5-stage model here is used only for the N1-F1 secondary, within each lab.
