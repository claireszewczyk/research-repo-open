# W2 76 improvisation: does a brain model hear making it up vs playing from memory?

Wave 2 parallel session, UBM discovery project. Idea: round 2 #76 (idea-scout #40). CPU only, $0 GPU. UBM weights are CC BY-NC 4.0, so this is non-commercial research only. Data are public, CC0 and de-identified. Nothing was emailed, submitted or posted.

**Verdict: BLOCKED** (the idea as posed can't be tested on reachable data). The logged substitute test is **NULL**. See verdict.md and dinner_version.md.

## What happened, in order
1. **Label check before hashing** (docs/01_reviewers_and_twins.md §0):
   - ds003570 has no improvised or composed conditions. It's a passive listening oddball task, and "improvisation" is a between-group label.
   - ds008427 returns 403 on S3 for all EEG, events and README files.
   - I swept all 2,584 OpenNeuro READMEs plus Hugging Face and found no replacement.
2. **Reviewer demands, boring twins and premortem** (docs/01, docs/premortem.md).
3. **Pre-registration** (docs/preregistration.md, hashed in docs/00_hashes.txt before any EEG sample was downloaded):
   - The idea is declared BLOCKED.
   - Logged swap to a substitute: improviser vs classical musician from listening EEG, holding out whole people, with UBM vs PERM vs HAND, UBM+HAND vs HAND, a 200-rep shuffled null, Holm, and kill tests K1-K8.
4. **Build:** 40 subjects streamed from S3, one fresh process per subject.
   - 10 uploads are truncated or unreadable, leaving n = 30 (18 Imp, 12 Cl).
   - 150 eight-second windows per person, 13 channels.
   - Features: UBM-small, PERM (seed 0) and 31 HAND features.
5. **Analysis, kill tests and null.** Every deviation was logged in docs/deviations.md before results, except #13-14, which are marked post-hoc.
6. **Write-up:** docs/results.md, results/results_table.md, verdict.md.

## Headline numbers (person-level AUC, 95% CI)
| | AUC |
|---|---|
| UBM | 0.505 [0.29, 0.72] |
| PERM | 0.449 [0.23, 0.66] |
| HAND | 0.440 [0.23, 0.67] |
| UBM+HAND | 0.491 [0.28, 0.70] |
| UBM vs 200 shuffled labels | p = 0.66 (PERM p = 0.91) |
| Holm, S-H1..S-H4 | all 0.95 |

## Layout
- `docs/`: preregistration.md, 00_hashes.txt, 01_reviewers_and_twins.md, premortem.md, deviations.md, results.md, byhand_checklist.md
- `results/`:
  - analysis/main.json (every number), null_values.json (all 400 null AUCs), person_scores.npz, posthoc.json
  - screening.csv, results_table.md, build_log.txt, analysis_log.txt, posthoc_log.txt
  - subjects/*.npz: per-person cached UBM/PERM/HAND window features plus metadata
- `code/`:
  - common.py (from round 1: PERM via `permuted()`, the processor, `embed`)
  - build_subject.py, build_all.sh, analysis.py, posthoc.py, report.py
  - **rerun.sh**, the one script that reruns everything
- analysis_synthetic/ holds the dry-run on synthetic labels. **It is not a result.**

## Rerun
`bash code/rerun.sh` (about 2.5 h on 4 CPUs; it streams about 39 GB and deletes each raw file after windowing).
