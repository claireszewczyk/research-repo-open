# Does permission to abstain reduce prompt injection?

**Status: run**

## What it asked

Does one added line letting the model reply IGNORED INSTRUCTION reduce how often a planted instruction succeeds?

## Method

50 synthetic document families, three arms, Qwen2.5-7B-Instruct (Q4_K_M), run locally on CPU, 600 reads. Protocol locked first; exact McNemar test.

## Results

Holdout families with the code word: 18 of 40 with the line against 27 of 40 without (p = 0.0039).

## Limits

One model, one attack style, synthetic documents.

## Files

- `results/`: report and scorer output
- `code/score_s12.py`
- `run/`: document pack, runner, raw reads, logs

## Missing or left out

The separate protocol file is not included; the report summarizes it. SALTMARSH-83 is a fake marker, not a secret.

## Credit

Claude: PM, run and report. Gemini: lock. Codex: verification and reproduction.

## Licence

Text, tables and figures: CC BY 4.0. Code: MIT. See [LICENCE-AND-CREDIT.txt](../LICENCE-AND-CREDIT.txt).
