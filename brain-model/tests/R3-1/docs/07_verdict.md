# 07 Verdict: **NULL**

**Idea #1 (frozen human-EEG model beats reef indices at healthy vs degraded): NULL.**
**Idea #2 (restored reefs sit between healthy and degraded): not supported. Restored reefs sit on the healthy side.**

## Why NULL (pre-registered rules)
- The pre-registered NULL rule is "UBM LOCO AUC not above the permutation null (p >= 0.05)". UBM's pooled leave-one-country-out site AUC was 0.650, p = 0.095 against the within-country label-shuffle null.
- P1 fails on both legs. UBM beat HAND by only +0.013 (95% CI -0.19 to +0.22; needed >= +0.05), and p = 0.095 (needed < 0.01).
- P2 fails and K2 fires. Moreton Bay transfer AUC was 0.489 (needed > 0.65).
- The scrambled-weight encoder (PERM) did as well as or better than the real one (0.688 vs 0.650). So whatever separation exists doesn't come from what the model learned about brains.
- UBM features fingerprint sites far better than HAND does (site-ID 0.76 vs 0.56 normalised above chance). That doesn't carry over to health on new countries. K3's 1.5x threshold was not reached (1.36x), so this is reported as a pattern, not a kill.

## What we learned
1. On 31 sites across 5 countries, no feature set separates healthy from degraded reefs reliably when the whole country is held out. UBM 0.65, HAND 0.64, PERM 0.69, all inside the shuffle null's spread (95th percentile 0.68). Per-country results swing from 0.33 to 1.0 on 4-12 sites.
2. Part of the separation that exists tracks the date block: residualising on day-of-year drops every arm to 0.52-0.56.
3. Restored sites score at or above healthy ones in all 3 countries with R sites, on both UBM and HAND, and also when only same-date clips are compared (exploratory). The H-D axis calls restored reefs "healthy". That fits the MARRS team's own published finding, but it's n = 1 R site in Australia and Mexico.
4. Power caveat: with 31 sites and within-country shuffling, the null is wide. A true AUC near 0.7 could not reach p < 0.01. A fairer next test would need many more sites (e.g. all N sites relabelled, or other reef datasets), not more clips per site.

## Recommendation
Close idea #1 for the UBM programme. There's no sign the frozen brain model adds anything beyond indices or a random network on this route, and it doesn't transfer to new gear. Idea #2's "restored = healthy" result is about reef acoustics, not the UBM. It's worth one line in the round summary, not a follow-up run.
