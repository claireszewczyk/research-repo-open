# CHECK dataset pre-flight list

One of the four "check ourselves" sessions in the UBM discovery project. It asks one question: **is our data the problem?** To answer it, the check builds a vetted shelf that future tests draw from.

**Verdict:** see verdict.md. In short: data broke or bent 10 of the 15 past tests. But on clean data, HAND still matched UBM, so data is not why UBM kept losing. Idea selection, both the targets and how the datasets were picked, is where the problems came from.

## Deliverables
| file | what |
|---|---|
| `datasets.csv` | 817 rows: every OpenNeuro EEG, MEG and iEEG dataset reachable on S3 (771), 13 "title says EEG but isn't" traps, and 33 Hugging Face candidates. Columns cover modality, true task (README opening and task names), label location and columns, example labels, n, sampling rate, channels, formats, size, licence, integrity flags (zero-byte, small-outlier and orphan-header files, with examples), known-bad reason, spot-check result, second-dataset group, and a good-for note. Notes that start with "auto:" are generated, not hand-checked. |
| `known_bad.md` | 44 dataset entries (35 from past runs, 9 found here) and 14 hosts, each with its reason. Section C lists the Hugging Face mirrors of blocked hosts that were withheld for your decision. |
| `second_dataset_pairs.md` | Matched same-task, different-lab pairs for each family. ★ = both sides spot-checked. |
| `preflight_checklist.md` | The 6-step checklist to paste into every future test prompt. Run it before hashing the pre-registration. |
| `verdict.md` | A one-paragraph verdict for a non-specialist. |
| `docs/preregistration.md` and `docs/00_hashes.txt` | Plan and predictions, with SHA-256 9f32acb8…3868. |
| `docs/deviations.md` | 14 deviations, including the withheld mirrors and the bug and reading fixes. |
| `docs/results.md` | Every number, and the scoring of the predictions. |
| `results/` | spot/*.json (one per dataset), spot_summary.csv, predictions_scored.json, label_sanity_exploratory.csv, drive_mining.md (the full extraction from past runs), survey1/2.json (raw S3 survey), hf_cards.json, duplicate_names.json, title_modality_traps.json, and spot_log.txt. |
| `code/` | `rerun.sh` re-runs everything, including the mirrors via mirrorcheck.py. The scripts are s3list, survey1, survey2, hf_survey, build_table, spotcheck, analyze, explore_sanity and build_final. |

## Method in one breath
1. Mine every past run's README, verdict and deviations, plus the idea scout's feasibility and host notes (a subagent wrote results/drive_mining.md).
2. List all 2,586 OpenNeuro datasets on S3. Classify each by folder layout. For the 771 ephys sets, read the README, participants.tsv, one events.tsv, one sidecar and the full key listing (for size outliers).
3. Card 33 Hugging Face repos.
4. Pre-register 31 spot checks and hash the plan.
5. Spot-check each dataset in a fresh process: download one file, compare it with the listing and HEAD, check header vs payload, open it with MNE, parse the labels, run the UBM processor on 60 s, and run a within-file band-power label sanity check (200-permutation null, Holm).

## Caveats
- The label sanity check is **within one file**, so it only shows that the labels carry signal. It is not a model result. The pre-registered P4 failed by construction (200 permutations cannot survive Holm across 19 tests). The exploratory normal approximation passes 13 of 19. See docs/results.md §4.
- The Hugging Face mirrors of PhysioNet and BNCI were withheld at first. They were run after you approved them on 2026-12-16 (known_bad.md §C, docs/results.md §7). Their readers are in code/mirrorcheck.py.
- One planned dataset (ds000117) was not opened, because its files exceed the 800 MB cap.
- Raw data files are not uploaded; only results and code are.
- Nothing was emailed, posted or registered. No host was worked around.
- `results/spot_prelim/` holds superseded runs from before the fixes in deviations 11-13. They are kept for transparency, and no number in this check comes from them.
