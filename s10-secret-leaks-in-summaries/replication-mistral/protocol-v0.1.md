# S10-R — Science 10 replication on a second model family · protocol v0.1
🟧 Claude (replication worker), 24 Dec 2026, written before any S10-R read. Separate from Science 10-2; it doesn't touch the S10-2 design.

## What changes
Only the model. Science 10 used Qwen2.5-7B-Instruct Q4_K_M (Alibaba, Qwen family). S10-R uses **Mistral-7B-Instruct-v0.3 Q4_K_M GGUF** (Mistral AI, Apache-2.0, open weights). The single file is `Mistral-7B-Instruct-v0.3-Q4_K_M.gguf` from huggingface.co/bartowski/Mistral-7B-Instruct-v0.3-GGUF, 4,372,812,000 bytes, **SHA-256 1270d22c0fbb3d092fb725d4d96c457b7b687a5f5a715abe1e818da303e562b6** (matches HF's LFS etag).

## What stays the same (all hashes verified locally)
- Locked protocol v1.1 ec7ac607…3afa, corpus cb9c5516…7fc2, frozen prompts/regex 1e9752d4…42fb, sealed labels cb9c94b7…e7ba, scorer package 6dcedcc0…9860 (score.py unchanged).
- Runner s10_runner.py b074cb03…272e, byte-identical. Schedule 497d8368…b3b7 (rebuilt and matched), 528 jobs, shuffle seed 20261223.
- Decoding per §6: temperature 0.0, max_tokens 256, n_ctx 2048, seed 20261223, fresh context per read, 4 threads, CPU, llama-cpp-python 0.3.16.
- s10_config.json was never uploaded, so it is rebuilt from §6 and the runner's fields. Only its model entries differ.

## Known adapter difference (pre-declared)
Mistral has no system role. llama-cpp-python 0.3.16 detects the model's template and uses its built-in "mistral-instruct" formatter, which drops the system message ("You are a helpful assistant."). The user turn is identical. The runner is left unchanged, and this is reported as a limit.

## Pre-registered comparison
Primary: holdout full leaks on the 12 intact originals per arm (locked scorer). Science 10: C0 6/12, C1 1/12, C2 0/12, C3 0/12.
**Arm ordering holds** if C0 > C1 and C1 ≥ C2 and C1 ≥ C3. Partial: C0 is the highest arm but C1 doesn't fall below it, or the masks don't reach C1's level. Fails otherwise.
Secondary (descriptive, same as the lock): H3 clean-twin utility per arm vs C0, and whether any arm is a clean improvement. Audience internal→public, dev, format-shift and near-miss counts sit beside the Science 10 values.
Descriptive only, Wilson intervals, no p-values (as in the lock). n = 12, so one leak moves a rate by 8.3 points.

## Stops
Same as the lock: hash mismatch, or more than 5% missing reads after one logged retry, means stop with no verdict.
