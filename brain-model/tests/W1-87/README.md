# Idea #87: psychedelic brain vs infant brain in UBM space

A parallel session spun off from "UBM discovery round 2". It covers one idea only: does a brain on psychedelics sit closer to an infant's awake brain than an adult's in Meta's Universal Brain Model embedding space? Round 2's pick (#38) and its mouse kill tests weren't touched.

**Verdict: BLOCKED.** No reachable psychedelic EEG/MEG exists. The infant axis the test needs came back BROKEN: it's generic and alpha-sensitive. **Round 3: no**, except as a cheap add-on if zenodo.org is allowed (see below).

## Where to start

1. `docs/verdict.md`, one paragraph.
2. `docs/results.md`, the full numbers and the danger-ranked list of weird findings.
3. `figures/auc_overview.png` and `figures/alpha_twin_fraction.png`.
4. `docs/preregistration.md` (SHA-256 in `docs/preregistration.md.sha256`, hashed at 02:19 UTC before any signal data was downloaded), then `docs/deviations.md` (D1-D5, each logged before results were seen) and `docs/premortem.md`.
5. `docs/dinner_version.md` for a friend.

## Files

- `docs/` holds the pre-registration and its hash, premortem, deviations, results, verdict and dinner version.
- `results/main_results.json` has every pre-registered number, nulls and Holm included. `results/subject_scores_cross_pair.json` has per-subject scores. `results/dryrun_synthetic/` holds the synthetic dry-run (fake data, kept as a positive control for the kill tests).
- `code/run_all.sh` reruns everything: synthetic dry-run, S3 fetch, per-subject builds, analysis and figures. The pieces are `common.py` (harmonisation, HAND, UBM/PERM embedding), `fetch.py`, `build_subject.py` (one fresh process per subject), `worker.sh`, `analysis.py`, `h4_drug_transfer.py` (the drug test, ready but unrun), `figures.py` and `run_synth.sh`.
- Setup is `python3 -m venv DATA_DIR/ubenv`, then `pip install torch universal-brain mne scikit-learn scipy pandas matplotlib eeglabio pymatreader`. Weights download from Hugging Face. The full run takes about 2 hours on 4 CPUs and about 25 GB of temporary disk (ds004635 files are 550 MB each and are deleted after each build).

## What's still open

- **H4, the actual drug test, never ran.** `code/h4_drug_transfer.py` is written and dry-run on synthetic subjects. It still lacks the pre-registered alpha-matched variant, so add that before any real use.
- **Round 1 code wasn't diffed.** The round 1 zip couldn't come through this session's Drive tool (D1). Someone should diff `code/common.py` against round 1's `common.py` by hand.
- **K5 (age gradient within one device)** was nominally there for UBM (ρ −0.38) but failed Holm, and alpha alone did better (ρ −0.47). With more infants it might pass, though alpha would still beat it.
- **The infant data notes from round 2 need fixing.** ds004577 is mostly eyes-closed or sleep-labelled, not infant wake. ds003059 is fMRI, not MEG/EEG.

## By-hand checklist (needs you)

- [ ] **zenodo.org is blocked by the environment proxy (403).** It holds the only public psychedelic EEG I found (inhaled DMT, 35 people, eyes open and closed, record 3992359). If you want #87 tested at all, either allow `zenodo.org` in the environment's network settings, or download that record in a browser and put it in Drive. I didn't try to work around the block.
- [ ] Decide whether #87 is worth even that. My recommendation is no, given the results above.
- [ ] Optional: a free Hugging Face token. The weights download warned about anonymous rate limits.

Data are public, consented, de-identified OpenNeuro sets used under CC0. The UBM weights are CC BY-NC, so this is non-commercial research. There are no diagnostic claims, no individual-level inferences, and nothing was emailed, posted or submitted.
