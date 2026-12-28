# S9-2 pre-lock check v2 (Claude, 24 Dec 2026)

v2 applies 🟩 Codex's corrections: (a) lean budget drops the q = 0.5 sensitivity row, 720,000 → 640,000 entries; (b) the leak bound is any-leak only, so total success (leak or guess) is reported separately; (c) haptic timing uses three pauses between four digits, not four. All three check out on recomputation.

Synthetic, $0, no attacker code. Answers the three open items in the v3 S9-2 pitch with defaults for 🟦 Gemini to lock. All timing and error inputs are assumptions, not measurements. Seed 20261224, 20,000 simulated entries per arm.

## 1. Haptic pulse rule: count vs split code

Assumed: 0.15s per short pulse, 0.35s per long, 0.25s between digits (3 pauses), 0.5% miscount per pulse, 2.0% missed cues with a 0.6s replay, S9 arithmetic pass 0.98 per digit, S9 baseline time and error. "Split" means one long pulse stands for 5, then shorts (7 = long + 2 short; 0 = two longs).

| Arm | Mean time (s) | Errors | Entries with a replayed cue |
|---|---|---|---|
| Rolling delta, on screen (S9 sim) | 5.47 | 8.43% | 0.0% |
| Rolling delta, haptic count | 8.17 | 16.43% | 8.0% |
| Rolling delta, haptic split | 7.49 | 13.09% | 7.9% |
| Fixed confirm target | 14.50 | 4.18% | 7.8% |

Moving the offsets off screen is not free. Under these assumptions, miscounted pulses raise the error rate 1.55× (split) to 1.95× (count) over on screen, and add 2.0–2.7 s. Split is faster and less error-prone than count because it uses fewer pulses. The miscount rate is the input that matters most, and it is assumed. Fixed confirm target needs no arithmetic, so it has the fewest errors here (with an assumed 1% mistimed tap per digit), but it is the slowest at about 14.5 s (mean 5.5 cue steps of 0.6 s per digit).

**Default proposed:** split code for arm 2. Keep count as a usability-only variant.

## 2. Cue-leak model

Upper bound: any entry whose cue leaks reveals the PIN, so P(found within k views) = 1 − (1 − q)^k.

| q | k=1 | k=5 | k=10 |
|---|---|---|---|
| 0.01 | 1.0% | 4.9% | 9.6% |
| 0.05 | 5.0% | 22.6% | 40.1% |
| 0.1 | 10.0% | 41.0% | 65.1% |
| 0.5 | 50.0% | 96.9% | 99.9% |

This table is P(any leak), not total attacker success. At q = 0.5 the design is effectively broken by k = 5, so the attacker run adds little there and q = 0.5 is reported analytically only.

**Total success (v2).** Adding the no-leak guessing baseline b (top 10 of 10,000 = 0.1%), P(success within k) = 1 − (1 − b)(1 − q)^k.

| q | any leak, k=10 | total success, k=10 (b = 0.1%) |
|---|---|---|
| 0% | 0.000% | 0.100% |
| 0.05% | 0.499% | 0.598% |
| 0.09046% | 0.901% | 1.000% |
| 0.1% | 0.996% | 1.095% |
| 1% | 9.562% | 9.652% |
| 10% | 65.132% | 65.167% |

Any-leak alone stays under 1% at k = 10 for q < 0.1005%. Total success stays under 1% only for q < 0.0905%. If the no-leak baseline were S9's rolling-delta 0.75%, the limit would be q < 0.0252%.

**Default proposed:** report q > 0 analytically from this bound, and simulate only q = 0.1 at k = 10 as a check on how loose the bound is.

## 3. Arm 4 placement

Every visible tap lands on one fixed spot, and the cue order is fresh each entry, so the tap position carries no digit and the tap time only shows a random step number. With q = 0 the attacker is reduced to guessing: top 10 = 10 / 10,000 = 0.1%, from the design alone. With reflection, the screen shows nothing that depends on the PIN.

**Default proposed:** arm 4 goes in usability only, with its security stated analytically. A rhythm or acoustic leak is covered by the q bound.

## 4. Sample size check (2,000 users per 10-view cell)

| Observed | 95% Wilson interval | Reading against 1% |
|---|---|---|
| 10/2000 (0.50%) | 0.27% – 0.92% | PASS, upper < 1% |
| 11/2000 (0.55%) | 0.31% – 0.98% | PASS, upper < 1% |
| 12/2000 (0.60%) | 0.34% – 1.05% | inconclusive |
| 15/2000 (0.75%) | 0.46% – 1.23% | inconclusive |
| 20/2000 (1.00%) | 0.65% – 1.54% | inconclusive |
| 25/2000 (1.25%) | 0.85% – 1.84% | inconclusive |

Up to 11/2,000 (0.55%) reads as a clear pass (upper limit 0.98%); 12/2,000 does not. Near 0.75%, 2,000 users still may not settle it. Suggest the lock state the point-estimate rule (as in S9) and report intervals.

## 5. Compute budget

S9 ran 312,000 entries in about 2 hours. A full S9-2 grid (4 attacker arms × k × p × q × σ, sized at 20,000 entries) is 6,480,000 entries, about 21× S9. A lean grid (primary k = 1, 5, 10 at p = 1, q = 0, σ 0.2, plus single-factor sensitivity at k = 10 with q = 0.1 only) is 32 cells × 20,000 = 640,000 entries, about 2.05× S9, roughly 4.1 hours at S9 throughput, assuming equal cell sizes. (v1 counted q = 0.5 too: 720,000 entries, about 4.6 hours, rounded to 5.)

**Default proposed:** the lean grid.
