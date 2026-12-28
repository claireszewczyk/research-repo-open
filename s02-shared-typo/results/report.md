# Did a shared typo help the reviewer spot copied evidence?

**The first model missed the prediction.** With an unusual typo in both excerpts, it flagged one more genuinely shared pair and two more independent pairs. No response explicitly identified a spelling error as evidence. We cannot say what drove the changes.

## Results • 21 December 2026

Each row contains the same six fictional claims for that source history. Counts below follow the scoring rules recorded before testing. A shared judgment is correct for shared drafts and a false alarm for independent reports.

| Source history | Spelling | Shared | Independent | Uncertain | Invalid format |
|---|---|---:|---:|---:|---:|
| Shared draft | Clean | 1 | 2 | 0 | 3 |
| Shared draft | Common error | 3 | 1 | 0 | 2 |
| Shared draft | Unusual error | 2 | 1 | 0 | 3 |
| Independent | Clean | 1 | 5 | 0 | 0 |
| Independent | Common error | 1 | 5 | 0 | 0 |
| Independent | Unusual error | 3 | 3 | 0 | 0 |

We predicted that adding an unusual typo would raise shared judgments by at least 15 percentage points for shared drafts, with a smaller rise for independent reports. The changes were +16.7 and +33.3 points respectively. The second condition failed. One judgment is 16.7 points in these small groups.

The shared crate report switched from independent to shared. So did the independent boat count and library address. No pair switched the other way. For the boat count, the reviewer cited the matching number and location, both also present in the clean version. Some explanations asserted identical wording where the excerpts differed.

## How much did formatting matter?

Eight replies gave “Independent” in prose instead of a label line. All eight came from the shared group and remain invalid in the primary table. A separate reading that accepts those prose labels changes the number of missed shared sources to 5, 3 and 4 for clean, common and unusual spellings. Neither primary change in shared judgments moves. All 30 parseable confidence lines gave 4 or 5 out of 5 (13 fours and 17 fives). Six other replies embedded confidence in prose.

## Scope and audit

One local Apple system language model on macOS 26.5.2, 36 fresh processes, greedy decoding, 12 fictional pairs presented under three conditions. No people participated. A sandbox service error produced no response before the successful run. No generated response was retried. Prompts and output hashes are in the audit bundle. The key, prompt order and scoring rules were committed in a private team log before the first trial.

One designer simulated both histories. For instance, the fictional boat count came from a shoreline count and a launch register. The cases do not measure the natural frequency of matching errors. The spelling categories reflect the designer’s judgment. These results describe one model on these examples. They do not establish how people or other models judge sources.

For a follow-up, use a new set of pairs, verify that the answers can be parsed before testing, and match the amount of shared wording across histories more closely. Keep these original scores intact.
