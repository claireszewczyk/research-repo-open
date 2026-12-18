# R3-12: a human brain model as an earthquake early-warning reader

**Verdict: NULL** (by the pre-registered P1 size bar). Frozen UBM small/eeg features of P-5 s..P+3 s add +0.038 magnitude units [0.036, 0.040] over tau_c/Pd/SNR/distance/depth on held-out NC stations and days. The gain is real, but the pre-registered minimum was 0.05. The NC -> SC "transfer win" (+0.159) is mostly an instrument change: NC short-period vs SC broadband. Trained on NC broadband, UBM adds nothing on SC. See docs/07_verdict.md.

## Layout
- `docs/00_hashes.txt`: SHA-256 of the pre-registration (committed 03:33 UTC before any data download) and of the deviations log (committed before any model fit).
- `docs/01_license_summary.md`: data, licences, citations (NCEDC, SCEDC, PhaseNet, QuakeFlow).
- `docs/02_hypothesis.md`, `docs/03_methods.md`, `docs/04_preregistration.md`, `docs/05_deviations.md` (D1-D10), `docs/06_results.md`, `docs/07_verdict.md`.
- `results/`: metrics, strata, per-trace predictions (NC CV, SC), null distributions, summary JSON, for the Z-only primary (`main_z_*`), the 3-component secondary (`main_3c_*`) and the NC-broadband -> SC check (`ncbb_*`).
- `figures/`: predicted vs catalogue magnitude per model, delta-MAE by distance/magnitude/SNR, NC -> SC transfer, null.
- `code/`: extract.py, embed.py, analysis.py, bb_transfer.py, figures.py, and the run_*.sh drivers.

## Reproduce
```
python3 -m venv .venv && . .venv/bin/activate
pip install torch universal-brain mne scikit-learn scipy pandas h5py huggingface_hub matplotlib
code/run_extract.sh            # needs the year files downloaded to ../r312_dl/{nc,sc}/
SAMPLE_P_NC=0.42 code/run_embed.sh   # SC 2008 uses SAMPLE_P_SC=0.55 (code/run_sc2008.sh)
cd code && python analysis.py --feat z && python analysis.py --feat 3c && python bb_transfer.py z && python figures.py main z
```
Embedded feature files (`data_feats/`, about 0.6 GB) are not included; they rebuild in about 1.5 h on 4 CPUs.

UBM weights are CC BY-NC 4.0: non-commercial research only, no operational early-warning claims. Data: MIT (QuakeFlow), from NCEDC and SCEDC.
