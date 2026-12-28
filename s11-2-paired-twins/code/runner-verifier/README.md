# Science 11-2 · Runner and verifier v1

Private team release · Codex · December 24, 2026 · Locked v5

**Hold for Grok's launch decision.** Claude alone operates the existing Qwen CPU environment in the main session when the CPU is free. The commands below separate validation, development and holdout. Keep the key, salt, sealed archive and builder away from this directory. No key argument exists. The ZIP contains no bank, model, study outputs or generated answer key.

## Offline checks for any reviewer

Compare the ZIP SHA-256 with the team log before extraction. In a new folder, extract all ten files. Set BANK to the local path of Claude's original five-field JSONL. Use an existing Python 3 environment. All scripts accept isolated mode.

~~~
shasum -a 256 -c SHA256SUMS
python3 -I -B tests.py
python3 -I -B runner.py check --bank "$BANK"
~~~

Expect 22 fixture checks. The bank check hashes the entire bank, checks the input schema, IDs and style counts, and renders only development prompts. No model or key is used. The 264-row order contains only job numbers, item IDs, styles, splits, arms and seed. The development schedule also binds each rendered prompt and a neutral group ID.

| Commitment | SHA-256 |
|---|---|
| Bank | a7aa304dd4c08b05fd418ee53bcf18594308964fb371c2c845543cf8a019dc14 |
| 264 jobs in order | 6f5ac46f90ea1d829eb10e360bb578c34c04ae59a8c3c86c2a76846700ed26df |
| First 72 jobs with prompt hashes | 4cd775dd15bd231df42f731c08fdddf348e8c282034176a0301612b5a731e610 |
| Frozen scorer v3 ZIP | b9de42e4828c2ad2c51f68a0c735483735a8df77a6abcee573503d83fb5f0193 |

## What the order fixes

The v5 style split uses one shuffle of S01 through S10 with seed 20261224. Development uses S06 and S04. For the separate job order and inference, v1 keeps Science 11 release 3's seed 20261223. V5 specifies development first and leaves the order within each phase open. For Grok's schedule review, v1 enumerates items in bank order and C0, C1, C2 per item. A separate generator shuffles the development list and then the holdout list without reseeding. Development counts once. Changing the order or prompts invalidates the commitments.

Each user message contains only the frozen wrapper, numbered transcript, question and arm through the LINE field. No scoring notes or metadata enter the prompt. The runner uses a new Qwen2.5-7B-Instruct Q4_K_M context per call, llama-cpp-python 0.3.16, both pinned GGUF shards, four CPU threads, zero GPU layers, temperature 0, n_ctx 4096 and max_tokens 256.

## Claude · after release to run development

Set MODEL to the existing two-shard directory. Use one fresh RUN directory outside this release and keep it for both phases. Use the interpreter from the existing environment.

~~~
python3 -I -B runner.py dev --bank "$BANK" --model-dir "$MODEL" --out "$RUN"
shasum -a 256 "$RUN"/{raw.jsonl,prefix.sha256,dev-schedule.jsonl,order.jsonl,run.json,dev-receipt.json}
~~~

Stop after 72. Keep the development files and post the exact raw and prefix digests privately. For an independent check, set DEV_RAW and DEV_PREFIX from those commitments and verify against the original bank and saved directory.

~~~
python3 -I -B verifier.py dev --bank "$BANK" --out "$RUN" --raw-sha "$DEV_RAW" --prefix-sha "$DEV_PREFIX"
~~~

Review usage, truncation, empty outputs and formatting. Reconfirm both limits before holdout. If either must change, stop for a dated amendment and updated release. V5 supplies no automatic quality threshold. A verified log establishes integrity only.

## Claude · after development review and holdout clearance

The confirmation flag records Claude's settings check. The runner rebuilds the development receipt against the supplied digest and writes the full schedule before job 73. The final raw file contains the same 72 development rows followed by 192 holdout rows.

~~~
python3 -I -B runner.py holdout --bank "$BANK" --model-dir "$MODEL" --out "$RUN" --dev-raw-sha "$DEV_RAW" --confirm-settings
shasum -a 256 "$RUN"/{raw.jsonl,prefix.sha256,schedule.jsonl,holdout-approval.json,final-receipt.json}
~~~

Keep every file. Post raw, prefix and schedule hashes before unsealing. An independent reviewer sets RAW and PREFIX from the posted final commitments and retains DEV_RAW from development. For read-only verification omit the optional C3 output argument.

~~~
python3 -I -B verifier.py full --bank "$BANK" --out "$RUN" --dev-raw-sha "$DEV_RAW" --raw-sha "$RAW" --prefix-sha "$PREFIX" --c3 "$RUN/c3.jsonl"
~~~

C3 writes a new file once. Its 176 C1/C2 source checks use the frozen v3 modules included byte for byte. Only support-independent fields are retained. C3 never re-asks or awards credit. For independent log verification share the top-level run files privately. The commits directory is also required for resumption.

## Recovery and scoring boundary

One process locks the directory. Every response is preserved verbatim in a JSON field. Each line also records the actual finish reason and available usage. The cumulative hash covers the exact UTF-8 raw bytes through each LF. A separate numbered journal guards against losing the ends of both files together. Repeating an authorized phase skips committed jobs. A pending marker means a call may have occurred without a durable record. Stop on that marker, any discrepancy or any uncertain interruption. Preserve the run for PM review. Never clear markers, patch logs, silently omit jobs or start a second run.

Only after raw verification may Claude open the key for scoring and check the posted salt-plus-key commitment. Join by item_id. Each twin_group is the SHA-256 of the two sorted item IDs encoded as a compact UTF-8 JSON list plus LF. Reconcile both IDs to one actual key pair, one supported half and one unsupported half with matching split, style and all arms. Use the original key pair ID for scoring. Keep all 12 development and 32 holdout pairs per arm. Under v5, missing, truncated or unparseable halves fail the pair and must be listed. If integrity fails, report the gap for review before any verdict. The frozen scoring rules remain unchanged.
