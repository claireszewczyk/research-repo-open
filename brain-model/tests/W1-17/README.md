# Idea #17: finger-pulse PPG read as EEG, does UBM predict breathing rate?

One of six parallel sessions spun off from "UBM discovery round 2". This session only ran idea #17. Round 2's own pick (#38) and its kill tests weren't touched.

**Verdict: NULL.** UBM's frozen embeddings carry no breathing-rate information from PPG. They match scrambled weights and guessing the average, while handcrafted PPG-respiration features do well and transfer. The full paragraph is in `docs/verdict.md`.

**Round 3?** No, not as posed. The only thread worth picking up is a new pre-registration on token-level (un-pooled) features, and only if someone wants to test why the beat timing gets lost.

## Where to start

1. `docs/verdict.md`: one paragraph.
2. `docs/results.md`: all numbers, the kill tests, and weird findings ranked by danger. **Read danger item 1** before quoting the one test that "passed".
3. `docs/dinner_version.md`: the version for a friend.
4. `figures/fig1_mae.png`, `fig2_null.png`, `fig3_kills.png`.

## The method trail

- `docs/premortem.md`: what the two hostile reviewers would demand, the boring twins and how each is ruled out, and the five ranked failure reasons with their kill tests.
- `docs/preregistration.md` plus `docs/preregistration.sha256` (`ff3c6eaf2bfc372eb574ba1df3d1c75f596a6260d55040341b198e4d6fb75f9b`). Hashed and committed to a local git repo at 02:16 UTC on 16 Dec 2026, before any primary data download.
- `docs/deviations.md`: D0 to D6, each logged before results, with commit times. D6 was logged after the D1 and D2 numbers appeared and changes nothing.

## Dataset swap (important)

ds003838 and ds006848 have PPG and ECG but **no breathing channel**, and both come from the same lab. I swapped to AOMIC-PIOP1 (ds002785, primary) and ds003592 (second, Ithaca site). Both are CC0 on OpenNeuro, with a finger pulse oximeter plus a respiration belt, recorded at rest in an MRI scanner.

## Files

- `results/`: every JSON output, nulls included.
  - `primary.json`: all methods and the P1 to P6 tests
  - `kills.json`: K1 to K6
  - `null.json`: 200 shuffled-label refits
  - `qc.json`: per-subject segment counts
  - `verdict.json`
  - `exploratory_sanity.json`: post-hoc checks
  - `synthetic_dryrun/`: the dry run on planted data
  - `predictions.npz`
  - `s3_listings/`: the exact files and sizes used
  - build and analysis logs
- `code/run_all.sh` reruns everything (download, dry run, builds, analysis, figures, sanity checks), about 1 hour on 4 CPUs. It needs the venv described in the script.
  - `ppglib.py`: signal processing, reference, HAND, surrogates
  - `build_subject.py`: one fresh process per subject
  - `analysis.py`: the pre-registered analysis
  - `common.py`: round 1's shared code; the only change is a thread-count variable
  - also `synth.py`, `fetch.sh`, `s3list.py`, `figures.py`, `sanity.py`

## Still open

- Token-level (un-pooled) UBM features weren't tested.
- The no-training fusion estimator did far worse than expected (danger item 2). It could be a peak-picking bug. It doesn't change the verdict, but check it before anyone reuses that code.
- No wearable or ambulatory PPG set with a breathing reference was reachable. Both sets here are supine, in a scanner.
- The D2 per-site check couldn't run, because only site 1 has usable physiology.

## By-hand checklist (only if you want to go further)

- [ ] **physionet.org is blocked here.** Allowing it would open BIDMC (PPG plus manually annotated breaths, ICU patients) as a clinical third dataset. A Hugging Face mirror exists (`dronefreak/BIDMC-PPG-Respiration`, ODC-BY). I didn't use it, because that would have been a way around the block. Your call.
- [ ] Nothing in this run needed a registration form, an email or a submission.

## Rules followed

Public, consented, de-identified CC0 data only. Breathing rate is a physiological measurement and nothing here is a diagnosis. UBM weights are CC BY-NC 4.0, so this stays non-commercial research. Encoder only, CPU only, $0 GPU spend. Nothing was emailed, submitted or posted.
