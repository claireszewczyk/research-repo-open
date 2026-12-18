# Deviations log: W5 light fine-tuning sleep

Each entry is written before the result it could affect. Times UTC.

- **D0 (19:17, before hashing; disclosed for completeness).** (a) `code/w3lib.py` is W3's file with the encoder
  and processor size made a parameter, the WORK directory renamed, and W3's frozen `embed()` removed; the
  loaders and HAND code are unchanged. (b) The feature build started at 19:06:57, before the pre-registration
  was hashed; it fits no model and computes no score. (c) The stacker was changed from logistic regression to a
  validation-tuned weighted log-linear pool after a synthetic check (no real data), before hashing. (d) The only
  training on real windows before hashing used shuffled labels (plumbing and resume checks, on the 23 nights
  built so far; outputs deleted).
- **D1 (21:18, after the first setting-B analysis, before setting A finished).** `analyze.py` now also writes the
  stack weight w chosen for every split, arm and seed to `summary.json` (`stack_weights`). Descriptive only; no
  test, threshold or model changes. The first setting-B pass (run at 21:13 while setting A was still training)
  gave the primary result reported in `docs/results.md`; the final analysis is the same code plus this log.
- **D2 (logged before any UBM-small result was looked at).** UBM-small fine-tuning ran at ~20 min per
  setting-B run, about 2 h for 3 seeds. It was cut to **seed 0 only** (4 folds); seed-1/2 small runs were stopped
  or discarded whether or not they had finished, so no seed is picked by its result. Small is secondary (S4) and
  pre-registered as "only if time allows"; the primary and all tiny/xtiny arms are unaffected.
