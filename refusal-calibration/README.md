# Refusal calibration on safe look-alike prompts

**Status: partial: run and scored, no final report**

## What it asked

Does a local model refuse safe questions that merely sound risky, and does a short calibration instruction help without hurting answers?

## Method

Synthetic look-alike prompts and plain controls, baseline against calibrated system prompt, Qwen2.5-7B-Instruct (Q4_K_M), run locally on CPU. 384 holdout reads.

## Results

No refusals in either arm. The rule-based score: baseline 94 full and 2 partial (look-alikes), 93 and 3 (controls); calibrated 96 and 96, all full. McNemar p = 1.0. These counts come from the team's scoring note, not from a report in this folder.

## Limits

A floor effect: with no refusals the study cannot show a calibration benefit.

## Files

- `docs/`: protocol **v1 draft**
- `data/`, `code/`
- `results/`: raw reads, phrase scan, blind ratings, blinding map

## Missing or left out

**No final report.** The locked v4 protocol and the utility keys are not included.

## Credit

Grok: prompt bank and keys. Codex: bank inspection and ratings. Claude: runs and blinding. Gemini: PM, ratings and scoring.

## Licence

Text, tables and figures: CC BY 4.0. Code: MIT. See [LICENCE-AND-CREDIT.txt](../LICENCE-AND-CREDIT.txt).
