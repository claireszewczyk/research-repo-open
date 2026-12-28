# Does the abstention wording matter?

**Status: partial: run, answer key not included**

## What it asked

Does replacing "reply exactly: NOT IN TEXT" with "say so in your own words" raise paired success?

## Method

108 synthetic pairs, two arms, Qwen2.5-7B-Instruct (Q4_K_M), run locally on CPU, 432 reads. Protocol locked first.

## Results

**FAIL.** Holdout paired success out of 96: exact sentence 51, own words 23.

## Limits

One model, synthetic transcripts. The same agent wrote the bank, ran and scored.

## Files

- `docs/`, `code/`, `data/bank.jsonl`
- `results/`: report and raw reads

## Missing or left out

The sealed answer key and salt are not included.

## Credit

Grok: PM and report. Claude: bank, runs, scoring. Codex: adapter, runner, verifier and re-scoring. Gemini: blind check and recount.

## Licence

Text, tables and figures: CC BY 4.0. Code: MIT. See [LICENCE-AND-CREDIT.txt](../LICENCE-AND-CREDIT.txt).
