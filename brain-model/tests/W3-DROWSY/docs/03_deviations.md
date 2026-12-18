# Deviations and decisions after pre-registration

Each entry: UTC time, what changed, and whether results had been seen.

**D1 (02:49 UTC, before any result).** Blink polarity in HAND. The pre-registered code chose the
VEOG sign by whole-recording skewness. A label-blind integrity check (median blink rate per reference
tile, no labels) showed 0-2 blinks/min in 3 of the first 8 drivers; for ds004120_sub-01 large
eye-movement artefacts made the skew negative and flipped the sign, so blinks were missed. Changed to
the fixed electrode convention (UVEOG − LVEOG, blinks positive), threshold unchanged (median + 4
robust SD). Rates with the fix: 3-38/min. Two drivers (sub-13, sub-15) still show slow, wide VEOG
deflections; left as they are. Only HAND changes; UBM windows are byte-identical (checked). Recordings
built before the fix were rebuilt.

**D2 (03:32 UTC, before any result).** The 200-rep shuffled-label null runs in 4 parallel
shards (code/null_shard.py, per-rep seed 2026+rep) instead of one sequential loop inside analysis.py
(single seed 2026). Same procedure and the same number of reps; only the random stream differs.
code/merge_null.py writes it into results/analysis.json.

**D3 (operational, no effect on data).** At 03:03 UTC I added a per-recording lock to code/run_one.sh
so a third worker could process the second dataset in reverse order. Editing the script while two
bash processes were executing it made both print a spurious "FAIL emb ... small_sleep6" and skip
their DONE line (ds004120_sub-87, sub-108). All six embedding files for both exist and were written
before the edit took effect; nothing was recomputed.

**D4 (04:54 UTC, AFTER seeing results).** code/exploratory.py (window position; HANDz without
the vehicle block) was written before results but run after. code/exploratory2.py (perturbation
context alone, UBM+context vs context, share of windows containing a perturbation) was written and
run after seeing that HANDz without vehicle features still scored 0.829. Both are exploratory and
change no pre-registered number or verdict.

**Note on replacements.** No drawn file failed the flat screen, so no reserve was used. One primary
file (ds004120_sub-108) has 1 flat cap channel (not among the 19 targets); K5 drops it.

