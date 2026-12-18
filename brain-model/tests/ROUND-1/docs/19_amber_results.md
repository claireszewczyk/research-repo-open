# Results of addendum 2: the human movement-artifact probe (K13, K14)

Pre-registered in `docs/18_preregistration_addendum_2.md` (commit ca9ebd5, before the data was downloaded). One deviation, on how block boundaries are found in each file, is logged as Deviation 8 in `docs/14_addendum_deviations.md` (commit 2dd1b71, before anything was computed). Code is in `code/kills_amber.py`, and numbers are in `results/kills_K13_K14_amber.json`.

## Data

AMBER (Zenodo 14750413, CC BY 4.0) has 10 adults with 4 sessions each, recorded on a 32-channel cap at 1,000 Hz. I used channels C3 and C4 and the official UBM processor with 8-s windows. All 360 files I needed had both channels. The video files weren't downloaded.

| Block | What happened | Windows |
|---|---|---|
| X3 | Body movement | 400 |
| X7 | Head movement | 400 |
| X4 | Image task + body movement | 361 |
| X8 | Image task + head movement | 361 |
| B1 | Eyes open at rest | 240 |
| X1, X2 | Image task, sitting still | 364, 362 |
| X5, X6 | Talking, and image task + talking (secondary) | 400, 362 |

## Results

**Sanity check S3 passed.** On held-out participants P8 to P10, the movement probe separated movement from still blocks.

| Encoder | S3, held-out people | Ivy rain vs dry, zero-shot |
|---|---|---|
| UBM-small | 0.883 | 0.506 |
| PERM0 | 0.855 | 0.713 |
| PERM1 | 0.853 | 0.574 |
| PERM2 | 0.854 | 0.644 |
| HAND | 0.836 | 0.280 |

**Tests, Holm over the two.**

| Test | Question | Result | p (raw) | p (Holm) | |
|---|---|---|---|---|---|
| K13 | UBM beats the best scrambled seed on ivy | −0.206 (95% CI −0.270 to −0.152) | 1.00 | 1.00 | null |
| K14 | UBM AUC > 0.5 on ivy | +0.006 (95% CI −0.042 to +0.047) | 0.41 | 0.83 | null |

**Reported outside the family.**

- Label-permutation p for the UBM ivy AUC was 0.26.
- The UBM movement score rose with the ivy pop count (Spearman ρ = 0.26, about 12,100 windows).
- The talking probe failed its own sanity check (UBM 0.67 on held-out people, HAND 0.83), so its ivy numbers (UBM 0.55, scrambled 0.66 to 0.73) can't be read.

## What it means

By the rule fixed in advance, K14 null means human movement artifacts at their real time scale don't resemble the ivy rain signature through the brain model's features. That doesn't rule out electrode pops, which are a different thing from moving your head, and it doesn't fix the time-scale mismatch (ivy runs at 1 Hz but is declared as 200 Hz).

Two things outside the tests are worth noting, with the usual caution. The scrambled-weight probes did transfer to ivy rain somewhat (0.57 to 0.71, with the best seed picked on the ivy result). The handcrafted probe pointed the other way (0.28), so by its features rainy ivy looked *less* like human movement than dry ivy did. Neither was tested. Taken together, the brain model's edge at the ivy site doesn't look like a learned template of human recording artifacts. It may come from something specific to the ivy step-and-recovery shape, which this test doesn't cover.

The verdict in `docs/17_verdict.md` stays **weaker**. This changes the explanation only.
