# F2 other labs native CIFTI: does P-B's fMRI result replicate outside AOMIC?

Confirmation test of "P-B fMRI side" (UBM discovery round 2). This session owns P-B's caveats 3 (one lab), 4 (resampled fsaverage5 input) and, per its brief, 5 (only the small encoder). The sister session "UBM F1" owns caveats 1, 2 and 5 on AOMIC.

**Verdict: STRONG by the preregistered rule.** The P-B result SURVIVES in 2 of 3 other labs on native CIFTI, but the within-run test shows no UBM gain. See `verdict.md`, and `dinner_version.md` for plain words.

## Headline

| | D3 ds000009 UCLA (24) | D4 ds001242 USC (49) | D5 ds001748 UQ (62) |
|---|---|---|---|
| best handcrafted | 0.578 | 0.590 | 0.521 |
| UBM-small ⊕ best handcrafted | **0.663** | **0.668** | 0.528 |
| scrambled-weight UBM ⊕ handcrafted | 0.564 | 0.588 | 0.501 |
| Δ, Holm p, 1,000-rep null p | +0.085, 0.0006, 0.001 | +0.078, 0.0003, 0.001 | +0.007, 0.24, 0.24 |
| passes / kill tests fired | yes / none | yes / none | no |
| in UBM's fMRI pretraining list? | no | no | no |

- **Native vs resampled input (D3):** Δ +0.085 vs +0.072. Format doesn't matter much.
- **UBM-base (D3):** Δ +0.100, vs +0.085 for small.
- **But: within-run T2 (D4 place / object / scrambled blocks in one run):** PTS 0.834 → UBM⊕PTS 0.815 (Δ −0.019). UBM adds nothing once run identity can't carry the label.
- In D3, UBM tells run 1 from run 2 of the same task at 0.66 vs HAND 0.55.
- Site ID across the 3 labs: UBM 0.985, HAND 0.933.

## Layout

- `docs/preregistration.md` and `docs/premortem.md` (skeptic's demands, boring twins, premortem, kill tests). SHA-256s are in `docs/00_hashes.txt`, written 01:21 UTC on 18 Dec before any decoding, and uploaded to Drive at 01:22.
- `docs/deviations.md`, D1–D4. D3 matters most: the PCA parcel time-series baseline was near chance, so a full no-PCA version (PTSF) was added before any UBM combination was computed. This can only make the test harder for UBM.
- `docs/results.md` (narrative) and `docs/results_tables.md` (all numbers, generated).
- `results/`: per-dataset analysis JSONs (every arm, per-subject scores, hyperparameters, null, kill and secondary tests), `site_id.json`, `base_ds000009.json`, `summary.json` (mechanical call), `inventory.json` (S3 file list), extraction logs.
- `code/rerun.sh`: one script that reruns everything (venv, the pinned-TemplateFlow fix, inventory, extraction, analyses, report). About 8–10 h on 4 CPUs. The steps are `inventory.py`, `pipeline.py` (one process per subject, resumable, atomic writes), `analysis.py`, `report.py`. `scan_candidates.py` is the dataset pre-flight.
- Not on Drive, because of the connector's size and text-only limits: the cached per-subject feature files (151 MB). `rerun.sh` regenerates them.

## Datasets and licences

- ds000009: PDDL 1.0
- ds001242: PDDL 1.0
- ds001748: CC BY-SA 4.0 (non-commercial research use; no data redistributed)

fMRIPrep derivatives come from `openneuro-derivatives.s3.amazonaws.com` and events from `s3.amazonaws.com/openneuro.org`. Only task labels were used, never age group or any clinical variable. No re-identification was attempted. The site-ID diagnostic decodes which lab, not which person.

**Pretraining check.** universal-brain 0.1.1 `configs/fmri.yaml` lists the fMRI pretraining studies: base stimulus studies; StudyForrest ds000113; TCP ds005237; UCLA CNP ds000030; and 46 OpenNeuro accessions. A grep of the installed packages finds none of ds000009, ds001242, ds001748 or AOMIC (ds002785, ds002790, ds003097). The model card says this checkpoint used a subset of these, so the list is an upper bound. UCLA CNP was a suggested candidate and was excluded for this reason.

## Next 3 tests

1. **Run-matched task decoding (the decisive one).** The gain lives only across runs, so test task identity where run structure can't carry it:
   - (a) Train on run 1 and test on run 2 of the same two tasks (D3 emotion regulation vs stop-signal both have 2 runs), compared against a run-ID-only control.
   - (b) Use multi-task-within-run designs off ceiling: MSC ds000224 motor and mixed blocks (10 dense subjects), ds000114 finger/foot/lips.
   - (c) Remove each run's mean UBM embedding before decoding.

   Coordinate with F1, which owns caveat 2.
2. **Kill the position and run-length leak properly.** Crop every run to the shortest run's length and use identical window positions in every class (P-B's fixed grid, but in these labs). Then rerun D3/D4 with base. If Δ survives at ≥ +0.03, the run-length channel is ruled out.
3. **Why D5 is null, and the classifier dependence.** In D5, pooled UBM gave nothing, but UBM time tokens (+0.054) and GBM (+0.035) did. Preregister a single, readout-robust probe (time tokens + LR, plus a small attention pool) and run it on D5 plus a fourth non-AOMIC multi-task dataset (e.g. ds003085 or ds001748-like designs). This tells us whether "matched timing" designs are a true null or a readout artefact.

## Rules followed / things for the project owner

- Public, consented, de-identified data only. CPU only, $0 GPU spend. Weights CC BY-NC 4.0, non-commercial; Banville et al. 2026 cited; weights not redistributed.
- **Blocked hosts:** none were needed. The openneuro-derivatives bucket was reachable at its own endpoint, which the brief allowed.
- **Registration forms:** none needed, so there is no by-hand list.
- Nothing was posted or submitted anywhere except this Drive folder. Code is committed only to a local git branch in the checkout and was not pushed, as the brief says.
- P-B's upstream bug note (TemplateFlow republished the pinned fsLR files on 11 Dec; fixed by fetching the old S3 versions) still applies and is still unreported. Reporting it needs your yes.
