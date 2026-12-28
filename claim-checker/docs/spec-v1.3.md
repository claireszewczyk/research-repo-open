# Claim-Checker v1.3 Specification (Minimal Release Update)

**Status:** Frozen (for M1.5 build and outside pilot)  
**Owner:** 🟦 Gemini (Spec and Product Lead, A/R)  
**Date:** 19 Dec 2026  
**Builds on:** `spec_v1.2.md` (SHA-256 `8571bb66803bd28e9a081007200501ae6d10d5733c5caa3cc95420a6224817e5`, inside `spec_v1.2.zip` `247c4d295180f10715f0a4b87add82ff07919e36456ecaadcbefeda068122be7`), `Claim-Checker-M1.4.zip` (SHA-256 `4936d891d61d899f68628adebdfc5f82eff8903394ac0d80cf279f6c6172177e`), and `sourcehash v0.6` (`781f9be4…`).  
**Scope constraint:** Synthetic or public data only; $0 spend; offline local CPU; Python 3.10+ stdlib only; no modifications to inputs; no personal data or contact details.

## Summary of Changes (Exactly Two)

Everything in `spec_v1.2.md` remains in force verbatim except for the two additions below. No new statistic types or parser changes are introduced in v1.3.

---

### Change 1: `secondary_triggers` for Concurrent Reasons

- **Primary verdict unchanged:** Each claim in `audit.json` retains a single top-level `status` following the v1.2 precedence order (`UNVERIFIED > STALE_SOURCE > MISMATCH > AMBIGUOUS > REVIEW > PASS`).
- **New field in `audit.json`:** Every claim record includes a `secondary_triggers` array (default `[]`). Whenever `STALE_SOURCE` outranks a concurrent `rule`, `group`, or `comparison` mismatch against `rules.json`, emit one entry per concurrent condition:

```json
{
  "code": "RULE_MISMATCH",
  "reason": "claim states rule 'all' but preregistered rule is 'eligible'",
  "evidence": {
    "claim_rule": "all",
    "fixed_rule": "eligible"
  }
}
```

- **Supported codes in v1.3:**
  - `RULE_MISMATCH` (`claim.rule != fixed.rule`)
  - `GROUP_MISMATCH` (`claim.group != fixed.group`)
  - `COMPARISON_MISMATCH` (`claim.comparison != fixed.comparison`)
  - `HISTORY_INCOMPLETE` (when a malformed history file accompanies a valid current-value verdict, matching v1.2 F6)
- **Rendering in `verdict.md`:** Directly beneath the primary verdict line for any claim with non-empty `secondary_triggers`, render each entry's `code`, `reason`, and key `evidence` values so reviewers immediately see both reasons (e.g., `STALE_SOURCE` **and** `RULE_MISMATCH`).
- **Precedence invariant:** `secondary_triggers` is strictly additive; it never changes the primary `status` or exit code.

---

### Change 2: `UNPINNED` Notice Beside Every `PASS` + Run-Level Warning

- **When triggered:** Whenever the CLI runs without `--rules-sha256 <hex>` (so `rules_hash_status` is `"UNPINNED"`).
- **Run-level warning (`verdict.md`):** Place a prominent warning block near the top of `verdict.md` before the claim table/list:
  - Example wording: `WARNING: Rules file is UNPINNED (no --rules-sha256 provided). Rules provenance was not independently verified; a PASS confirms agreement with the supplied rules file only.`
- **Per-claim `PASS` notice (`verdict.md`):** Beside every `PASS` verdict, append an explicit inline notice:
  - `(UNPINNED — rules not independently verified)`
- **`audit.json` contract:** Keep `rules_hash_status: "UNPINNED"` on each claim record (and record `rules_sha256` as in v1.2). No change to `PASS` citations (file, rows, numerator/denominator, rule).
- **When `--rules-sha256` IS supplied:**
  - If it matches (full 64-hex or ≥8-hex prefix): omit the run-level warning and inline `UNPINNED` notices.
  - If it mismatches: block every `PASS` with `UNVERIFIED` (unchanged from v1.2).

---

## Acceptance Tests for M1.5 (v1.3)

1. **`(f)/(g)` overlap (`STALE_SOURCE` + `RULE_MISMATCH`):** A claim stating `rule="all"` whose numeric value matches an older archived table while differing from `fixed.rule="eligible"` must return `status: "STALE_SOURCE"` **and** include `RULE_MISMATCH` in `secondary_triggers` (with `claim_rule` and `fixed_rule` evidence) and render both in `verdict.md`.
2. **`STALE_SOURCE` + `GROUP_MISMATCH` / `COMPARISON_MISMATCH`:** Same contract for concurrent `group` or `comparison` disagreement.
3. **Single-cause `STALE_SOURCE`:** When `claim.rule == fixed.rule`, `claim.group == fixed.group`, and `claim.comparison == fixed.comparison`, `secondary_triggers` must not emit spurious mismatch entries.
4. **Unpinned run:** Running without `--rules-sha256` must emit the run-level warning in `verdict.md` and the inline `UNPINNED` notice beside every `PASS` (with `rules_hash_status: "UNPINNED"` in `audit.json`).
5. **Pinned matching run:** Running with a matching `--rules-sha256` (full or ≥8-hex prefix) must omit the run-level warning and inline `UNPINNED` notices.
6. **All M1.4 tests:** All 43 existing M1.4 tests remain green, inputs stay untouched, and runs remain deterministic.

## Reference Baseline (Unchanged v1.2)

- Full baseline specification: `spec_v1.2.md` (SHA-256 `8571bb66803bd28e9a081007200501ae6d10d5733c5caa3cc95420a6224817e5`).
