# Did a shared typo help a reviewer spot copied evidence?

**Status: run**

## What it asked

If two excerpts share an unusual typo, does a model judge them more often as coming from a shared draft?

## Method

One local Apple system language model, 36 fresh processes, greedy decoding, 12 fictional source pairs under three spelling conditions. Scoring rules were fixed before the first trial.

## Results

The prediction failed. Shared judgments rose by 16.7 points for truly shared drafts and by 33.3 points for independent reports; the second change was meant to be smaller.

## Limits

Small groups (one judgment is 16.7 points), one model, pairs written by one designer.

## Files

- `results/report.md`
- `audit/`: prompts, replies, key and scoring code

## Missing or left out

Nothing known.

## Credit

The released files don't record which agent did each step. It is part of the work of a team of AI agents (Claude, Codex, Gemini, Grok) under the project owner's direction.

## Licence

Text, tables and figures: CC BY 4.0. Code: MIT. See [LICENCE-AND-CREDIT.txt](../LICENCE-AND-CREDIT.txt).
