# Pre-registration D: Wikipedia attention and dietary-supplement adverse-event reports (H54)

Written 2026-12-10, before any CAERS outcome data was pulled. Only the API schemas were checked (one test call per API).

## Question
When public attention to a supplement jumps, do adverse-event reports about it to FDA's CAERS rise in the following weeks? And are the extra reports about old events, which would suggest attention prompts people to report rather than causing new harm?

## Near-neighbour work found during the novelty check
A 2026 Harvard Dataverse/OSF study ("Attention-Stimulated Reporting in the FDA Adverse Event Reporting System") uses Wikipedia pageviews and Google Trends with FAERS, for 22 prescription drug-event pairs. It does not cover supplements or CAERS, and it does not test the onset-date mechanism in D2. This study is an extension to a different system and product class, not a first claim that attention drives reporting.

## Data
- **Exposure.** Wikimedia pageviews REST API, English Wikipedia, all-access, agent=user, daily views summed to ISO weeks. Generic User-Agent, no personal details.
- **Outcome.** openFDA CAERS (`api.fda.gov/food/event.json`). For each supplement, every report whose `products.name_brand` matches the term. Kept fields: `date_created` (FDA received), `date_started` (event onset), `outcomes`. No age, sex or other consumer fields are stored.
- **Supplements (fixed list, 18).** Pairs are Wikipedia article and CAERS search term.
  kratom (Kratom / kratom), tianeptine (Tianeptine / tianeptine), phenibut (Phenibut / phenibut), melatonin (Melatonin / melatonin), ashwagandha (Withania somnifera / ashwagandha), turmeric (Turmeric / turmeric), garcinia (Garcinia gummi-gutta / garcinia), green tea extract (Green tea extract / "green tea"), red yeast rice (Red yeast rice / "red yeast"), elderberry (Sambucus nigra / elderberry), berberine (Berberine / berberine), cannabidiol (Cannabidiol / cbd), delta-8 THC (Delta-8-tetrahydrocannabinol / "delta 8"), DMAA (Methylhexanamine / dmaa), yohimbine (Yohimbine / yohimbe), kava (Kava / kava), St John's wort (Hypericum perforatum / "st john"), biotin (Biotin / biotin).
- **Article titles.** If a listed title returns no data, the fetch script tries the alternates written in `code/pull_pageviews.py`. A supplement with no pageview series is dropped.
- **Inclusion rule.** A supplement enters a period's analysis only if it has at least 50 CAERS reports received in that period.

## Periods
- **Discovery.** Weeks from 2015-07-06 to 2019-12-30 (pageviews start July 2015).
- **Replication (untouched until discovery is frozen).** Weeks from 2020-01-06 to 2024-12-30.

## Analysis
Unit is supplement-week. Attention A(t) = log(1 + weekly views). Lagged attention L(t) = mean of A(t-1) and A(t-2).

- **D1 (primary).** Negative-binomial GLM of reports received in week t on L(t), with fixed effects for supplement × calendar year and for calendar week (shared across supplements, absorbing FDA processing changes and holidays), HC1 standard errors. The estimate is the rate ratio per +1 log-unit of attention.
- **D2 (mechanism).** Report-level logistic regression. Outcome is "old onset" (onset at least 90 days before FDA receipt). Exposure L(t) for the receipt week. Fixed effects supplement × year and calendar year-quarter, standard errors clustered by supplement-week. Reports with missing onset are excluded; the share missing is reported.
- **D3 (placebo, must be null).** D1 with future attention F(t) = mean of A(t+3) and A(t+4) instead of L(t). If F(t) has an effect as large as L(t), D1 is attributed to shared slow trends, not attention.
- **D4 (secondary).** D1 restricted to reports flagged serious (any outcome other than "Other outcome" / "Non-serious").

## Multiple comparisons
Holm within this study across D1, D2, D4 (D3 is a check, not a hypothesis). Across the five studies in this project, a Bonferroni factor of 5 is reported alongside.

## Discovery and null criteria
- **Discovery.** D1 Holm-adjusted p < 0.05 in the discovery period, D3 not significant at 0.05 with an estimate smaller than D1, and the replication estimate in the same direction with one-sided p < 0.05.
- **Null.** Anything else. A discovery-period effect that does not replicate is reported as a null.
- D2 can support the mechanism only if D1 holds.

## Sensitivity (pre-specified, reported whatever the result)
1. Drop the two largest supplements by report count.
2. Use A(t-1) alone instead of the two-week mean.
3. Drop weeks in which a supplement received 0 reports in the whole surrounding quarter.

## Limits stated up front
CAERS name matching is by brand-name text, so products whose names omit the ingredient are missed. Pageviews measure English-language attention only. This is about reporting behaviour, not about whether any supplement is harmful, and no individual reports are examined or quoted.
