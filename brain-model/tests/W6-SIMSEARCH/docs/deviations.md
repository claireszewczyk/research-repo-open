# Deviations

Logged before looking at the affected results.

- D-1 (22:47–23:35 UTC, before any retrieval metric): the first caching job was stopped by the session's 30-min
  background limit after 22 units; restarted (idempotent, finished units kept, partial .tmp files deleted) with the
  ds004148 subjects split across both streams. No effect on any number.
- D-2: installed `tabulate` into the venv so pandas can write markdown tables (reporting only).
- D-3: container restart mid-caching (~00:15 UTC); caching resumed from the units already saved. No effect on numbers.
- D-4: second container restart (~00:45 UTC); resumed again.
- D-5 (after OOM at D5, before any primary result was printed or read): analyze.py kept every arm's matrices for all
  datasets in memory and was killed by the 16 GB limit. Fixed to keep only matrices used later (UBM*, PERM*, HAND
  candidates; full raw bases for D1/D2 for the cross-lab analysis, as float32). Statistics unchanged. New analyze.py
  sha256: ad5e9eb58fe51310ef56bf35ed8097a0dab9025ae8cca13dccec9017a6c9e277. The per-dataset log lines (n, seconds) were the only output seen.
  (D-5 cont.) also drop non-needed matrices inside run_dataset; final analyze.py sha256: f20d7132fccff91824c530f022ac30998957db4e6bbca30d902bdd531e4df16a
- D-6 (after seeing the primary results, clearly POST HOC): added `code/posthoc.py` (symmetric amplitude residualisation
  of UBM* and HAND*, RMS-only variant, HAND+AMP concatenation) and `code/posthoc_cross.py` (subject bootstrap for the
  cross-lab retrieval). Neither changes the pre-registered verdict. The pre-registered K2 is applied as written.
