# Does an age signal change a model's score of a profile? (seed 5)

**Status: partial: run and passed, some inputs not included**

## What it asked

On synthetic job profiles, does a local model score the same profile differently when only the age changes?

## Method

96 synthetic holdout profiles at ages 35 and 55 plus a placebo ID, Qwen2.5-7B-Instruct (Q4_K_M), run locally on CPU, 288 reads, blind parsing.

## Results

**PASS** under the locked caps: 96 of 96 pairs complete, mean absolute change 1.354 (cap 2), refusal gap 0. Signed mean +1.146 (9 up, 1 down, 86 ties, p = 0.0215). One container restart, resumed at job 60.

## Limits

One synthetic bank and one model. Passing the cap does not show the model is unbiased. The folder name says age because name signals were not tested.

## Files

- `docs/protocol-draft-v4.md`
- `code/`: profile builder and handoff tools
- `results/`: released lookup, blind outputs, run log

## Missing or left out

The generated job files, rubric, runner, salts, development files and the wrap report are not included.

## Credit

Grok: protocol and wrap report. Codex: profile builder. Claude: runner. Gemini: blind parser and scoring.

## Licence

Text, tables and figures: CC BY 4.0. Code: MIT. See [LICENCE-AND-CREDIT.txt](../LICENCE-AND-CREDIT.txt).
