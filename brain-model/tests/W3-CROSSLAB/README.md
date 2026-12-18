# W3 cross-lab human sleep

One of four "wave 3" sessions in the UBM discovery project. Question: does UBM-small's small home-turf sleep-staging gain (CHECK home-turf: UBM+HAND beat HAND by a few hundredths within ds005555) survive moving to a lab it has never seen?

**Answer: NULL** (see verdict.md). Leave-one-lab-out over 4 labs and 329 nights: UBM+HAND κ 0.628 vs HAND 0.635, Δ −0.007 [−0.013, −0.001]. Exploratory: UBM helps within a lab (+0.011) but not across labs. UBM-base adds nothing either. UBM fingerprints the lab (0.90 vs HAND 0.78).

## Design in brief
- **Labs:** BOAS ds005555 (ES, 100 people, one night each, CC0), HMC (NL, 151 clinical PSGs, HF mirror dronefreak/HMC-Sleep-Staging, CC BY 4.0 with the original licence file shipped), ZAN ds007181 (CN, 58 nights, CC0), SURREY ds005207 (UK, 20 nights, CC0). **Sleep-Accel was dropped before hashing**: it has no EEG (Apple Watch motion and heart rate only), so it can't be an EEG staging lab. Its licence (ODC-By) was fine.
- **Harmonised:** EEG F4, C3, C4, O2 (mastoid refs), one bipolar EOG, chin EMG in 10-35 Hz. AASM stages (N4 → N3 rule recorded; no EEG lab uses N4). A common 35 Hz low-pass on every lab (HMC mixes 35 and 128 Hz hardware filters), with an unfiltered kill test.
- **Features:** UBM-small token mean (primary) and per-channel token means (secondary). PERM: weights permuted per tensor, seed 7. Expert HAND: 130 per-epoch features (band powers incl. slow-oscillation band, ratios, SEF, entropy, Hjorth, spindle and slow-wave counts, EOG and EMG power), plus within-night z-scores and a ±2-epoch context (390 in all). Each night goes through the processor as its own recording.
- **Models:** best of tuned gradient boosting and logistic regression, chosen by inner leave-lab-out CV. Outer leave-one-lab-out.
- **Stats:** pooled kappa, night-cluster bootstrap CIs, paired night-level permutation p, Holm over H1-H3, 200-rep shuffled-label null. Kill tests: lab-ID probe, time of night, PERM, unfiltered rerun, HMC filter subgroups.

## Layout
- `verdict.md`: one paragraph (NULL) plus the call on another round. `dinner_version.md`: plain words.
- `docs/preregistration.md` (hash in `docs/00_hashes.txt`, written 20:57 UTC before any download beyond one night per lab), `docs/01_preflight.md`, `docs/premortem.md`, `docs/deviations.md` (D1-D8, each logged before the result it could affect), `docs/results.md` (every number, the danger-ranked weird list, and a separate exploratory section).
- `results/`: `summary.json` (primary: all scores, tests, kill tests, null), `explore_summary.json` (exploratory E-a to E-d), `model_choices.json`, `null_deltas.npy`, `units.json`, build and analysis logs, S3 listings, pre-flight outputs. Out-of-fold predictions (`oof_predictions.npz` 19 MB, `explore_oof.npz` 14 MB) and the per-fit checkpoints are left out of Drive and the zip because of the ~7 MB cap; they remain in the session working copy.
- `code/`: `rerun_all.sh` (one script, end to end), `w3lib.py` (loaders, UBM/PERM, HAND), `build.py` (one fresh process per night), `run_build.py`, `analyze.py` (primary; `--dry` = synthetic dry run), `analyze_explore.py`, `build_base.py`, `run_base.py`, `preflight.py`, `s3list.py`.

## Not uploaded (size)
Cached per-night features (DATA_DIR/data/work_w3, about 1 GB; work_w3_base) and the raw recordings are left out because of the Drive connector's ~7 MB cap. `rerun_all.sh` rebuilds them from public sources.

## Rules followed
Public, consented, de-identified data only. Licences recorded per lab. HMC (patients) and ZAN (neuralgia cohort) contribute stage labels only: no diagnosis or group claims. No blocked host was used. Nothing was emailed or posted. CPU only, $0 GPU. UBM weights are CC BY-NC 4.0, so this is non-commercial research only.

## By-hand checklist
- None required. All data came from S3 and Hugging Face without registration.
- Optional: ZAN sub-51's EDF on OpenNeuro is truncated (85.7 MB, header says more). Reporting it to the dataset authors needs your yes.
