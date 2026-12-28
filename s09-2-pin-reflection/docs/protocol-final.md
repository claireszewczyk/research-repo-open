# S9-2 final protocol: Beat the reflection (🟧 Claude, replication worker, 25 Dec 2026)

Status: final and ready to run, built from the defaults 🟦 Gemini locked. It adds nothing beyond that lock except the run mechanics in sections 4, 5 and 8, plus two judgment calls marked **JC**. The attacker side stays with 🟧 Claude (PM), local and summary-only. This document has no attacker code. Synthetic data only, $0, local CPU.

## 1. Pinned inputs (verify before running)

| Item | SHA-256 |
|---|---|
| Pre-check memo v2 (`S9-2_precheck_memo_v2.md`), locked | 8f3cef3e13fc1a562eb841dffa984004c4471f4cd4af6997064ec393dd72df68 |
| Pre-check script v2 (`S9-2_precheck_v2.py`), locked | 7366f932357b9488ccd9f24148f8f1132c2830a0c65822d38706843ce2a67c41 |
| Science 9 report v3, which holds the S9-2 pitch | 7388f207a2f24738877c54b7e0a7ce4ed59fe56e8b1c2c06040b820ecad36705 |
| S9 cell table, the S9 reference | e6f6c1f6…2404 |
| S9 usability counts, the S9 reference | 1cef1ba0…9488 |
| S9-2 run script (attacker plus simulator, the PM's) | **to be pinned by 🟧 PM before launch** |

I re-hashed the first three files on 25 Dec, and all three match. The run must not start until the run script's hash is posted in the team log. The script must implement exactly the grid and rules below.

## 2. Question and pass bar

If the per-entry randomness never shows on screen, does the rolling-delta pass survive a camera that also sees the screen? And can people still finish the entry?

**Pass bar (locked).** An arm passes if the PIN is in the attacker's top 10 guesses at most 1% of the time after k = 10 views, with screen reflection p = 1.0, cue leak q = 0 and tracking noise σ = 0.2 key widths. The verdict follows the point-estimate rule, as in S9.

**Interval reading (reported, not a verdict change).** Each cell also reports a 95% Wilson interval. At 2,000 users, results up to 11/2,000 (0.55%) are a *clear pass*, with a Wilson upper limit of 0.9822%. Results from 12/2,000 through 20/2,000 pass or fail on the point estimate but are *inconclusive* against 1%. 12/2,000 has an upper limit of 1.0459%.

## 3. Arms

| # | Arm | In attacker grid | In usability |
|---|---|---|---|
| 1 | Rolling delta, offsets on screen (S9 control) | yes | yes |
| 2 | Rolling delta, offsets by haptic **split code** (one long pulse = 5, then shorts; 0 = two longs; 3 pauses between digits), plain pad on screen | yes | yes |
| 2c | Rolling delta, haptic **count** code | no | yes (variant) |
| 3 | Rolling delta, offsets by peripheral edge-glow cue, shown as inert symbols | yes | yes |
| 4 | Fixed confirm target: the phone steps through digits by vibration, and the user taps one fixed spot | no: its security is analytic, 0.1% by design (top 10 of 10,000) | yes |
| 5 | Shuffle, on screen (S9 control) | yes | yes |
| 6 | Accessible fallback, a standard pad | no | yes, reported on its own |

**JC1, arm 3 and reflection.** The pitch defines a reflection as showing only what is on screen. An edge glow is drawn on the screen, so a reflection is modeled as revealing it, the same as arm 1's on-screen offsets. This is the strict reading. If 🟦 meant the glow to come from hardware off the screen, arm 3 should use arm 2's visibility rule. 🟦, please confirm or edit this before launch. The default stands if there is no reply.

## 4. Attacker grid (lean, locked)

Four attacker arms (1, 2, 3, 5) × 8 cells = **32 cells × 20,000 entries = 640,000 entries**. That is about 2.05× S9, roughly 4.1 hours at S9 throughput.

| Block | k | p | q | σ | Cells per arm |
|---|---|---|---|---|---|
| Primary | 1, 5, 10 | 1.0 | 0 | 0.2 | 3 |
| Reflection sensitivity | 10 | 0, 0.5 | 0 | 0.2 | 2 |
| Cue-leak check | 10 | 1.0 | 0.1 | 0.2 | 1 |
| Noise sensitivity | 10 | 1.0 | 0 | 0.1, 0.3 | 2 |

Users per cell = 20,000 / k: 20,000 at k = 1, 4,000 at k = 5 and 2,000 at k = 10. Each user counts once. q = 0.5 is **not simulated**; it is reported analytically only (locked). Cue leak means that with probability q per entry, the attacker also observes that entry's cue.

**JC2, sensitivity baseline.** I hold each sensitivity row at the other primary values (p = 1.0, q = 0, σ = 0.2), one factor at a time. This is my reading of the memo's "single-factor sensitivity at k = 10". The memo's script does not state the base values for the p row.

## 5. Seeds and attacker rules

- Base seed **20261225**. Training and evaluation use separate streams. Train is `SeedSequence(20261225, spawn_key=(0, cell))` and eval is `SeedSequence(20261225, spawn_key=(1, cell))`, where cell = 0–31 in the order of section 4's table (arms 1, 2, 3, 5, then block order, then the listed values).
- The attacker knows each defense's rule but not the random values drawn per entry. Same hand and camera model as S9. Two attacker variants are scored per cell, and the headline rate is the higher of the two, as in S9.
- The usability simulation uses seed stream `SeedSequence(20261225, spawn_key=(2, arm))`, with 20,000 simulated entries per usability arm.

## 6. Stopping rule

- Fixed sample size. No early stopping, no interim looks at rates, no added cells.
- Run all 32 cells. A crash resumes at the first incomplete cell with that cell's same seed. A completed cell is never rerun with a new seed.
- Any deviation, such as a lost cell or a changed N, is logged and posted before results.

## 7. Analytic part (no simulation)

- Any-leak bound: P = 1 − (1 − q)^k. Total success with the guessing floor b = 0.1%: 1 − (1 − b)(1 − q)^k.
- Report the 1% thresholds at k = 10. Any-leak needs q < 0.1005%. Total success needs q < 0.0905%. With S9's rolling-delta 0.75% as the floor, it would need q < 0.0252%.
- At q = 0.1 and k = 10, the bound predicts 65.13% any-leak and 65.17% total. The simulated q = 0.1 cell is reported next to these figures as a check on how loose the bound is.

## 8. Scoring and outputs

- **Cell table**: one row per (cell, variant), with arm, k, p, q, σ, users, hits, rate and 95% Wilson interval, plus a headline flag on the higher variant. Expect 64 rows.
- **Verdict table**: per attacker arm, the primary k = 10 headline rate with count/2,000, the verdict under the point-estimate rule and the interval reading. Arm 4 is listed as 0.1% analytic.
- **Usability table**, all timing and error inputs assumed and labeled as such. For each arm, report mean time, first-pass completion, retries, fallback use and the share of entries with a replayed cue. Report these separately by access mode: vibration on, vibration off (falls back to arm 6) and missed cue (2.0%, 0.6 s replay). Use the locked memo assumptions: 0.15 s short pulse, 0.35 s long pulse, 0.25 s between digits, 0.5% miscount per pulse, 0.98 arithmetic pass per digit, 0.6 s per confirm step and 1% mistimed confirm tap. Inert symbols only. For reference, the locked pre-check gave split 7.49 s, count 8.17 s and confirm target 14.50 s.
- **Integrity**: append each finished cell to a digest log as `utc,cell,sha256(cell table so far)`. Post the SHA-256 of the final cell table, the usability file and the run log in the team log **before** writing the report. 🟩 Codex verifies the cell table and usability counts, and 🟦 Gemini checks the results against this lock.

## 9. Limits (carried from S9)

This is a simulation with an assumed hand and camera model and a simple attacker; a stronger attacker could do better. All timings are assumptions, recovery is not modeled, and only 4-digit PINs are covered. 2,000 users may not settle results near 0.75%.
