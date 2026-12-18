# S5 retrieval on a named held-out dataset (Getzmann lifespan rest)

One pre-registered test of Meta's Universal Brain Model (UBM-base, encoder only, CPU, non-commercial). The question was whether UBM's frozen embeddings retrieve eye state (open vs closed) from other people better than a strong hand-built feature set, on a dataset UBM never saw in pretraining. The dataset is ds005385, Getzmann2024Resting, CC0. Per the A1 audit it is a NeuralBench age/sex primary and was held out of pretraining.

**Verdict: KILLED.** See `verdict.md`. UBM beat the hand-built arm on both primary tests (P1 +0.036, P2 +0.080, both Holm p = 0.002) and on the pre-declared amplitude/artifact residualisation. A pre-registered boring twin (per-file properties) matched it, though. Post-hoc, one file-level number, the posterior DC offset, carries the signal on its own. Plain-words version: `dinner_version.md`.

## What's here

| path | what |
|---|---|
| `verdict.md` | one paragraph, starts with the verdict word |
| `dinner_version.md` | plain-words summary |
| `docs/preregistration.md` | the design, frozen before any metric |
| `docs/00_hashes.txt` | SHA-256 of the pre-registration, premortem, code and subject lists, written 2026-12-18T06:03:52Z |
| `docs/premortem.md` | skeptical-reviewer and signal-engineer lists, boring twins, kill thresholds |
| `docs/deviations.md` | D-1 (cache started before the hash), D-2 (key secondary added before any metric), D-3 (one post-hoc analysis, labelled) |
| `docs/results.md` | full results, kills, descriptives, post-hoc, limitations |
| `docs/lists/` | the seeded 300-person draw and the reference-lab lists |
| `results/` | `results.json` (every number), `tables.md`, CSVs, `posthoc_file_twin.json` |
| `code/` | `rerun.sh` (one script, end to end), `make_lists.py`, `s5lib.py`, `build.py`, `run_build.sh`, `analyze.py`, `make_tables.py`, `posthoc.py` |

Not uploaded: the feature caches (380 npz files, 1.2 GB). They're over the Drive connector's roughly 7 MB, text-only limit, and `code/rerun.sh` rebuilds them from s3.amazonaws.com/openneuro.org in about 2.5 hours on 4 CPUs.

## Rerun

`bash code/rerun.sh`. It makes the venv, installs packages, draws the subject lists (seed 20261218), runs the synthetic self-test, builds features, runs the pre-registered analysis, writes the tables and runs the post-hoc ablation. UBM weights come from Hugging Face (CC BY-NC).

## Rules kept

Public, CC0, de-identified data only. Eye state is the only label. No age, sex or person prediction, and no person-matching. Retrieval neighbours always come from other people. Age bands appear only as group-level descriptives of the eye-state contrast. CPU only, $0 GPU. Nothing was pushed to GitHub or posted anywhere. No blocked host was needed.

## Call on another round

**Yes, but a narrow one, and not a pivot.** UBM's edge here is real in the narrow sense. It is consistent across 220 of 300 people and all five age bands, it survives amplitude and artifact residualisation (unlike S3's FRANCE), and it is largest with small reference piles. But this dataset can't separate eye state from recording block, and file-level electrode drift alone matches UBM. That isn't the clean hit the project owner's "pivot everything" rule asks for. The next round should use designs where the file can't leak the label.

## Next 3 tests

1. **Within-file eye-state alternation.** Rerun the frozen S5 recipe on resting data where EO and EC alternate inside one continuous file, with per-file z. Any per-file twin is then label-blind by construction. A candidate held out of pretraining needs checking against the A1 list first.
2. **DC-proof rerun on Getzmann.** Demean and high-pass each window before both UBM and the hand features. Add a per-window posterior DC twin. Report how much of UBM's +0.036 survives and whether UBM embeddings can be regressed onto window DC. The cache is already built, so this is cheap.
3. **Getzmann acq-pre vs acq-post cross-block retrieval.** Queries come from the pre-task block and neighbours from the post-task block, other people only. Electrode settling differs between blocks, so if the DC/order story is right, the file twin should collapse across blocks while a brain-state signal should hold.
