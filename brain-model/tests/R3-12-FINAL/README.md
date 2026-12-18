# THREAD R3-12 final confirmation

The last test of the R3-12 earthquake thread. It reruns the broadband retest's frozen pipeline on years neither earlier run touched (NC 2012, 2013, 2015, 2020; SC 2010). The deciding test is the SNR-matched M >= 3 gain of UBM + amplitude-ratio HAND over amplitude-ratio HAND, which has to reach 0.05 in both networks.

**Verdict: CLOSED** (docs/07_verdict.md). The PRIMARY gain was NC +0.016 [0.007, 0.024] and SC +0.042 [0.037, 0.048]. Neither reached 0.05. UBM still beat scrambled weights and the shuffled null in both networks, so the effect is real but small. docs/08_whole_thread_summary.md puts all three runs side by side.

## Contents

- `docs/00_hashes.txt`: SHA-256 of the pre-registration and every code file, hashed at 16:10:28 UTC before the first waveform download, then the later docs and results. `docs/00_hashes_prereg_snapshot_1610UTC.txt` on Drive is the copy uploaded at 16:10.
- `docs/04_preregistration.md` (design, excluded years, verdict rule, predictions), `05_deviations.md`, `06_results.md`, `07_verdict.md`, `08_whole_thread_summary.md`.
- `results/main_tests.csv` (every pre-registered and secondary test with CI), `main_metrics.csv`, `main_strata.csv` (magnitude bins, distance terciles, SNR tertiles, SNR-matched by magnitude bin), `main_{NC,SC}_null.csv` (200 shuffled reps, for a - c and a2 - c2), `main_summary.json` (counts, null summaries, alphas, leak R^2, verdict), `analysis_main.log`, `run_all.log`.
- `figures/snr_matched_gain_by_magnitude_three_runs.png`, `figures/primary_and_secondary_tests.png`.
- `code/`: the pipeline. extract.py, hand.py and embed.py are byte-identical to the retest's. analysis.py is the retest's plus the additions listed in the pre-registration (`analysis_retest_original.py` is kept for diffing). figures.py is the retest's (unused here) and figures_final.py makes this run's figures.
- `prev/`: the earlier runs' result tables that the figures read (retest main_strata/main_tests, R3-12 main_z_strata).

**Left out of Drive because of the connector's ~7 MB upload limit:** the per-trace prediction files `results/main_NC_pred.csv.gz` (6.7 MB), `main_SC_pred.csv.gz` (9.1 MB) and `main_transfer_pred.csv.gz` (5.6 MB), 21 MB together. They're in the session container at DATA_DIR/bbfinal/results/ until it's reclaimed, and they rebuild from the code. The zip holds everything else.

## Data

AI4EPS/quakeflow_nc waveform_h5/{2012,2013,2015,2020}.h5 and AI4EPS/quakeflow_sc waveform_h5/2010.h5 on Hugging Face (MIT), 53.8 GB, streamed one at a time and deleted after windowing. Cite NCEDC (doi:10.7932/NCEDC), SCEDC (doi:10.7909/C3WD3xH1) and PhaseNet (Zhu & Beroza 2018). UBM weights (facebookresearch/universal-brain) are CC BY-NC 4.0, so this is non-commercial research only and makes no operational early-warning claims.

## Exact commands (4 CPUs, 16 GB RAM, CPU only, no GPU)

```bash
python3 -m venv DATA_DIR/ubenv
pip install torch universal-brain mne scikit-learn scipy pandas h5py huggingface_hub matplotlib
# download -> window (fresh process per year, python -I) -> delete -> embed (fresh process per year)
bash code/run_all.sh
# dry run (labels scrambled) on one year, then the real analysis
python code/analysis.py --dryrun --quick --nnull 3 --nboot 50
python code/analysis.py --nnull 200 --nboot 2000 --tag main
python code/figures_final.py main
```

Runtime: downloads 16:10-17:19 UTC at about 25 MB/s; embedding finished 17:25 (SC 2010 took 35 min); analysis 17:31-17:50.
