# P-C recording-setup detector

**Question.** Can frozen UBM-EEG (Meta's Universal Brain Model) tell the acquisition setup of EEG from people and datasets it hasn't seen, better than an expert QC feature set, once the obvious giveaways are removed? The setups tested are amplifier manufacturer, mains frequency, reference scheme and dataset/site.

**Answer: NULL.** See `verdict.md` (one paragraph) and `dinner_version.md` (plain-language version). The full write-up is `docs/results.md`.

**One-line call:** one small follow-up at most, a pre-registered BioSemi/CMS-DRL-vs-not test on 10+ datasets per side. Otherwise drop the "setup detector" idea for frozen token-mean features.

## Headline numbers (balanced accuracy, 120 recordings, 10 datasets)

| | UBM-base | best HAND-QC | PERM-base | shuffled-null p (UBM) |
|---|---|---|---|---|
| T2 manufacturer, datasets held out (primary) | 0.267 | 0.194 | 0.174 | 0.28 |
| T2 with datasets seen (memorisation check) | 0.806 | 0.736 | 0.420 | n/a |
| T1 dataset, people held out | 0.725 | 0.675 | 0.425 | n/a |
| T3 mains 50/60 Hz, datasets held out | 0.597 | 0.462 | 0.604 | n/a |
| T4 reference class, datasets held out | 0.539 | 0.342 | 0.286 | 0.025 (post-hoc) |

## Scope and ethics

- Recording setups only. No person is identified, matched or linked, and no person-level target is fitted.
- One recording per person, so every split holds people out.
- Public, de-identified OpenNeuro data (CC0), downloaded from the S3 bucket only. From ds002778, only the healthy controls are used. No clinical claims.
- UBM weights are CC BY-NC 4.0, so this is non-commercial research. The weights are not redistributed; they load from Meta's Hugging Face repos via `universal_brain`. Cite Banville et al. 2026.
- CPU only, $0 GPU.

## Layout

- `docs/preregistration.md`: datasets and metadata, harmonisation, targets, arms, classifiers, primary test, thresholds, Holm, null and predicted numbers, written before any features.
- `docs/00_hashes.txt`: SHA-256 hashes. Preregistration and premortem were hashed at 20:16 UTC, before the build. analyze.py was hashed after a fake-data smoke test, before any real analysis.
- `docs/premortem.md`: skeptic's demands, boring twins, premortem, kill tests.
- `docs/deviations.md`: preflight swaps, the D1/D2 engineering fixes, and the post-hoc analyses H1-H3.
- `docs/results.md`: full results and interpretation.
- `results/`:
  - `results.json`, `main_table.csv`, `ladder.csv`, `results_tables.md`
  - `posthoc_t4_*.json`
  - `plan.json` (which recordings)
  - `survey.jsonl` (OpenNeuro S3 sidecar survey)
  - `pilot_loadcheck.json`, build and analysis logs
- `code/`:
  - `rerun_all.sh`: the one-command rerun
  - `pclib.py`: datasets, loading, harmonisation, UBM/PERM, HAND-QC
  - `build.py`: resumable feature build
  - `analyze.py`: all pre-registered analyses
  - `report.py`: tables
  - `posthoc_t4_null.py`
  - `survey.py`, `preflight.py`, `pilot.py`

Per-recording features and raw EEG are not included. They are rebuilt from S3 by `rerun_all.sh`.

## Datasets

| | manufacturer | mains | reference | rest/task |
|---|---|---|---|---|
| ds002778 | BioSemi | 60 | CMS/DRL | rest |
| ds003775 | BioSemi | 50 | average | rest |
| ds005662 | BioSemi | 50 | CMS/DRL | task |
| ds006547 | Brain Products | 60 | FCz | task |
| ds005385 | Brain Products | 50 | FCz | rest |
| ds007609 | EGI | 60 | average (shared preprocessed) | rest |
| ds004444 | EGI | 50 | Cz | task |
| ds005815 | Neuroscan | 60 | A1/A2 | rest |
| ds006839 | Neuroscan | 50 | FCz | rest |
| ds004626 | Neuroscan | 50 | Cz/CPz | task |

Each manufacturer has exactly one 60 Hz dataset and exactly one task dataset, so manufacturer, mains frequency and task are not aliases of each other.

## Hosts

Nothing was blocked for this run, and no registration forms were needed.
