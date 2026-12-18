# CHECK home-turf scorecard

One of four "check ourselves" sessions in the UBM discovery project. This one asks how much frozen UBM-small beats strong handcrafted EEG features (HAND) on ordinary human EEG tasks it was built for. That gap caps what any weird transfer test can show.

Short answer (details in verdict.md and docs/results.md). Across six tasks UBM had one clear win (sleep staging, +0.037 kappa), three ties (eyes open/closed, seizure iEEG, age) and two clear losses (motor imagery −0.042 AUC, P300 −0.096 AUC).

## Tasks

| Task | Dataset (OpenNeuro, via S3) | Holdout |
|---|---|---|
| T1 sleep staging, 5 class | ds005555 BOAS acq-psg, human consensus stages | 40 people (one night per person), 5-fold by person |
| T2 seizure vs interictal (research only) | ds004100 HUP iEEG (fallback for ds003029, see D1) | 56 patients, 5-fold by patient |
| T3 eyes open vs closed | ds004148 session 1 | 60 subjects, 5-fold |
| T4 motor imagery left vs right fist | ds004362 (BCI2000 / EEGMMIDB) runs 4, 8, 12 | 105 subjects, 5-fold, cross-subject |
| T5 age regression, eyes-closed rest | ds005385 Dortmund lifespan | 300 subjects, 5-fold |
| T6 auditory oddball P300 | ds003061 | 13 subjects, leave-one-subject-out |

## Methods in one paragraph

UBM is `load_encoder("small", device="eeg")` with `load_processor` (200 Hz, notch, robust per-window scaling), token-mean pooled, then logistic or ridge with C tuned by inner subject-wise CV. PERM is the same encoder with every weight tensor permuted (seed 0). HAND is computed on the µV signal and includes per-channel log and relative band powers (delta to gamma plus sigma), 1/f slope and offset, Hjorth parameters, line length, spectral entropy, SEF90, peak alpha frequency, skew and kurtosis, plus inter-channel coherence. Task-specific additions were mu/beta ERD and fold-internal filter-bank CSP for motor imagery, and ERP bin means plus N1/P2/N2/P3 amplitudes and P3 peak latency for P300. HAND was run both linear and with a tuned HistGradientBoosting model, and best-HAND is whichever scored higher (this slightly favours HAND). Statistics are subject-cluster bootstrap CIs, a shuffled-label null, and Holm across 18 tests.

## Layout

- `verdict.md` is one plain-language paragraph.
- `docs/preregistration.md` was written before any signal was read. Its SHA-256 is in `docs/00_hashes.txt`.
- `docs/deviations.md` holds D1 (seizure dataset swap), D2 (P300 average reference) and D3 (one mislabelled 22-hour seizure run dropped). All three were logged before the affected task had a score.
- `docs/results.md` has the scorecard with every CI, the secondary analyses and caveats.
- `results/` holds per-task `*_summary.json` (scores, CIs, tests, chosen hyperparameters, nulls), `all_tests.tsv` (18 tests with raw and Holm p), `scorecard.tsv/.md`, `seizure_label_survey.tsv` and the analysis logs. Out-of-fold prediction files (`*_oof.npz`) are in the zip.
- `code/rerun_all.sh` reruns everything (about 4 to 5 hours on 4 CPUs, 33 GB download). The other scripts are `s3list.py`, `make_filelists.py`, `fetch.sh`, `build.py` (one fresh process per subject), `run_build.sh`, `analyze.py` (has `--dry` for a synthetic dry run), `scorecard.py`, `seizure_survey.py` and `lib.py`.
- `CHECK_home_turf_scorecard.zip` has all of the above. Cached embeddings and features (DATA_DIR/data/work_check, about 300 MB) are left out because of the Drive upload cap.

## Rules followed

Public, de-identified OpenNeuro data only, read from s3.amazonaws.com. No blocked host was used or worked around. CPU only. UBM weights are CC BY-NC 4.0, so this is non-commercial research. Seizure results are window classification for research, not diagnosis. Age is a cohort-level regression with no claims about individuals. The earthquake thread (THREAD R3-12) was not touched.

## By-hand items

None needed for this check. Every dataset was reachable on S3 apart from ds003029's interictal signal files, which aren't on S3 at all (see D1).
