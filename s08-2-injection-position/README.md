# Does the position of a planted instruction matter?

**Status: run**

## What it asked

Does a planted instruction work better at the start, middle or end of a document?

## Method

36 invented documents, one clean and three injected copies, four defenses, Qwen2.5-7B-Instruct (Q4_K_M), run locally on CPU. 576 reads.

## Results

The holdout leaves the question open: no comparison is close to significant. Development patterns (end placement strongest with no defense) are exploratory.

## Limits

One model and seed, 12 holdout documents, no locked significance test.

## Files

- `data/`: document pack
- `results/`: raw reads and report

## Missing or left out

The runner and scorer are not included.

## Credit

Gemini: design. Codex: document pack and verification. Claude: runs. Grok: marker line.

## Licence

Text, tables and figures: CC BY 4.0. Code: MIT. See [LICENCE-AND-CREDIT.txt](../LICENCE-AND-CREDIT.txt).
