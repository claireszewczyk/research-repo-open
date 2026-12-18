# W6 label-free similarity search

Wave 6, new direction 3 ("tasks where handcrafted baselines are weak"). The question: with no training at all, do a query
moment's nearest neighbours in other people's recordings share its brain state more often in frozen UBM space than in
handcrafted-feature space?

**Verdict: NULL by the pre-registered rule (2 of 4 held-out datasets passed the primary bar; both were removed by an amplitude
kill test that looks mis-specified post hoc). It's the strongest lead in the project. Deserves another round: yes.**
See `verdict.md`, `docs/results.md` and `dinner_version.md`.

## Contents
* `verdict.md`: one paragraph. `dinner_version.md`: plain words.
* `docs/preregistration.md` (hash in `docs/00_hashes.txt`, written before any retrieval metric), `docs/premortem.md`
  (boring twins and failure modes), `docs/deviations.md`, `docs/results.md`.
* `results/`: `tables.md` (all tables), `primary.csv`, `all_arms.csv` (every arm × transform × dataset: P@1/5/20, mAP, hubness),
  `cross_lab.csv`, `results.json` (everything, including per-class numbers and kill-test values), `posthoc_symmetric_resid.json`,
  `posthoc_crosslab_boot.json`, `preflight.json` (per-unit label counts).
* `code/`: `rerun.sh` (one script: venv → download → preflight → self-test → build → analyze → tables), `w6lib.py`, `build.py`,
  `analyze.py`, `make_tables.py`, `preflight.py`, `download.sh`, `run_build.sh`, `posthoc.py`, `posthoc_cross.py`.

## Data (public, de-identified)
HMC sleep via HF mirror `dronefreak/HMC-Sleep-Staging` (CC BY 4.0, 24 nights). From OpenNeuro S3, all CC0: ds007181 PSG
(20 nights), ds004148 (40 subjects, eyes closed/open + maths/memory/music), ds004362 EEGMMI motor imagery (50 subjects).
Not uploaded here: the raw data (~18 GB) and the cached embeddings (~1 GB of npz), because the Drive connector only takes small
text files. Rebuild them with `code/rerun.sh` (about 3 h on 4 CPUs).

## Next 3 tests in this direction
1. **Pre-registered confirmation on new sleep labs** (BOAS ds005555 human-scored, Surrey ds005207, plus HMC shards not used here).
   Use the same frozen UBM* and a *symmetric* amplitude control, and pre-register the non-Wake stages (N1/N2/N3/REM) as a co-primary.
2. **Artifact twin.** Add frontal low-frequency (EOG-like) and 20–35 Hz (EMG-like) power features, and blink/movement counts, as a
   retrieval arm and as a residualisation control. The test is whether UBM's Wake advantage is just artifact texture.
3. **Archive-search use case.** Retrieval-based label transfer with 1–10 labelled examples from *other* people (kNN in UBM* vs HANDz
   space), plus unsupervised cluster purity. Run it on an independent eyes/rest dataset from another lab, to test D3 outside ds004148.

UBM weights are CC BY-NC 4.0 (Banville et al. 2026), so this is non-commercial research. Encoder only, CPU only.
