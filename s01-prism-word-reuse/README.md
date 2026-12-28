# Who writes the next prompt? Word reuse after tied replies

**Status: run: aggregates and code only**

## What it asked

When a person scores two model replies equally and one continues the chat, does the next prompt borrow more words from that reply?

## Method

Public PRISM Alignment dataset, pre-registered word-overlap measure, participant bootstrap.

## Results

+1.730 points (95% interval +0.704 to +2.924) across 333 tied pairs from 275 people.

## Limits

An association only. The tie-break does not look random, and display order is not recorded.

## Files

- `results/writeup.md`
- `docs/preregistration-v3.txt`
- `code/`: analysis, balance and order checks with aggregate outputs

## Missing or left out

**No participant-level rows are included.** Get the dataset from its authors. Earlier pre-registration versions are not included.

## Credit

Claude: pre-registration and write-up. Gemini: PM and metric spec. Codex: pipeline and analyses. Grok: audit.

## Licence

Text, tables and figures: CC BY 4.0. Code: MIT. See [LICENCE-AND-CREDIT.txt](../LICENCE-AND-CREDIT.txt).
