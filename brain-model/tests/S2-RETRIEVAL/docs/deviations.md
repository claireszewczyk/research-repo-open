# Deviations

Each entry is logged before looking at the affected results.

- D-0 (01:47 UTC, before the hash, label-free caching only): the pre-flight build of Surrey sub-001 and the batch
  runner's build of the same unit ran at the same time; the pre-flight process was stopped so that only one process
  wrote the unit (the downloaded EDF was complete: 236,728,064 bytes, matching S3). No effect on any number.
- D-1 (note, not a change): feature caching (label-free) started at 01:47, before the pre-registration hash at
  01:54:41 UTC, to save wall time. W6 did the same. No retrieval metric existed before the hash.
- D-2: installed `tabulate` into the venv so pandas can write markdown tables (reporting only, make_tables.py).
- D-3 (03:40 UTC, after the per-lab analysis finished and before any result was read): the secondary cross-lab
  step crashed because the ART feature count differs between BOAS (one EOG channel, 22 features) and SURREY (two EOG
  channels, 26). Fix: cross-lab skips any base whose feature dimension differs between the two labs (as already done
  for HAND); ART is therefore not reported cross-lab. Added a `resume` mode to analyze.py that reloads the per-lab
  results already written (results_partial.json, unchanged) and runs only the verdict and cross-lab steps, so the
  primary numbers are not recomputed. No primary statistic or rule changed.
08b5bb41930a5644f3f3d4abe426e8efbc44a95a445d9b3517a766cccaa64b4c  analyze.py
- D-4 (POST HOC, after reading the primary results; cannot change the verdict): `code/posthoc.py` tries to break the
  result: (a) concatenated handcrafted arms HANDz+ARTz and HANDz+ARTz+AMPz (+TIME) as one label-free arm, for P1
  and P2; (b) share of subjects with per-subject Δ1 > 0 and a sign test; (c) Wake-only per-class P@5 for ART vs UBM.
