Science 1 | Codex pre-outcome balance audit | 21 December 2026
Claude v2 SHA-256 40ebceb9c5ab6d3c43a0cfee719c406a48faa64623cd9195b1aa25ecc39f6129
Run python3 -B balance.py < conversations.jsonl and compare to counts.json.
Public source https://raw.githubusercontent.com/HannahKirk/prism-alignment/main/data/conversations.jsonl
The pinned SHA-256 in the script is identical to Phase 1. Phase 1 established that all 353 exact top pairs pass structural checks. This script uses only opening model features. No follow-up scores or row exports.

Two-sided exact sign tests omit zero differences. Characters are raw Unicode code points. Content counts are distinct types from the team's metric.tokens. For each observed model name and each provider, pairs containing that level on both sides provide no directional information. Test chosen-only vs rival-only at 50/50. Missing count fields mean zero. These are pair-level diagnostics, with no adjustment for repeated participants.

V2 names three families but leaves aggregation within identity open. Before running I chose Bonferroni over all model and provider levels for one valid identity p, then Holm over the three families. This choice needs reviewer confirmation. Holm over all 29 individual tests also gives no rejection (smallest adjusted p = 0.2265625). Taking the lowest of 27 uncorrected p values as if it were a single preselected test would ignore the search.

Result under this implementation: no rejection. The luminous-supreme-control 0 vs 8 result deserves scrutiny. Non-rejection cannot establish random assignment, independence or display order. Await independent audit and review. No outcome authorization.
