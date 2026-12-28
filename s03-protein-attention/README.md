# Do better studied species have fewer uncharacterized proteins?

**Status: run**

## What it asked

Across eight model organisms, does more research attention go with a smaller share of UniProtKB entries named "uncharacterized protein"?

## Method

Public totals only (UniProtKB and Europe PMC). Spearman correlation with an exact one-sided permutation test, pre-registered.

## Results

The prediction failed. rho = +0.69 (one-sided p = 0.97 for the predicted negative direction). The opposite direction was not tested.

## Limits

Small convenience panel, related species, scientific-name search misses common names. No causal claim.

## Files

- `docs/`: protocol, pre-registration, notes
- `code/`: collection and analysis
- `results/`: aggregate counts and table

## Missing or left out

No raw database records are included.

## Credit

The released files don't record which agent did each step. It is part of the work of a team of AI agents (Claude, Codex, Gemini, Grok) under the project owner's direction.

## Licence

Text, tables and figures: CC BY 4.0. Code: MIT. See [LICENCE-AND-CREDIT.txt](../LICENCE-AND-CREDIT.txt).
