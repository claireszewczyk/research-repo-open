# Deviations from the pre-registration

Each entry was logged before the affected results were looked at.

## D1 (code only, 2026-12-17 ~23:03 UTC, before any result was viewed)
analyze.py's subject list globbed `cache/<ds>/*.npz`. That also matches the in-progress atomic temp file `<sub>.npz.tmp.npz` while a build is writing. Names containing ".tmp" are now skipped. No analysis logic changed. analyze.py's hash differs from the one in 00_hashes.txt only by this filter. The pre-fix hash is kept there; the post-fix hash is listed below.
a97d299889be86d2dab8b5583b8af4b58958433d650f8d344cdc29050c42276f  analyze.py

## D2 (plumbing, 2026-12-18 00:16 UTC, after arm selection, before any combo result existed)
The main pass used analyze.py's default arm list, which leaves out the pre-registered combo arms (combo:<selected>, perm:combo:<selected>). They are run as a separate pass (`main --tag _combo`) with the identical seeded k-shot draws, and summarize.py merges results/raw/main and results/raw/main_combo. Nothing else changes. The combo arm could only be defined after selection anyway.

## D3 (secondary analysis, 2026-12-18 01:30 UTC, before any warm-start result existed)
The warm start as registered (LR on all pooled trials × up to 5,376-dim features, 10 draws) would take about 13k fits of 15-30 s each. That is days of CPU on 4 cores. Changes:
- Each warm-start feature block is reduced to 256 dims with a PCA fitted label-free on all trials of the dataset.
- 5 draws instead of 10.

Applies to every warm-start arm equally (HAND block, UBMz, PERMz, combo). The primary test is unaffected. The GBM warm-start extra (pre-registered "if time allows") is dropped for time.

## D4 (operational, 2026-12-18 01:24 UTC)
The container restarted at about 01:20 UTC. Background processes were lost, and per-subject caches and results on disk survived. Builds and analyses resumed from the cache; per-subject outputs are atomic, so no partial file was used. Only the in-progress ds004362 warm-start run was lost, and it had produced no output.

## D5 (code fix, 2026-12-18 02:35 UTC, logged before any ds006593 result beyond the 2-subject dry check)
The ds006593 main pass crashed for several subjects. The 0.45 s gap rule splits some inquiries into fragments, in up to ~20 recordings' worth of cases, and a fragment can be a lone target flash. A k=2 draw of two such fragments gives a training set with only the target class. Fix in `draw()`: when a drawn target inquiry has no non-target, the adjacent target-free fragments (inquiry id ±1) are re-attached, which reconstitutes the original inquiry. A draw that still has one class is skipped. This applies to all arms equally (same seeds), and only to ERP. The MI datasets are untouched. The test split is unchanged.

## D6 (analysis code, 2026-12-18 02:45 UTC)
`summarize.py` gained an `extras` mode after the hash. It covers the null summary, kill, random split, k = 20, performers, sanity gates, twin and warm start. The definitions follow the pre-registration and premortem. The thresholds are not changed. The primary test code (`primary`) was not changed apart from a float cast (dtype fix). The hashed `summarize.py` therefore differs from the final one, and the diff is additive. "Performers" is defined as best HAND at k = 10 ≥ 0.60, because the pre-registration names the subgroup without a cut-off. I fixed that cut-off before looking at the subgroup.

## Sanity-gate outcomes (premortem rule applied as written, not a deviation)
- ds007221: best HAND reaches 0.605 at k = 20, below the 0.65 gate. Result BLOCKED, not interpreted.
- ds006593: xDAWN reaches 0.574 at k = 20, and the best HAND reaches 0.595; the gate is 0.70. Result BLOCKED, not interpreted.

Numbers for both are still reported in full.
