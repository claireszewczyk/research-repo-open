# R3-80 · Does one TMS pulse make an awake brain read as N2?

**Verdict: WEAK by the pre-registered rule, NULL in substance** (docs/07_verdict.md). A sleep probe on frozen UBM
features shifts by 0.008 in P(N2)+P(N3) after a pulse, only in the first 300 ms, and a scrambled-weight encoder shifts eight
times more. The second lab shows the opposite sign.

## Where to start

1. docs/07_verdict.md
2. docs/06_results.md (every number, plus the list of weird things)
3. figures/timecourse_PN2.png, figures/per_person_post_minus_pre.png, figures/active_vs_control.png
4. docs/04_preregistration.md, hash in docs/00_hashes.txt (7f0f9b1e…cdd58, committed 03:30 UTC before any EEG download),
   then docs/05_deviations.md (D1-D7)

## Docs

| File | Contents |
|---|---|
| 00_hashes.txt | SHA-256 of the pre-registration |
| 01_idea.md | The claim, rows #80 and #99 |
| 02_data.md | Datasets, what ds008037 "control" is (shoulder TMS), access notes |
| 03_premortem.md | Boring twins and premortem |
| 04_preregistration.md | The plan as hashed |
| 05_deviations.md | Every change and why |
| 06_results.md | Results |
| 07_verdict.md | Verdict |

## results/

| File | Contents |
|---|---|
| summary.json | All test statistics, S1 gate, verdict flags |
| ds002094_per_person.csv | Per-person D, D300, amplitude-matched M, IPI terciles, counts |
| ds002094_per_pulse.csv | Per-pulse S for pre/post/post300 under UBM, PERM, HAND, plus IPI, muscle, delta |
| ds002094_timecourse_per_person.csv | Time course, per person, per feature set |
| ds008037_per_person.csv | Per-person D2 (vs rest), in-run post − pre, A (premotor − control) |
| analysis_log.txt | Printed output of the final run |

## Rerun

Python 3.13 venv with `pip install torch universal-brain mne scikit-learn scipy pandas eeglabio matplotlib` (torch from
PyPI, since the CPU wheel host is blocked here). Then, from code/:

1. `fetch_extract.sh` per run (job lists in code/jobs_*.txt) downloads one run, writes a 5-channel 500 Hz array, deletes the raw file
2. `loop_sleep.sh` runs `embed_sleep.py` for the 50 BOAS people
3. `loop_tms.sh` runs `embed_tms.py` per TMS person (UBM, PERM, HAND for pre/post/post300, time course, rest)
4. `analysis.py`, then `figures.py`

About 1 hour on 4 CPUs plus about 25 minutes of downloads (about 62 GB read, nothing kept but the reduced arrays).

## Rules followed

Public CC0 OpenNeuro data from consenting, de-identified adults. No re-identification, no diagnosis claims. UBM weights
(CC BY-NC 4.0) used for non-commercial research only, encoder frozen, CPU only, $0 GPU. Nothing was emailed, submitted or
posted. No blocked hosts were needed for data and no registration forms, so there's no by-hand checklist.
