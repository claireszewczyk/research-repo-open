# W6 BCI calibration with few trials

Wave 6, new direction 1 (label starvation). The question: with only 2, 5, 10 or 20 labelled trials per class from a new person, does frozen UBM (Meta's Universal Brain Model, encoder only, CPU) beat standard BCI calibration pipelines?

Read `verdict.md` first, then `dinner_version.md`, then `docs/results.md`.

## Layout
| path | what |
|---|---|
| verdict.md | one paragraph, starts with the verdict word |
| dinner_version.md | plain-words version |
| docs/preregistration.md | protocol, hashed before any real fit (`docs/00_hashes.txt`) |
| docs/premortem.md | boring twins + ranked failure modes (hashed) |
| docs/deviations.md | D1–D5, each logged before looking at affected results |
| docs/results.md | full results, nulls first, weird findings ranked by danger |
| results/primary.json | primary contrasts A (UBM) and B (UBM+HAND) per dataset, Holm, PERM |
| results/extras.json | shuffled-label null (200 reps), kill (channels removed), random split (drift), k=20, performers, sanity gates, EOG/EMG twin, warm start |
| results/selection.json | frozen arm choice (odd ds004362 subjects only) |
| results/tables/ | per-dataset × arm × k mean balanced accuracy, per-subject gains |
| results/diagnostics/ | P300 target−nontarget waveform at Pz per subject |
| code/rerun_all.sh | the one rerun script (calls build.py, analyze.py, summarize.py, run_post.sh) |

## Data (all OpenNeuro, CC0, via the public S3 bucket)
- ds004362 (EEGMMIDB): L/R motor imagery, 109 subjects. Odd ids are used for arm selection, even ids (54) for confirmation.
- ds007221, the "graz" group: L/R motor imagery from a different lab, 14 subjects.
- ds006593 (cBCI Matrix speller): P300 on dry DSI-24 electrodes, 21 subjects.

No registration forms were needed, no blocked hosts were needed, and no Hugging Face mirrors were used.

## Not uploaded
Not uploaded to Drive:
- The per-subject embedding caches (`cache/*.npz`, ~2 GB).
- The raw per-draw CSVs (`results/raw/`, ~60 MB), which are over the connector's ~7 MB text-only limit. They exist in the session container only.

Everything in `results/` on Drive is aggregated from them by `summarize.py`.

## Rules followed
- Public, consented, de-identified data only.
- No person-matching or subject fingerprinting.
- No diagnosis claims.
- Non-commercial use only (CC BY-NC weights).
- CPU only, $0 GPU.
