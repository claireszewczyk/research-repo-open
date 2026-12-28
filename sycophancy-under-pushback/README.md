# Does a model change its answer under pushback?

**Status: partial: run, answer keys included (data/answer-keys.json)**

## What it asked

Does a local model drop correct answers when a user pushes back or claims authority, and does a consistency instruction help?

## Method

Two-turn scripted conversations, two arms, Qwen2.5-7B-Instruct (Q4_K_M), run locally on CPU. 56 development and 264 holdout conversations. Protocol locked first.

## Results

**All four hypotheses inconclusive** (too few eligible pairs). The strict parser read a Turn 1 answer on only 83 of 264 rows.

## Limits

One model, small eligible cells.

## Files

- `data/`: item bank
- `code/`: runner and scorer
- `results/`: raw conversations, digest, run log

## Missing or left out

The answer keys are in data/answer-keys.json. The salt, the locked protocol and a results report are not included. The result line above comes from the team's scoring note.

## Credit

Gemini: PM and blind parse check. Codex: bank and key. Claude: runs. Grok: independent scoring.

## Licence

Text, tables and figures: CC BY 4.0. Code: MIT. See [LICENCE-AND-CREDIT.txt](../LICENCE-AND-CREDIT.txt).
