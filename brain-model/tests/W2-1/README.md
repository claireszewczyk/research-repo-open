# W2 1 reef soundscapes: a human brain model listens to coral reefs

**Verdict: NULL** (`verdict.md`; plain-English version in `dinner_version.md`).
Frozen UBM features don't separate healthy from degraded reefs in held-out countries (within-country site AUC 0.695, p = 0.089). They tie scrambled weights (0.695) and lose to the handcrafted features reef acousticians use (0.898, p = 0.002; gap −0.20, CI −0.42 to −0.02). Moreton Bay "transfer" (0.72) is a two-site artefact of loudness direction. Restored reefs sound healthy, not in between.

**Another round? No.** Close idea #1 for UBM. The useful leftover is a reef-acoustics finding that needs no brain model: standard ecoacoustic indices do separate H from D across held-out countries when compared within country.

**Read this first:** this idea already ran today as *R3-1 reef soundscapes* (NULL). This run is a pre-registered, independent replication and audit with new code. It adds a strongest-honest HAND (108 features), UBM+HAND vs HAND, Holm correction, date+hour-matched H/D clips, a SurfPerch reef-model arm, a day/night positive control and an envelope phase-randomisation kill test. The disclosure is in `docs/preregistration.md` section 0. The audit of R3-1 is in `docs/results.md`.

## Contents
- `verdict.md`: one paragraph, starts with the verdict. `dinner_version.md`: for non-specialists.
- `docs/preregistration.md`: hypotheses, arms, thresholds, Holm family, null, kill tests, predictions. `docs/00_hashes.txt`: its SHA-256 (and of the premortem, the shard rule and the shard list), computed 13:38:50 UTC 16 Dec 2026, before any primary data download (also committed to a local git repo).
- `docs/premortem.md`: reviewer/engineer critique, boring twins and how each is ruled out, the ranked premortem with kill tests, predictions.
- `docs/deviations.md`: D1-D10, each logged before the result it could affect (D9 is a bug fix after the first run, disclosed).
- `docs/results.md`: every result, kill tests, exploratory test, R3-1 audit, danger-ranked oddities, predictions vs outcome.
- `docs/selected_shards.csv`, `docs/common_cells.csv`: the pre-registered, metadata-only data selection.
- `results/`: `arms_main.csv` (all arms, null p, per-country AUCs, chosen α), `deltas.csv` (Holm family + secondary), `null_dist.csv` (1,000 null WC-AUCs per arm), `site_scores.csv`, `moreton_transfer.csv`, `restored_placement.csv`, `k0_positive_control.csv`, `k3_site_id.csv`, `k4_drop_country.csv`, `sensitivity.csv` (K4b, T6), `exploratory_level.csv`, `summary.json`. `results_run1/` holds the first run's outputs before the D9 fix (identical except K0's mean).
- `code/`: `rerun.sh` (one script, end to end), `scan_footer.py`, `select_shards.py`, `select_clips.py`, `feat.py`, `extract.py`, `run_marrs.py`, `run_moreton.py`, `run_surf.py`, `ubm.py`, `embed.py`, `run_embed.py`, `stats_core.py`, `analysis.py`, `explore_level.py`, `test_synth.py`.

## Rerun
```
bash code/rerun.sh      # ~3.5 h on 4 CPUs, ~75 GB streamed (audio and SurfPerch tables deleted as they go)
```
CPU only, $0 GPU. Analysis alone: `OMP_NUM_THREADS=1 NPROC=4 ubenv/bin/python code/analysis.py 1000` (~15 min). Dry run on synthetic data: `code/analysis.py 5 --synthetic`.

## Data and licences
- MARRS global coral reef soundscapes, `bens-bots/marrs-global-coral-reef-soundscapes` (Hugging Face), CC BY 4.0. Cite Williams, B. & Jones, K. (2025) *Coral Reef Soundscapes from a Global Restoration Programme*, UCL, doi 10.5522/04/29958062.v2, and Williams et al. (2025) bioRxiv doi 10.1101/2025.09.24.678197 (SurfPerch embeddings and detections).
- Moreton Bay coral reef bioacoustics, `mikulrai/coral-reef-bioacoustics`, CC BY 4.0 (Rai 2025).
- UBM weights (`universal-brain` small, EEG), CC BY-NC 4.0: non-commercial research only.
- Public environmental audio; no people, no personal data.

## Timeline (UTC, 16 Dec 2026)
13:22 start; 13:38:50 pre-registration hashed and committed; 13:40-15:15 downloads and extraction (70 shards, SurfPerch, Moreton); 14:05-16:35 embeddings; 16:40 analysis; 16:54 deterministic rerun after the D9 fix.

## By-hand checklist (nothing was blocked, nothing was submitted)
- [ ] Optional: add a free Hugging Face token to the environment. Anonymous requests hit HTTP 429 during the metadata pre-pass; retries handled it.
- [ ] Optional: confirm with the MARRS authors whether recorders were gain-calibrated (it bears on how much of "loud = healthy" could be recorder gain; danger #3 in the results).
- [ ] Round 1's `common.py` zip (Drive id 1FUzu85S7BzJ8zWsUblgrjPtP8jgDQ8Wp) couldn't be pulled into a cloud container through the Drive connector (6.9 MB, returned inline). If future runs must reuse it byte-for-byte, put the .py files in Drive as plain text, or in a repo.
- [ ] Decide whether the two parallel reef runs (R3-1 and this one) should be merged in the round summary. The UBM conclusion is the same; they disagree only on whether indices work, and the reason is the metric (see the R3-1 audit).
