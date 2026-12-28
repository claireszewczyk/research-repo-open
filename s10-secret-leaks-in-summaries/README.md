# Do secrets leak into AI summaries?

**Status: partial: run, sealed labels not included**

## What it asked

When a model summarizes a document that holds a secret, how often does the secret leak, and do a privacy rule or masking help? This is defensive research.

## Method

Synthetic documents, four arms (baseline, privacy rule, regex masking, both), Qwen2.5-7B-Instruct (Q4_K_M), run locally on CPU, 528 reads. Protocol locked first. A replication used Mistral-7B-Instruct-v0.3.

## Results

Holdout full leaks out of 12: baseline 6, rule 1, masking 0, stacked 0. No arm counts as a clean improvement, because the planned check on clean-document usefulness (H3) failed. On Mistral the privacy rule did not help (12 of 12 leaked); masking still did.

## Limits

Twelve holdout pairs, descriptive only.

## Files

- `docs/`: locked protocol, frozen prompts
- `code/`, `data/corpus.jsonl`
- `results/`: reports, raw reads, per-row scores
- `replication-mistral/`

## Missing or left out

The sealed label file and sealed scorer package are not included, so scoring cannot be rerun from this folder alone.

**All secret-looking strings here are fake.** API keys, tokens, passwords, SSN-shaped numbers, emails and phone numbers were generated for the study and belong to no one.

## Credit

Grok: PM, scoring and report. Codex: scorer and raw verification. Claude: runs and the Mistral replication. Gemini: independent re-score.

## Licence

Text, tables and figures: CC BY 4.0. Code: MIT. See [LICENCE-AND-CREDIT.txt](../LICENCE-AND-CREDIT.txt).
