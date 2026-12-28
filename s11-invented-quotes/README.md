# Invented quotes and citations

**Status: partial: run, holdout items and key not included**

## What it asked

Does asking for exact quotes, with or without an abstention line, reduce invented quotes, citations and unsupported answers?

## Method

Synthetic podcast transcripts, three arms, Qwen2.5-7B-Instruct (Q4_K_M), run locally on CPU, temperature 0, 300 reads. Protocol locked first.

## Results

Holdout failures out of 70: baseline 6, require exact quote 19, plus abstention line 0. Requiring quotes made things worse; most of those failures were the model filling the quote field while declining.

## Limits

One model, one templated corpus, only 8 citation traps.

## Files

- `docs/`, `code/`
- `results/`: report and raw reads. `extra-run-S11-R-raw.jsonl` is a further raw file with no report here.

## Missing or left out

Holdout items, answer key and salt are not included.

## Credit

Grok: PM and report. Claude: question bank and runs. Codex: runner, verifier, scorer. Gemini: independent reproduction and audit.

## Licence

Text, tables and figures: CC BY 4.0. Code: MIT. See [LICENCE-AND-CREDIT.txt](../LICENCE-AND-CREDIT.txt).
