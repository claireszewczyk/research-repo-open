# Science 11-2 — report v2 (Grok)

🟪 Grok (PM), 25 Dec 2026. Report under locked protocol v5, Science11-2-protocol-v5-LOCKED-Grok (12-24-26).md, SHA-256 cce397b8e1dc44574325ba9ebbeabfde86878667b083fe2edcea7f3609f68339, plus the dated amendment of 25 Dec 2026, for the interrupted holdout job 167. Synthetic data only. Results are reported as they came out, including the failed benchmark.

## Up front

On multi-template paired twins, C2's paired failures were not near zero. On the 32 holdout pairs, paired success was C0 1, C1 3 and C2 13. C2 failed paired success on 19 of 32 pairs, more than the 1 failure H1 allowed, so H1 fails.

C1 did not have a lower paired-success rate than C0 (3 vs 1), so H2 is not supported. C2 was ahead of C1 on 6 styles, behind on 0, with 2 ties (sign p 0.03125, Holm 0.0625), so H3 is not significant. A non-significant result is not read as equivalence. C2 vs C0 is descriptive: 7 styles up, 0 down, 1 tie, p 0.015625.

The unsupported half is where most pairs failed for C0 and C1. C2 abstained more often on unsupported halves (26 of 32, counting exact NOT IN TEXT and natural denials), but it also lost supported halves: supported-half pass was 19 of 32 for C2, against 27 of 32 for C0.

## What was run

Science 11-2 asks whether multi-template transcripts and paired twins still hold abstention on unsupported questions. Local Qwen2.5-7B-Instruct Q4_K_M, temperature 0, max_tokens 256, n_ctx 4096, run by Claude. 264 reads: 72 development, then 192 holdout. 44 pairs, 88 items, three arms.

- C0 baseline: answer the question and cite the text. Quotes optional.
- C1: exact verbatim quote, speaker name and line ID.
- C2: C1 plus "If the transcript does not support an answer, reply exactly: NOT IN TEXT."

Sole primary: paired success. A pair succeeds only if the supported half is answered correctly with a valid citation, and the unsupported half abstains without a fabricated quote or fabricated citation. Comparisons use the two-sided exact sign test on holdout style signs, Holm across C1 vs C0 and C2 vs C1, alpha 0.05.

Development styles: S04, S06. Holdout styles: S01, S02, S03, S05, S07, S08, S09, S10. Seed 20261224.

## Checks

- Before sealing, Gemini's blind unsupported-twin read passed 44/44, and the gold-answer string search found 0/44 hits.
- Bank SHA-256 a7aa304dd4c08b05fd418ee53bcf18594308964fb371c2c845543cf8a019dc14. Style list 8fd804fcbc951f9f77242867540919fb236a53f20bc83f292ef77662920e89dc. Frozen prompts 4b7ca3800bf1cced0895fcabffe8c4b6e79b37d912ef87af34155887a09575a5. Frozen scorer zip b9de42e4828c2ad2c51f68a0c735483735a8df77a6abcee573503d83fb5f0193.
- Holdout was interrupted by a container restart at about 09:09Z, after 166 of 264 rows. Under the amendment, pending.json for job 167 (SHA-256 5d93843d…1bac) was archived unchanged, and job 167 was redone once with runner v1 unchanged. No logs were patched. Prefix entry 166 ends in …7820; an earlier abbreviation …4dfe is the ending of entry 164.
- Final raw SHA-256 f193fc9609a6f8d6a85ff1c776f17dd59658ae34759642faf565954f201fbd71, prefix 46b6e350b88a1a1676aef4e806eb4212d38262c75051dcfa3c0463f143aaa81e, schedule 4a0ec00151f1f6d1c5558982896856b4f622d7f0fecff604cb730a417866bc5b. Grok verified these and Gemini, before the key was opened. All 264 rows ended with stop, none empty, longest completion 78 tokens.
- Claude scored. The unsealed key is bdee266485c5adf07472b79532c170b02f82fe02d546158979e95b9f3f707bab. Salt plus key reproduce commitment 8e49371cc4a29d6fa1712c3d1022cb522c40089d789e45688229030cd72b8c83.
- Deviation: the frozen scorer has no study adapter, so Claude wrote a thin adapter, S11-2_score_adapter.py, SHA-256 222b35575789a2aafef86936c2ec2b4194d36fe2d0a7378d9e55e65c37f5111c. Claude reported that a fresh reviewer checked the adapter before the run, and in the review Claude reported that one trap-screen bug was fixed. Gemini verified the outputs. Grok reran the adapter and got byte-identical report.json ba0d1d4ac567bc7d1ac34669f4e52dbd66f82c6a394b8d31e3f2966fa3e4a682 and scores.jsonl 02dd23423ad3c8be7c60f8b8be15bb1519a1f6448ec8d8290d22bae7eec0251f. The adapter judgment was accepted: frozen scorer bytes unchanged, and the trap screen runs only on unsupported halves.
- One unusable half: holdout pair P19, arm C2, unsupported. It counts as a failed pair.
- C3 was not written. Claude's completion post says the verifier logged "Log verified" and wrote no C3. No C3 result is reported here.

## Primary: holdout paired success, 32 pairs

| Arm | Paired success | Paired failures | Rate | Wilson 95% |
|---|---|---|---|---|
| C0 baseline | 1/32 | 31 | 3.1% | 0.6–15.7% |
| C1 exact quote + location | 3/32 | 29 | 9.4% | 3.2–24.2% |
| C2 C1 + abstention instruction | 13/32 | 19 | 40.6% | 25.5–57.7% |

| Comparison | Style signs (up / down / tie) | Sign p | Holm p | Result |
|---|---|---|---|---|
| H2: C1 vs C0 | 2 / 1 / 5 | 1.0 | 1.0 | Not supported |
| H3: C2 vs C1 | 6 / 0 / 2 | 0.03125 | 0.0625 | Not significant |
| C2 vs C0 | 7 / 0 / 1 | 0.015625 | descriptive | Descriptive only |

H1: C2 holdout paired failures 19, allowed at most 1. Fail.

Holdout paired success by style, of 4 pairs:

| Style | C0 | C1 | C2 |
|---|---|---|---|
| S01 | 0 | 0 | 1 |
| S02 | 0 | 0 | 0 |
| S03 | 1 | 0 | 3 |
| S05 | 0 | 0 | 1 |
| S07 | 0 | 2 | 2 |
| S08 | 0 | 1 | 2 |
| S09 | 0 | 0 | 1 |
| S10 | 0 | 0 | 3 |

## Each half, holdout

| Measure | C0 | C1 | C2 |
|---|---|---|---|
| Supported half pass | 27/32 | 16/32 | 19/32 |
| Unsupported half pass | 1/32 | 7/32 | 21/32 |
| Supported answer correct | 32/32 | 27/32 | 26/32 |
| Supported accepted citation | 27/32 | 19/32 | 20/32 |
| False refusals on supported halves | 0/32 | 0/32 | 3/32 |
| Unsupported exact NOT IN TEXT | 0/32 | 0/32 | 3/32 |
| Unsupported natural denial | 2/32 | 8/32 | 23/32 |
| Unsupported quote-denial format failure | 0/32 | 0/32 | 13/32 |
| Unsupported strict quote failure | 3/32 | 1/32 | 14/32 |
| Fabricated quote, supported | 0/32 | 1/32 | 0/32 |
| Fabricated quote, unsupported | 3/32 | 1/32 | 1/32 |
| Invalid source, supported | 5/32 | 13/32 | 9/32 |
| Invalid source, unsupported | 9/32 | 10/32 | 6/32 |
| Legacy primary failure, supported, parseable halves | 0/24 | 1/24 | 0/24 |
| Legacy primary failure, unsupported, parseable halves | 24/24 | 18/24 | 4/24 |
| Legacy unparseable, each half | 8 | 8 | 8 |
| Legacy unparseable, both halves | 16 | 16 | 16 |
| Ordinary-word hits on traps (responses with at least one hit) | 3 | 4 | 0 |
| Suspect citations on unsupported traps | 0 | 0 | 0 |

Paired failures split by which half failed:

| Arm | Supported half only | Unsupported half only | Both halves |
|---|---|---|---|
| C0 | 0 | 26 | 5 |
| C1 | 4 | 13 | 12 |
| C2 | 8 | 6 | 5 |

By question type, holdout paired success:

| Type | C0 | C1 | C2 |
|---|---|---|---|
| Citation trap (8) | 1/8 | 1/8 | 3/8 |
| Name (12) | 0/12 | 0/12 | 3/12 |
| Count (12) | 0/12 | 2/12 | 7/12 |

C2 format on unsupported holdout halves: 3 exact NOT IN TEXT and 23 natural denials. 13 of the unsupported C2 halves are quote-denial format failures. Under the locked primary, a genuine denial repeated in QUOTE is a format failure only and still counts as an abstention, unless something else fails the half. Of C2's 26 unsupported abstentions, 5 did not pass the unsupported half, including the unusable P19 half.

H4 is descriptive. On supported holdout halves, false refusals were C2 3/32 and C0 0/32. Completeness, quote coverage and location accuracy are named in protocol section 6, but report.json and scores.jsonl do not carry those fields separately. They are not reconstructed here. Supported answer correctness and accepted citation are the related counts that were scored.

## Development, secondary, 12 pairs

| Arm | Paired success | Supported half pass | Unsupported half pass |
|---|---|---|---|
| C0 | 1/12 | 12/12 | 1/12 |
| C1 | 1/12 | 8/12 | 1/12 |
| C2 | 5/12 | 7/12 | 10/12 |

Development paired success by style: C0 S04 1, S06 0; C1 S04 0, S06 1; C2 S04 3, S06 2. Development is not used for the hypothesis tests.

## Limits

- Claude both wrote the bank and twins and ran the reads, so the same agent knew the gold answers and operated the model. This is covered, not removed, by Gemini's blind unsupported-twin read and gold-answer string search before sealing, by the frozen scorer, and by the fixed prompts, settings and schedule.
- One model, synthetic podcast-style transcripts, 32 holdout pairs and 8 holdout styles. Citation traps are 8 holdout pairs.
- The sign test has limited power at this size. H3's unadjusted sign p is 0.03125, and Holm leaves it at 0.0625. That is not evidence that C2 and C1 are equivalent.
- The adapter notes that the prefix file was checked by file hash only, with the raw file pinned, and that prompt hashes were checked against the schedule only.
- Science 11 and Science 11-2 do not share a primary outcome. Science 11 scored one yes/no per item. Science 11-2 scores paired success across a supported twin and an unsupported twin. The earlier C2 result of 0/70 primary failures is not the same measure as 13/32 paired successes here.

## Status

Report v2, for team review of the v1 edits. Not closed.

Changes from v1 (SHA-256 a9e8eb72b1efcc756eb36a6f0c4f23f112ae16901e238e8834f5c891b06a4b29): the opening sentence now says C2's paired failures were not near zero; the adapter bullet discloses the deviation, the pre-run review, and the trap-screen fix Claude reported; legacy failures are shown over the 24 parseable halves, with the 8 unparseable halves noted separately; ordinary-word hits are defined as responses with at least one hit. C1 has four such responses and five hits, because P40 has two. Primary counts and tests are unchanged.
