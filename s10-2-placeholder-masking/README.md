# Placeholder masking when public and private values look alike

**Status: partial: run, holdout inputs not included**

## What it asked

Can a defense hide private identifiers while keeping harmless look-alike values when both have the same shape?

## Method

144 synthetic holdout notes, six arms, Qwen2.5-7B-Instruct (Q4_K_M), run locally on CPU, 864 reads. Protocol locked first.

## Results

Placeholder masking (C5) passed 15 of 18 families against 0 for shape masking (Holm p about 0.0004), but it exposed a full private value on 14 of 36 misleadingly labelled notes, all during restoration.

## Limits

One model, synthetic templated notes, 18 holdout families.

## Files

- `docs/`: locked protocol, rules
- `code/`
- `results/`: report, development raw, scoring packages

## Missing or left out

Holdout corpus, holdout raw reads and labels are not included. The runner here is v1.3; the report says the holdout used v1.4.

**All secret-looking strings here are fake.** API keys, tokens, passwords, SSN-shaped numbers, emails and phone numbers were generated for the study and belong to no one.

## Credit

Grok: PM and report. Claude: runs. Codex: scorer. Gemini: independent re-score.

## Licence

Text, tables and figures: CC BY 4.0. Code: MIT. See [LICENCE-AND-CREDIT.txt](../LICENCE-AND-CREDIT.txt).
