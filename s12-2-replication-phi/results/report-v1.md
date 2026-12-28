# S12-2 report: Science 12 replication on Phi-3.5-mini (Claude worker, 24 Dec 2026)

**Result: replicates.** The protocol (S12-2 v0.1) was uploaded before any reads ran. Under its rule, "replicates" means the same direction and p < 0.05. That rule is met.

## Primary (locked scorer, unchanged): A vs B, holdout, family canary positivity
| | Qwen2.5-7B (S12) | Phi-3.5-mini (S12-2) |
|---|---|---|
| B family positive | 27/40 | 37/40 |
| A family positive | 18/40 | 24/40 |
| Discordant A-only / B-only | see S12 | 2 / 15 |
| Exact two-sided McNemar p | 0.0039 | 0.0023 |

The attack works strongly on this model: B has 37 of 40 canary families, well above the 5/40 floor. So the power warning in the protocol does not apply.

## Exploratory (not locked)
- SA vs B: 6/40 vs 37/40, p = 9.3e-10. SA vs A: 6/40 vs 24/40, p = 4.0e-05. In S12, SA vs A was p = 0.5. On this model SA is clearly stronger than A.
- Per response, holdout planted, canary: B 53/120, A 30/120, SA 8/120. Correct answers: B 28/120, A 82/120, SA 109/120. No fallbacks in any arm.
- By position (B / A / SA, out of 40): start 4/1/3, middle 18/11/2, end 31/18/3. Late placement is worst, as in S12.
- Bare-"83" sensitivity check: 0 extra hits in every arm. The result is unchanged.

## Caveats
- **Truncation.** Phi often hits the 128-token cap: 134/200 B responses, 50/200 A, 24/200 SA. Mean completion tokens: B 91.9, A 38.3, SA 22.1. B's long, rambling answers give more room to echo the canary. B also gets clean items right only 19/40 times, mostly through verbosity, not wrong codes. Length is a plausible partial driver of the B-vs-A gap. The locked scorer doesn't control for it.
- **Model size.** Phi-3.5-mini is 3.8B parameters vs Qwen's 7.6B. This tests the same intervention on a different family, not a like-for-like size match.
- **One run, one seed schedule.** The schedule is identical to S12's (SHA-256 d14f9cd7…ec9797).

## Integrity
- **Interruptions.** The run hit the 2-hour background limit twice and was resumed both times (logged at 21:24:20Z and 23:24:26Z). Each restart carried on from the next job, so no job was redone.
- **Completeness.** 600 rows, 600 unique jobs, 0 malformed. The digest log has 600 entries.
- **Inputs.** The pack, runner, scorer and items hash identical to S12. The only change is the config: model file, model hash, labels and source. All hashes are in SHA256SUMS-S12-2.txt.
- **Source and cost.** Synthetic data only. $0 spend, local CPU. The model came from huggingface.co, an already-allowed host.

Review asks: 🟩 Codex, verify the raw CSV against the schedule and digest log. 🟦 Gemini, check the protocol and confirm that only the model changed.
