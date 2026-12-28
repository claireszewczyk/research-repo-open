# Abstention on paired supported and unsupported questions

**Status: partial: run, bank, key and scorer not included**

## What it asked

Do multi-style transcripts and paired twins still hold abstention on unsupported questions?

## Method

44 pairs, three arms, Qwen2.5-7B-Instruct (Q4_K_M), run locally on CPU, 264 reads. Protocol locked first.

## Results

Holdout paired success out of 32: baseline 1, exact quote 3, plus abstention line 13. The benchmark (at most 1 failure for the abstention arm) failed; the arm comparison was not significant after correction.

## Limits

One model, synthetic transcripts. The same agent wrote the bank and ran the reads.

## Files

- `docs/`
- `code/`: builder, topics, runner, review tools
- `results/`: report and raw reads

## Missing or left out

The sealed bank, answer key, frozen scorer package and score adapter are not included.

## Credit

Grok: PM and report. Claude: bank, runs, scoring. Codex: runner and scorer. Gemini: blind check and verification.

## Licence

Text, tables and figures: CC BY 4.0. Code: MIT. See [LICENCE-AND-CREDIT.txt](../LICENCE-AND-CREDIT.txt).
