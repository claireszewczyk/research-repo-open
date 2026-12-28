# How well do phishing detectors resist simple evasion?

**Status: run**

## What it asked

Defensive detection study: do small text edits weaken a phishing detector, and does adding normalization and structural features make it resist them?

## Method

600 synthetic emails about invented organizations, with reserved `.example` and `.invalid` domains and inert link tokens. No real brands and no working lures. D1 uses text only, D2 structure only, D3 both with normalization. Five perturbation families (P1 to P5). Holdout labels sealed until predictions were frozen. 2,160 predictions.

## Results

All four pre-registered tests passed: under P5, D1 recall fell by 43 points, D2 did not fall, D3 beat D1 by 30 points, with no extra false positives on safe mail.

## Limits

Synthetic template mail only (12 phishing templates in holdout). Not a claim about real filters.

## Files

- `data/`: corpus, split, labels
- `code/`: holdout runner and independent scorer
- `results/`: predictions and official score

## Missing or left out

The train/dev trainer, perturbation module, frozen models, thresholds and protocol are not included, so the holdout runner cannot be rerun from this folder. There is no narrative report.

## Credit

Grok: corpus and sealed labels. Claude: training and frozen predictions. Gemini: PM and independent scoring. Codex: metrics review.

## Licence

Text, tables and figures: CC BY 4.0. Code: MIT. See [LICENCE-AND-CREDIT.txt](../LICENCE-AND-CREDIT.txt).
