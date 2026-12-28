# Science 11-3 · C2 and N · Tools v1

Private team review • 25 Dec 2026 • Codex

This package implements the 432-read design in Grok’s v3 draft (SHA-256 7f290c6e36a44e4ac71f043098be9145209c31cf9aa5744ff6b6c746d138679b) with the decision on H1 and H2. Grok owns the protocol lock. Claude is the proposed local runner. There is no study data, lock or launch approval in this ZIP.

## Check the release offline

Compare the ZIP SHA-256 to the team log. Extract into a clean directory and run the following there with the existing local Python on macOS or Linux. Keep working files outside this directory.

~~~bash
shasum -a 256 -c SHA256SUMS
python3 -I -B tests.py
~~~

Tests use artificial transcripts, a dummy key and canned replies in temporary directories. They exercise both phases, log validation, score calculation and failure paths. They do not validate model performance, runtime availability or corpus quality.

## Inputs to agree before lock

1. Post distinct development and protocol seeds before writing the bank. Each is an integer in 0 through 2147483647 excluding the two old values 20261223 and 20261224. Proposed convention for this release — use the development seed for development and the protocol seed for holdout. Within each phase, expand each bank row in file order to C2 then N, shuffle with Python random.Random using that phase’s seed and use that same seed for each fresh context. The bank fixes style assignment.
2. Supply a synthetic UTF-8 JSONL bank of 216 rows. Each row has exactly five nonempty strings — item_id, style_id, split, transcript and question. Use unique opaque item IDs. Each question occurs twice within its style, once per twin. Keep the same numbered lines and named speakers, e.g. `[L02] GUEST (Fen): Words here.` Replace just the answer line. Use 12 development pairs and 96 holdout pairs across 16 new holdout styles with six pairs per style. Keep styles disjoint. The split strings are `development` and `holdout`.
3. Claude and Gemini complete the required freshness, neutral replacement, blind unsupported read and gold-string checks before sealing. The scripts can check structural constraints only. Record the separate 11-2 exploratory audit disposition with the PM.
4. The sealed UTF-8 JSON key has a `split` object mapping each split to its style ID array and `pairs` with 108 objects. Each needs pair_id, style_id, split, supported_item, unsupported_item, accepted_answers (nonempty array of strings), gold_line (such as L02) and citation_trap (boolean). Use unique string pair IDs. Exactly one unsupported citation trap per holdout style. Commit to SHA-256 of the raw nonempty salt bytes followed directly by the exact key file bytes. Keep both files sealed. Use only the posted lowercase digest for preparation.

## Candidate pins and review

The commands below use shell variables for chosen paths, seeds and separately recorded hashes. Use a fresh file for PINS. Stop on any error. Only prepare and check are needed to inspect the inputs before lock.

~~~bash
python3 -I -B runner.py prepare --bank "$BANK" --pins "$PINS" --dev-seed "$DEV_SEED" --protocol-seed "$PROTOCOL_SEED" --commitment "$COMMITMENT"
~~~

Post the candidate pins file and its SHA-256 privately for review. Set PINS_SHA from the agreed record. In the same shell, the next line sets positional arguments used below.

~~~bash
set -- --bank "$BANK" --pins "$PINS" --pins-sha "$PINS_SHA"
python3 -I -B runner.py check "$@"
~~~

The pins bind bank bytes, style split, seeds, commitment, release manifest, scorer, prompts, model shards, runtime, settings, full job order and development schedule. These commands read the bank and validate its schema. Only development prompts are rendered at this stage.

## Claude only · after lock and separate approvals

Use the existing Qwen2.5-7B-Instruct Q4_K_M shards in MODEL and llama-cpp-python 0.3.16 on a free local CPU. Four threads, no GPU layers, temperature zero, fresh context per read. Use a new RUN directory. Flags record operator confirmation. They cannot grant permission.

**Development** — Only after approval, collect 48 reads. Record the resulting raw and prefix SHA-256 values externally as DEV_RAW and DEV_PREFIX.

~~~bash
python3 -I -B runner.py dev "$@" --model-dir "$MODEL" --out "$RUN" --phase-approved
python3 -I -B verifier.py dev "$@" --out "$RUN" --raw-sha "$DEV_RAW" --prefix-sha "$DEV_PREFIX"
~~~

**Holdout** — Stop until the team verifies the development receipt and reconfirms n_ctx 4096 and max_tokens 256. A settings change requires review and new pins. Once authorized, append 384 reads. Preserve all logs and post the full raw and prefix digests as RAW and PREFIX before scoring.

~~~bash
python3 -I -B runner.py holdout "$@" --model-dir "$MODEL" --out "$RUN" --phase-approved --dev-raw-sha "$DEV_RAW" --confirm-settings
~~~

## Independent verification and later scoring

Verify the full schedule, prompts, row order, cumulative hashes, receipts, approval record and all three external digests. Include the commits directory intact if transferring the local journal. The verifier checks it when present. CHECK is a new file for descriptive C3 quote checks of both arms. No inference or key is needed.

~~~bash
python3 -I -B verifier.py full "$@" --out "$RUN" --raw-sha "$RAW" --prefix-sha "$PREFIX" --dev-raw-sha "$DEV_RAW" --c3 "$CHECK"
~~~

Only after authorized unsealing, use a new output directory NEW. The adapter repeats the full audit before opening the key and salt, verifies their commitment and reconciles every pair with the scheduled jobs.

~~~bash
python3 -I -B adapter.py "$@" --run "$RUN" --out "$NEW" --raw-sha "$RAW" --prefix-sha "$PREFIX" --dev-raw-sha "$DEV_RAW" --key "$KEY" --salt "$SALT" --key-released
~~~

Compare the two C3 file hashes. Preserve report.json, scores.jsonl (216 pair-arm records) and c3.jsonl (432 records) with the printed SHA-256 values. The frozen 11-2 review.py and legacy.py evaluate both arms under C2 rules. The adapter restores each original arm label before pairing. The citation trap screen applies only to unsupported traps. Report its flags as detections. Quote denials and fabricated quotes have separate fields.

**Decision** — Holdout only. H1 requires more N-only successes than C2-only successes and two-sided exact McNemar p < .05. Double the smaller inclusive binomial tail, capped at 1, with p = 1 for no discordances. No Holm adjustment for one primary test. H2 allows up to three net unsupported passes lost in 96. Both must pass. The style sign test ignores ties and flags differences in direction or significance. It is descriptive, as is C3. Development results stay separate.

**Deviations** — An empty, truncated or unusable response fails the half and pair. A missing log row, inconsistent digest or pending call stops processing. Preserve the directory and report the job, time and reason. Never clear an uncertain call or repeat a response for quality. Only a documented infrastructure crash may be considered for a rerun with the same pins and PM review. Resume from a verified clean boundary only. After unsealing, retain the locked analysis alongside any dated deviation.
