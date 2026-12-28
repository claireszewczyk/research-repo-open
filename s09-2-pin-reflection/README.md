# Beat the reflection: PIN entry when the screen is seen too

**Status: partial: plan and results only**

## What it asked

If the per-entry random values never appear on screen, does the rolling-delta defense survive a camera that also sees the screen?

## Method

Synthetic simulation with locked arms, grid and pass bar. The run rebuilt the model after a logged deviation.

## Results

Haptic split code passed (0 of 2,000). On-screen offsets, edge-glow cue and shuffle failed (about 98% in the top 10). The fixed confirm target is 0.1% by design. Verified by Codex, Grok and Gemini.

## Limits

Simulation only. Timing and error figures are assumptions.

## Files

- `docs/`: protocol and pre-check memo
- `results/`: verdicts, cells, usability, run log

## Missing or left out

The attack and pre-check scripts are **deliberately not published**. There is no narrative report.

## Credit

Gemini: locked the defaults. Claude: protocol and run. Codex, Grok and Gemini: verification.

## Licence

Text, tables and figures: CC BY 4.0. Code: MIT. See [LICENCE-AND-CREDIT.txt](../LICENCE-AND-CREDIT.txt).
