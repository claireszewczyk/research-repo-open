# W6 heard-speech segment matching (wave 6, new direction 3: tasks where handcrafted baselines are weak)

**Verdict: NULL** (pre-registered rule). The positive dataset is contaminated by UBM pretraining, and the clean dataset is at floor for every method. See `verdict.md`, and `dinner_version.md` for plain words.

## Question
In public, consented, de-identified story-listening EEG, can frozen UBM embeddings of a 3-s brain segment pick out which 3-s audio segment was playing (top-10 among 50 candidates) better than the classic linear backward model? This matches a *perceived external stimulus*. No inner speech, no thoughts, no identity.

## Headline numbers (within-subject, held-out runs/blocks, w2v2 target, top-10@50, chance 0.20)
| dataset | best UBM | best HAND | matching PERM | UBM − HAND | Holm p (H1 margin 0.03 / H2 vs PERM) | shifted null p (UBM) |
|---|---|---|---|---|---|---|
| A ds004408 (19 subj, **in UBM pretraining**) | 0.277 (base, per-time, z) | 0.217 (HANDz) | 0.242 | **+0.060** [0.036, 0.084], 17/19 positive | 0.039 / 0.007 | 0.005 |
| B ds004718 (20 subj, block 3 **held out of pretraining**) | 0.211 (base, per-time) | 0.201 | 0.203 | +0.010 [−0.015, 0.036], 12/20 | 0.92 / 0.48 | 0.10 |

A passes every pre-registered kill test (mel twin, 10-s gaps, drop top-3, eye/muscle proxy and residualisation). B decodes nothing with any method.

## Folder
- `docs/preregistration.md` and `docs/00_hashes.txt` (SHA-256 written before any real fit), `docs/premortem.md` (skeptic, boring twins, premortem), `docs/deviations.md` (D1–D5, each logged before the affected results were seen; D4 is a labelled post-hoc check), `docs/results.md` (full write-up, weird findings ranked by danger).
- `results/`: `summary.json` (every primary, kill and secondary number), `all_arms_table.md`, `per_subject_arms.csv` (every subject × arm, nulls included), `selection.json`, `stage1_*.json` (per-subject: val/test scores, alphas, 200 shifted-null reps per arm), `kills_*.json`, `cross_*.json`, `posthoc_unwhitened_*.json`.
- `code/`: `rerun.sh` (single rerun script) plus `lib.py`, `extract.py`, `speech_feats.py`, `analyze.py`, `stage2.py`, helpers.

## Data and licences
- ds004408 "EEG responses to continuous naturalistic speech" (Di Liberto, Broderick, Bialas, Lalor), OpenNeuro, **CC0**.
- ds004718 "Le Petit Prince Hong Kong" (Momenian, Ma, Wu, Wang, Li), OpenNeuro, **CC0**.
- facebook/wav2vec2-base (Apache-2.0, encoder only). UBM weights (facebook/universal-brain-small/base) are **CC BY-NC 4.0**, so this is non-commercial research. Banville et al. 2026. Weights were not redistributed.
- CPU only, $0 GPU. No Hugging Face data mirrors were used.

## Not uploaded (size/format limits of the Drive connector)
Cached EEG features and UBM tokens (~2 GB of .npz), speech features, raw EEG. All of it is regenerable with `code/rerun.sh`.

## Blocked hosts
deepblue.lib.umich.edu (Brennan & Hale "Alice" EEG, the NeuralBench speech primary dataset, whose last three audio files are held out of UBM pretraining). It would be the ideal clean replication. osf.io (MEG-MASC) is also blocked.
