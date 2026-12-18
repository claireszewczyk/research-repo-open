# R3-61: does a human-only sleep probe read worm sleep?

UBM discovery round 3, idea #61. Overnight run on 2026-12-16, CPU only, $0 GPU.

**Verdict: NULL.** The run stopped at pre-registered kill test K6 (the RIS-only positive control scored 0.683, under its 0.70 bar). P1 failed in the wrong direction (AUC 0.37), and K1, K2, K4 and K5 also fired. One exploratory lead came out of it (lethargus reads as "REM-like" at 5x, 10x and 40x). See `docs/07_verdict.md` for a plain summary and `docs/06_results.md` for every number.

## Layout

- `docs/` holds 00 hashes, 01 licences, 02 hypothesis card, 03 novelty search, 04 pre-registration, 05 deviations, 06 results and 07 verdict.
- `results/` holds every primary, kill and control number as CSV (CIs included), plus `summary.json`.
- `figures/` holds per-worm scores, the speed-up sweep, phase randomisation, the RIS positive control and electrode permutations.
- `code/` holds the scripts below.
- `logs/` holds run logs.
- The git history shows the pre-registration committed before any data access.

## Exact commands

```bash
python3 -m venv DATA_DIR/ubenv
pip install torch universal-brain mne scikit-learn scipy pandas pyarrow matplotlib
# worm data (MIT aggregate)
mkdir -p DATA_DIR/data/worm DATA_DIR/data/boas DATA_DIR/feat/human DATA_DIR/feat/worm/prep DATA_DIR/feat/worm/emb
curl -L -o DATA_DIR/data/worm/worm_data_short.parquet \
  https://huggingface.co/datasets/qsimeon/celegans_neural_data/resolve/main/worm_data_short.parquet
cd code
python montage.py        # montage from neuron names only
python worm_prep.py      # per-worm traces on a uniform grid
./run_humans.sh                               # BOAS 1..128, 3 lanes, one process per recording (~45 min)
./run_worms.sh                                # one process per worm, every condition (~35 min)
python analyze.py        # probes, S1, P1-P3, twins, kill tests, verdict, figures (~10 min)
python exploratory_reversed.py   # E1, exploratory only
```

`ubcore.py` holds the shared helpers: encoder and PERM loading (weights permuted within each tensor, seed 7), MNE wrapping with `standard_1020`, robust scaling, token-mean features and HAND features. `analyze.py` with `DRYRUN=<dir>` runs on shuffled worm labels into a scratch folder. That mode was used once to test the code before the real run, and its output was never reported.

## Licences

The UBM weights are CC BY-NC 4.0, so this is non-commercial research only. The worm aggregate is MIT; cite Nichols et al. 2017 and Skora et al. 2018. BOAS (ds005555) is CC0. Details in `docs/01_license_summary.md`.
