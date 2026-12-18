# S2 label-free retrieval confirmation (new sleep labs, fair controls)

A pre-registered confirmation of W6's best lead. With no training, do a moment's nearest neighbours in OTHER people's
recordings share its brain state more often in frozen UBM-base space than in handcrafted space? The test used three
new labs, a no-Wake co-primary, symmetric amplitude control, an artifact twin and a timing twin.

**Verdict: STRONG by the pre-registered rule (3/3 labs pass, no kill fires), with a post-hoc dent: a combined
HAND+artifact arm cuts BOAS below the bar.** See `verdict.md`, `docs/results.md` and `dinner_version.md`.

**Another round: yes.** It is the first EEG result in the project to replicate on fresh labs under pre-registered
kills.

## Contents
- `verdict.md`: one paragraph. `dinner_version.md`: plain words.
- `docs/preregistration.md` + `docs/00_hashes.txt` (hashed 01:54:41 UTC and uploaded before any retrieval metric),
  `docs/premortem.md` (skeptics, boring twins, ranked failure modes), `docs/deviations.md` (D-0 to D-4),
  `docs/results.md`.
- `results/`:
  - `tables.md`: every table.
  - `primary.csv`, `all_arms.csv` (every arm × lab × P1/P2: P@1/5/20, mAP, hub skew, per-class P@5), `cross_lab.csv`.
  - `results.json`: everything, including the verdict, Holm table, kill values, per-subject Δ, label transfer and
    clusters.
  - `results_partial.json`: per-lab results as first written.
  - `posthoc_breaks.json`.
- `code/`:
  - `rerun.sh`: one script that runs venv → unit lists → self-test → build → analyze → tables.
  - `s2lib.py`, `build.py`, `analyze.py`, `make_lists.py`, `run_build.sh`, `make_tables.py`, `posthoc.py`.

## Data (public, de-identified, all CC0 from OpenNeuro S3)
| lab | dataset | used |
|---|---|---|
| BOAS | ds005555 (Bitbrain), PSG, human-consensus stages | first night of the first 25 people |
| SURREY | ds005207 (Surrey cEEGrid study), PSG | all 19 nights with PSG + sleep profile |
| EYES | ds003478 (Allen lab, Arizona), rest run 1 | first 40 subjects; eye state from 1-min instructed blocks inside one file |

Sleep used F4, C3, C4 and O2. The eyes lab used 19 10-20 channels. EOG was used only in the artifact twin.
ds003478 is a depression-rest dataset, but only eye-state labels were used. No participant or clinical file was
read, and nothing here is a clinical claim.

Not uploaded: the raw data (about 6 GB, deleted after caching) and the cached features (about 0.47 GB of npz), because
the Drive connector takes only small text files. `code/rerun.sh` rebuilds them in about 1.5 h of caching plus about
15 min of analysis on 4 CPUs.

## Next 3 tests in this direction
1. **Pre-registered no-Wake confirmation against HAND+ART.** Make sleep without Wake the sole primary. Make the
   combined HAND+ART(+AMP) arm the baseline to beat. Use more labs: EESM19 ds005185, ds007181 nights not used in W6,
   HMC shards not used in W6, and more BOAS people. This settles whether the N1/N3 advantage is real or BOAS-style
   artifact information.
2. **Cross-lab auto-labelling where supervised models break.** Label a new lab's nights by kNN in UBM space from a
   pile of 1, 3 or 10 labelled nights from another lab. Compare with GBM/LR on HANDz+ART trained on the same pile.
   S2 hints that kNN-UBM transfers better across labs (κ 0.69 vs 0.53 Surrey → BOAS).
3. **Within-file rest states in more labs.** Eyes open/closed within one file in ds005305 (France, 165) and
   ds007823 (Cuba; use only one of its duplicate ids). Add task-vs-rest within file, and the ds003478 ↔ ds004148
   cross-lab pair that S2 didn't have time for.

UBM weights are CC BY-NC 4.0, so this is non-commercial research. Encoder only, CPU only, $0 GPU.
