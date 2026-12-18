# W4 label efficiency

A wave-4 session of the UBM discovery project. It asks one question: **when only a few people are labelled, do frozen UBM features help more than when many are?** That is the classic case where foundation models are supposed to shine. Every earlier test trained its probe on lots of labelled data.

**Answer: NULL, and the wrong way round** (see `verdict.md`; details in `docs/results.md`). Adding UBM-base to level-free handcrafted features changed the small-N learning-curve area by −0.007 (CI −0.016 to +0.004). The gain only appears with many labels (+0.019 at full N), and the shape test is significantly negative (−0.026). Per-person normalisation, not the encoder, is what matters with few labels.

![learning curves](results/learning_curves.png)

## Design in one paragraph

All within one dataset at a time, holding out people, never labs. Tasks were picked from where UBM was at least close to HAND on the home-turf scorecard: sleep staging (ds005555 BOAS PSG, 56 people, 20 held out), eyes open vs closed (ds004148, 60 people, 20 held out) and left vs right motor imagery (ds004362 from OpenNeuro, 105 people, 35 held out). The probe was trained on N = 1, 2, 4, 8, 16 or all remaining people, with 40 random draws at N ≤ 4 and 20 at N = 8 and 16, and scored on the same fixed held-out people. Arms: HAND, HANDz (HAND z-scored per person), UBM-small, UBM-base, PERM for each encoder (weights permuted within each tensor, seed 7), UBM+HANDz and PERM+HANDz for each encoder, and RF-HANDz (a matched-width random-feature twin). Exploratory arms: HAND+UBM-base and UBMz-base+HANDz; PERMz twins were added post hoc. Readout: token mean; attention pooling on base as a pre-registered secondary. Probe: standardised L2 logistic regression with balanced class weights and **C = 0.1 fixed in advance** for every arm and every N (sensitivity at 0.01 and 1). Primary test: pooled Δ AULC for N ≤ 4 (trapezoid on log2 N), UBM-base+HANDz vs HANDz, using a hierarchical bootstrap over test people and draws. Holm across 6 confirmatory tests, a 200-rep shuffled-label null, and kill tests for PERM, dimension and single-task effects.

## Layout

- `verdict.md`: one paragraph starting NULL, plus the one-line call on another round.
- `dinner_version.md`: plain-language version.
- `docs/preregistration.md`: written before any EEG signal was read. SHA-256 in `docs/00_hashes.txt`. Uploaded to Drive at 02:12 UTC, before the build started.
- `docs/01_premortem.md`: skeptic's demands, boring twins, premortem and kill tests.
- `docs/deviations.md`: D0–D3 were logged before any result. **D4 (post-hoc PERMz arms) was logged after the primary result was seen** and is exploratory only.
- `docs/results.md`: full write-up with every confirmatory number, secondaries, the post-hoc section and caveats.
- `results/`:
  - `summary.json`: family, Holm, kill tests, S1/S2, C sensitivity, null, mechanical verdict.
  - `all_contrasts.json`: every contrast, per task and pooled, small N and full N.
  - `curves.csv`: every arm × task × C × N, mean, draw SD, CI.
  - `aulc.csv` and `per_draw_scores.csv`: every single probe score.
  - `tables.md`: everything in readable tables.
  - `attn_summary.json`: S7.
  - `null_reps.csv`: the 200 null reps.
  - `learning_curves.png`.
- `code/`:
  - `rerun_all.sh`: the one rerun script.
  - `s3list.py`, `make_filelists.py`, `fetch.sh`: data.
  - `lib.py`: HAND and loaders from CHECK home-turf; encoders and PERM from CHECK readout.
  - `build.py` and `run_build.sh`: one fresh process per person, atomic and resumable.
  - `analyze.py`: fits and null; `--dry` gives a synthetic dry run.
  - `boot.py`: bootstrap, tests, plot.
  - `attn.py`: S7, using CHECK readout `fit_attn` unchanged.
  - `make_tables.py`, `bench.py`.
- `W4_label_efficiency.zip`: all of the above. Cached embeddings and tokens (about 20 GB in `DATA_DIR/data/work_w4`) are left out because of the Drive upload cap.

## Rules followed

Public, consented, de-identified, CC0 OpenNeuro data only, read from `s3.amazonaws.com/openneuro.org`. No Hugging Face mirror of the motor-imagery data was used. No blocked host was used or worked around, and no registration was needed. CPU only, $0 GPU. UBM weights are CC BY-NC 4.0, so this is non-commercial research. No re-identification, no diagnosis claims. Nothing was emailed, submitted or posted.

## By-hand items

None needed. Every file was reachable on S3.
