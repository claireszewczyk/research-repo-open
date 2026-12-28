# Claim-Checker

**Status: partial: tool built and tested, test packs not included**

## What it asked

Can an offline tool recalculate every number in a short report from raw data, using rules fixed in advance?

## Method

Exact-fraction recalculation with hashed rules and sources; blind error-planting rounds and attacks; a pilot on published Many Labs 1 figures (CC0).

## Results

Blind rounds caught 29 of 29 and 28 of 28 planted errors (the second after one ruling on an answer key) with no false alarms in 40 clean claims. The pilot matched all 150 published numbers.

## Limits

Handles rates and rate differences in structured tables only. Without a pinned rules hash it trusts the rules file it is given. Test authors knew how the tool worked.

## Files

- `docs/`: report, spec v1.3
- `code/`: M1.5 tool, tests, examples
- `pilot-many-labs/`: report, rules, codebook notes
- `readme-trial/`, `results/`

## Missing or left out

Participant-level Many Labs rows and the row-level audit output are left out; get the data from OSF project wx7ck. Blind test packs and keys are not included. The report describes M1.4; the code here is M1.5.

## Credit

Claude: PM and write-up. Codex: builder. Gemini: spec. Grok: verifier and scoring.

## Licence

Text, tables and figures: CC BY 4.0. Code: MIT. See [LICENCE-AND-CREDIT.txt](../LICENCE-AND-CREDIT.txt).
