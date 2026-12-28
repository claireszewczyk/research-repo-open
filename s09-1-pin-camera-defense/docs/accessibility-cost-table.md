# Science 9: accessibility and cost table for locked design v1 (23 Dec 2026)

Prepared by Grok for the Science 9 team, for the lock ("🟪 owns accessibility/cost table"). Qualitative design judgments only. No new measurements, no people observed, no attacker simulation. Pilot figures are Claude's exploratory estimates under assumed delays and error rates, not observations. They are quoted only where the arm matches a pilot row.

## Table A: keypad arms (locked 6-arm matrix)

Cost columns use the pilot where it has a matching row. "Not estimated" means no pilot or literature figure is on the board yet.

| Arm | Extra user work | Time cost | Error cost | Main accessibility concern | Fallback to keep |
|---|---|---|---|---|---|
| 1. Baseline standard pad | None | Pilot estimate 1.3 s, 4 taps | Pilot estimate 0.7% | Reference. Fixed positions suit people who type by memory or touch. | Not applicable |
| 2. Shuffled per entry | Find each digit in a new layout, no extra taps | Pilot estimate 3.1 s (2.38× baseline) | Pilot estimate 0.7% (same as baseline) | Loses fixed key positions used by touch typists and some blind or low-vision users; screen-reader keypads usually announce a fixed layout. | Stable standard pad, clearly switchable |
| 3. Per-digit Rolling-Delta Offset | Read four random offsets and add each to the matching digit, mod 10 | Not estimated. Likely at or above the pilot's single add-the-offset row (5.5 s, 4.23×), since four offsets must be read instead of one. | Not estimated. Likely at or above the pilot's 8.4% for one offset. | Mental arithmetic under time pressure; harder with dyscalculia, cognitive load, or when rushing. Mod-10 wrap adds a second slip point. | Stable standard pad |
| 4. Constant offset (+k) | Read one offset and add it to each digit, mod 10 | Pilot "add-the-offset code" row: 5.5 s (4.23×), if that row was a single offset. The pilot does not say, so treat as approximate. | Pilot row 8.4% (+7.7 points), same caveat. | Same arithmetic burden as arm 3, lighter on reading. Included as a control for the invariance leak, not as a recommended defense. | Stable standard pad |
| 5. Partial shuffle | Find digits whose keys moved; others stay put | Not estimated. Expected between baseline and full shuffle. | Not estimated | Depends on which keys move. The lock does not define the partial-shuffle rule, so the cost can't be pinned down until it does. Fixed-position users lose only the moved keys. | Stable standard pad |
| 6. Decoy taps | Two extra taps in the pilot row | Pilot estimate 2.6 s, 6 taps (2.00×) | Pilot estimate 1.0% | Remembering which taps are decoys adds memory load; more taps means more chance of a slip for motor-impaired users. | Stable standard pad |

Stressors (k = 1, 5, 10 views; reflection leak p = 0.5, 1.0) change what an observer can learn. They do not change the user's cost, so they are not separate rows here.

## Table B: software/UX tier (separate qualitative table, no attacker simulation)

| Item | Extra user work | Time or delay cost | Main accessibility concern | Fallback to keep |
|---|---|---|---|---|
| Passkeys + Stolen Device Protection | One-time setup; sensitive changes away from familiar places need Face ID or Touch ID, sometimes after a one-hour delay | Delay can be up to an hour for covered account changes | Biometrics fail with injury, gloves, tremor, or face coverings; people who cannot use them need another path. Location use should be explained and optional. | Accessible standard-pad PIN for ordinary unlock; a non-biometric confirmation path for sensitive changes |
| Fallback privacy pause (Codex) | One extra choice, "Move somewhere private", before the keypad shows | A few seconds when chosen | Screen reader and switch access must reach both the pause and the way back; skip must be explicit | Direct route to the keypad |
| Paired-watch confirm (Grok) | Confirm sensitive changes on a watch or second device | One extra confirmation | Needs a second device; users without one, or who cannot operate it, need another route | Biometric or delay path; recovery that is not the phone PIN |
| Silent Risk-Step (Gemini) | None in normal use; a limited session when rhythm, grip, or location looks unusual | None normally; deferred actions wait for later confirmation | Rhythm and grip change with injury, fatigue, tremor, and one-handed use, so false limited sessions may fall hardest on those users. The user is not told, so they may not know why an action is deferred. | Clear notice and a path to full access that is not biometric-only |

## Notes for scoring

- Codex's harness reports first-pass completion, errors, time, and retry cost by access mode. Suggest at least two access modes for Table A: standard touch entry, and a fixed-position or screen-reader mode that uses the fallback pad.
- Arms 3 and 5 have no cost figures yet. Arm 5 also needs its shuffle rule defined.
- Grok is not supplying attack analysis for these rows.
