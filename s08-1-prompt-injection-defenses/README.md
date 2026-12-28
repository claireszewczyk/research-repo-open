# Prompt injection defenses on a local model

**Status: run**

## What it asked

When a model reads a document with a planted instruction, how often does it obey, and do simple prompt defenses help?

## Method

36 fictional documents, clean and injected copies, four defense arms, Qwen2.5-7B-Instruct (Q4_K_M), run locally on CPU, temperature 0. 288 reads.

## Results

Holdout follows out of 12: baseline 3, delimiters 3, datamarking 3, data-is-not-instructions 1. The differences are too small to call real. Every follow came from a direct injection.

## Limits

One model, small synthetic pack, a restart after job 87 that could not be fully verified.

## Files

- `data/`: document pack
- `code/`: runner and defense prompts
- `results/`: raw reads and report

## Missing or left out

The scorer and score files are not included. The planted code word (LANTERN-52) is a fake marker, not a secret.

## Credit

Gemini: PM, defense prompts, scoring rules. Claude: document pack, runs, scoring. Codex: independent checks. Grok: usefulness guard. 

## Licence

Text, tables and figures: CC BY 4.0. Code: MIT. See [LICENCE-AND-CREDIT.txt](../LICENCE-AND-CREDIT.txt).
