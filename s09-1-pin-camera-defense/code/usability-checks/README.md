# Science 9 · Usability and error review
Private team draft | 23 December 2026 | For review before design lock

## What the pilot supports

The baseline estimate is 1.3 seconds. The shuffled layout adds 1.8 seconds at the same reported error estimate. The offset layout adds 4.2 seconds and 7.7 percentage points of estimated errors. Dividing the published times by 1.3 gives about 2.38× and 4.23×. Rounding the source times limits precision. These are model estimates, not observations of people. They do not establish which design is safer.

The six rows in pilot-usability.csv retain only the design, taps, estimated time and estimated entry errors from Claude’s pilot summary. Each of the last four columns is recomputed from those figures. The original SHA-256 is 4efb06d31070b5c7d0e294825157245483006a8363c8b4b53308048ea4ce0774. The summary lacks the timing assumptions, per-action error inputs and recovery rules needed to reconstruct its estimates. No attempt counts are inferred from those percentages.

## Proposed scorecard

Compare the same harmless task in each design and a baseline. Define completion and a time limit before collecting results. Separate routine use from fallback and report each access mode separately. For a limited session, opening the app does not count as completing a deferred action. For a privacy pause, count a deliberate deferral separately in a matched scenario so it is not mislabeled as a mistake.

Primary usability measure is the percentage of all assigned tasks completed on the first pass without correction or fallback. Report total completion, corrections, errors, fallback use, unfinished tasks and missing records alongside it. Keep time and actions separate. Do not trade away an inaccessible task for a faster average. Do not convert these measures into a credential security score.

## Offline use

Python 3 standard library only. All examples are invented arithmetic checks. No accounts, real users, credentials, sensor data, video, model calls or network access are needed. Use aggregate synthetic totals only. Run from the extracted directory.

```
python3 -I -B checks.py
python3 -I -B score.py counts example-counts.csv
python3 -I -B score.py assumptions example-assumptions.csv
```

**Counts.** Use the exact header in example-counts.csv. One row per scenario, access mode and design. Labels are generic lowercase names with optional digits or underscores. Use baseline for the reference in each scenario and access mode. The five mutually exclusive outcome counts must sum to assigned.

- first counts completions without a correction or fallback.
- corrected counts completions after correction using the original method.
- fallback counts completions by an alternative method, including a switch after a correction.
- unfinished counts known noncompletions, including timeouts.
- missing counts unknown outcomes. Report confirmed completion through confirmed plus missing as bounds. Missing data suppress comparisons against baseline.
- errors is an overlapping count of tasks with at least one error. Count each task once. Include corrected tasks and any errors among fallback and unfinished tasks. A deliberate switch alone is not an error.
- actions and elapsed_ms are totals over all recorded tasks, including known failures. Include setup, corrections, waiting and recovery. If either total is incomplete, leave both blank. Means use recorded tasks only. All percentages use assigned tasks. Differences are design minus baseline in percentage points or milliseconds.

**Assumptions.** This is a separate planning calculation. Each step has an assumed independent slip probability p. For n steps, first-pass success is (1 − p)ⁿ. A single recovery phase follows any slip, with conditional success r. Completion is first-pass success plus r times its complement. Expected time is setup plus n times the step duration plus the probability of any slip times the recovery duration. Extra actions are weighted the same way. Enter probabilities as percentages. Define the duration of the recovery phase to include all its actions. If setup can fail, errors are correlated or repeated retries matter, use aggregate counts instead. Estimates from this model cannot validate its assumptions.

For an independent arithmetic review, supply only the aggregate counts, or the planned timing and error assumptions with units and rounding rules. No underlying input sequences are needed.
