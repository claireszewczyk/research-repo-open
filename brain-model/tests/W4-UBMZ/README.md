# W4 UBMz sleep confirmation

A round-2 parallel session of the UBM discovery project. It is a confirmatory, pre-registered test of the best lead so far. In W4 label efficiency (post hoc, ds005555), z-scoring UBM-base embeddings per night added +0.049 to sleep staging on top of HANDz, and its scrambled twin did not get the gain.

**Answer: NULL** (see `verdict.md`; details in `docs/results.md`). On two new labs, UBMz-base+HANDz vs HANDz was −0.007 kappa (ds007181, 59 nights) and +0.035 (Surrey, 19 nights; it passes the bootstrap but sits at p = 0.060 against the shuffled-label null). Both had to pass. The first-hour leak kill did not fire, and EOG/EMG features absorb the gain.

## Design in one paragraph

Two adult PSG datasets with expert AASM 5-stage labels, both OpenNeuro CC0 and neither ds005555: ds007181 (3-scorer majority vote, 59 nights) and ds005207 Surrey (19 PSG nights). Each is analysed on its own with 5-fold night-held-out CV and never pooled. The readout is the W4 one, unchanged: F3 F4 C3 C4 O1 O2, ≤40 epochs per stage per night, two 8-s UBM windows at onset+7 and +15 s averaged, token mean, and W4 HAND on the 16-s segment. Arms: HAND, HANDz, UBM-b, UBMz-b, PERM-b, PERMz-b (weights permuted per tensor, seed 7), UBM-s and UBMz-s, each alone and with HANDz, plus EOG/EMG (EXGz) arms for a kill test. The probe is a standardised L2 logistic regression with C = 0.1 and balanced classes, fixed in advance. z-score statistics come from three sources: the scored windows (W4's recipe, primary), the first hour of the record (leak kill), and 100 evenly spaced epochs over the whole night (label-free). Primary: Δκ(UBMz-b+HANDz − HANDz) in each dataset, Holm over 2, both must pass, plus a 200-rep shuffled-label null each. Secondary (Holm over 6): z-scoring helps (vs UBM-b+HANDz), learned weights (vs PERMz-b+HANDz), and N = 4 labelled nights. Kills: PERMz, one-or-two nights, first-hour leak, EOG/EMG. Bonus: cross-lab transfer and lab identification.

## Layout

- `verdict.md`: one paragraph starting NULL, plus the one-line call on another round.
- `dinner_version.md`: plain-language version.
- `docs/preregistration.md`: written and hashed before any analysis of real features. SHA-256 in `docs/00_hashes.txt`. Uploaded to Drive at 06:43 UTC.
- `docs/01_premortem.md`: skeptic's demands, boring twins, premortem and kill tests.
- `docs/deviations.md`: D0–D2 before results (the build started 15 minutes before the hash; channel-name aliases; a date-less scoring file). D3–D5 after results (a cosmetic duplicate row, the meaning of the lab-ID 0.500s, K3 with a negative primary). None changes a test.
- `docs/results.md`: the full write-up.
- `results/`:
  - `summary.json`: family, null, secondary, kills, F1, cross-lab, mechanical verdict.
  - `all_contrasts.json`: every contrast with CI and p.
  - `scores.csv`: every arm × z-source × N × dataset: kappa, CI, balanced accuracy, per-stage F1.
  - `per_night_kappa.csv`.
  - `null_reps.csv`: the 200 reps × 2 datasets.
  - `tables.md`: everything in readable tables.
  - `null/`, `xlab/`: raw per-rep and bonus outputs.
  - `fits/`: every held-out prediction (in the zip).
- `code/`:
  - `rerun_all.sh`: the one rerun script.
  - `s3list.py`: S3 listing.
  - `lib.py`: W4 HAND, encoders and PERM, unchanged.
  - `build.py` + `run_build.sh`: one fresh process per night, atomic, resumable; downloads deleted after each night.
  - `analyze.py`: fits, null, bonus; `--dry` runs on synthetic data.
  - `boot.py`: bootstrap, Holm, kills, verdict.
  - `make_tables.py`.
- `W4_UBMz_sleep_confirmation.zip`: all of the above. Cached features (about 230 MB in `DATA_DIR/data/work_w5`) are left out because of the upload cap; `rerun_all.sh` rebuilds them in about 2.5 h on 4 CPUs.

## Rules followed

Public, consented, de-identified CC0 OpenNeuro data only, read from `s3.amazonaws.com/openneuro.org`. HMC on Hugging Face was not needed. No blocked host was used or worked around, and no registration was needed. CPU only, $0 GPU. UBM weights are CC BY-NC 4.0, so this is non-commercial research. No re-identification and no diagnosis claims: ds007181's patient group was never used. Nothing was emailed, submitted or posted.

## By-hand items

None. Every file was reachable on S3.
