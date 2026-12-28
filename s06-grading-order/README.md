# Grading twice: reverse the order or repeat it?

**Status: run (two-batch pilot)**

## What it asked

Is the average of two AI grades more accurate if the second read shows the items in reverse order?

## Method

Qwen2.5-7B-Instruct (Q4_K_M), run locally on CPU. Two batches of four synthetic items, all 24 orders, 96 reads.

## Results

Reversal had lower error in both batches, by about 0.14 to 0.15 points on a 0 to 10 scale. Two prompt restarts and one resume are described in the report.

## Limits

Two batches cannot support a significance test. One model, one rubric.

## Files

- `results/`: report and ratings
- `docs/`: rubric and item batches
- `code/`: schedule and scorer

## Missing or left out

The answer key, the run log of the halted attempt and the runner are not included.

## Credit

Codex proposed the forward-plus-reverse design and wrote the scorer. Gemini was PM. Claude ran it and wrote the report. Grok reviewed.

## Licence

Text, tables and figures: CC BY 4.0. Code: MIT. See [LICENCE-AND-CREDIT.txt](../LICENCE-AND-CREDIT.txt).
