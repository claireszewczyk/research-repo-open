# Results of the five pre-registered studies

**Bottom line.** All five pre-registered primary hypotheses came back null. Studies A to C ran first. D and E were swapped in overnight and ran the same way. None reached discovery, so nothing reached replication as a discovery. Study D came closest (Holm p 0.0502) and its replication was flat. I still ran every replication fit, and they're all reported below. Two pre-registered checks behaved as predicted. They show the data links worked, which makes the nulls informative rather than broken pipelines.

Pre-registrations are in `prereg/`. They were hashed and time-stamped at 01:13 UTC on 2026-12-10, before any outcome analysis ran. The SHA-256 hashes are in `prereg/PREREG_TIMESTAMP.txt`.

## Study A. Power outages and the mix of fatal crashes (H01, H02)

**Data.**
- **Outages.** EAGLE-I county outages, 15-minute snapshots aggregated to county-hour. 2015–2024 were downloaded, aggregated and the raw files deleted.
- **Crashes.** FARS, every fatal crash in the US.
- **Sample sizes.** Discovery 2015–2018 has 119,978 crashes in covered state-years. Replication 2019–2023 has 175,021.
- **Exposed crashes.** A crash counts as exposed when at least 10% of its county's customers were without power in that hour. That applied to 190 crashes in discovery and 396 in replication.

| Test | Discovery OR (95% CI) | p (Holm) | Replication OR (95% CI) | p one-sided, same direction |
|---|---|---|---|---|
| A1 crash is at a signalized intersection | 1.23 (0.77–1.96) | 0.77 | 1.00 (0.66–1.49) | 0.51 |
| A2 pedestrian killed, crash in darkness | 1.03 (0.61–1.74) | 0.91 | 0.99 (0.73–1.35) | 0.52 |
| Check M1 signal coded "not functioning" | 27.0 (9.0–80.8) | p < 0.001 | 4.6 (1.4–14.7) | 0.005 |
| Check M2 dark coded "not lighted" (urban) | 1.26 (0.63–2.52) | 0.51 | 1.38 (0.82–2.32) | 0.11 |

**Verdict.** Null, in both periods.
- **Sensitivity analyses agree.** The 5% outage threshold, dose bands, dropping snow and ice, and the time-stratified case-crossover all leave it unchanged. The replication case-crossover gave RR 1.10 for A1 (p = 0.67) and 1.06 for A2 (p = 0.73).
- **The link is valid.** The signal check confirms it. Crashes in outage hours were far more likely to be coded as happening at a dead traffic signal, in both periods.
- **Power is limited.** Severe county-level outages overlap only about 0.2% of fatal crashes, so the confidence intervals still allow effects of about 1.5×.

## Study B. Geomagnetic storms and aircraft bird strikes (H03)

**Data.**
- **Strikes.** FAA Wildlife Strike Database, de-identified export of 362,700 reports, mammals and reptiles removed.
- **Space weather.** GFZ Kp index.
- **Storm night.** A night is a storm night when Kp reached 5 or more between 21 UTC and 12 UTC the next morning.

| Test | Discovery 1990–2007, RR (95% CI) | p (Holm) | Replication 2008–2025, RR (95% CI) | p one-sided, same direction |
|---|---|---|---|---|
| B1 night strikes in migration months (primary) | 0.98 (0.92–1.05) | 1.00 | 1.00 (0.94–1.06) | 0.51 |
| B2 all bird strikes | 0.99 (0.97–1.02) | 1.00 | 1.00 (0.98–1.02) | 0.53 |
| B3 per +1 Kp | 0.99 (0.97–1.00) | 0.46 | 1.00 (0.98–1.01) | 0.26 |
| Exploratory, northern states | 0.93 (0.83–1.03) | n/a | 0.97 (0.88–1.08) | 0.30 |
| Exploratory, southern states | 1.00 (0.92–1.09) | n/a | 1.02 (0.95–1.09) | 0.30 |

**Verdict.** A tight null that holds in both periods.
- **Scale.** B1 rests on 12,343 strikes over 3,821 days in discovery and 35,180 strikes over 3,852 days in replication.
- **What it rules out.** Effects bigger than about 8% in either direction.
- **The raw comparison is misleading.** With no seasonal control, storm nights look 10% *safer* in 1990–2007 and 21% *riskier* in 2008–2025. Both disappear once week-of-year and year-by-month effects are in the model.
- **Why.** Geomagnetic storms cluster near the equinoxes, which are also peak migration. Anyone comparing raw counts would "find" an effect.
- **The second-source replication (Chicago window collisions) didn't run.** Dryad now blocks automated downloads. It's on the by-hand checklist.

## Study C. Power outages and failure reports for home medical devices (H32)

**Data.**
- **Device reports.** Aggregate daily MAUDE counts by event date, pulled from openFDA. No individual report was downloaded.
- **Power-dependent group.** Ten home device codes covering oxygen concentrators, home ventilators, CPAP, powered wheelchairs, powered beds, feeding pumps, suction units and apnea monitors.
- **Comparison group.** Three non-powered equivalents.
- **Exposure.** EAGLE-I national outage load. A day is "severe" if it falls in that period's top 2%, with lags 0 to 3.

| Test | Discovery 2015–2019 (95% CI) | p (Holm) | Replication 2020–2024 (95% CI) | p one-sided, same direction |
|---|---|---|---|---|
| C1 powered vs non-powered device reports, severe outage days (primary) | 0.96 (0.79–1.18) | 1.00 | 1.23 (0.97–1.56) | 0.96 |
| C2 reports that mention a power outage | 1.04 (0.90–1.20) | 1.00 | 1.00 (0.92–1.09) | 0.50 |
| C3 dose, per log unit of outage load | 1.02 (0.96–1.07) | 1.00 | 1.08 (1.03–1.13) | 1.00 (opposite sign) |

**Verdict.** Null in discovery, so the decision rule says no discovery.
- **The second period looks positive.** C3 has p = 0.0006, and C1 is 1.49 (1.08–2.06) without CPAP. I checked where that came from (exploratory). It's driven by AC-powered hospital bed reports after Hurricanes Ian and Helene, with 169 reports against 7 expected and 111 against 22.
- **Those bed reports aren't about outages.** None of them mention a hurricane, power or a generator. 150 of the 169 came from one manufacturer, filed in batches weeks later.
- **It's a reporting artefact.** The replication-period "signal" is a batch-filing artefact, not outage harm.

**Exploratory observation worth a real study.** Across the ten largest US outage days of 2015–2024, device reports that mention a power outage were only 6% above their pre-event baseline (312 observed, 295 expected). Those ten days include Hurricane Irma (6.1M customers out) and the 2021 Texas freeze (4.1M).
- **What it suggests.** FDA's device-safety system barely registers blackouts, even though electricity-dependent patients are among the most exposed people in them.
- **Why it isn't conclusive.** That's a surveillance gap, not a finding about harm. MAUDE wasn't built to catch "the device worked but had no power."

## Study D. Wikipedia attention and supplement adverse-event reports (H54, added overnight)

Plan in `prereg/PREREG_D_attention_supplement_reports.md`, hashed and uploaded to Drive at 03:18 UTC on 2026-12-10, before any CAERS data was pulled.

- **Data.** Weekly English Wikipedia pageviews for 18 supplements and all CAERS reports whose product name matched each one (3,663 reports, 2015 to 2024). 7 supplements met the 50-report rule in discovery and 9 in replication.

| Test | Discovery Jul 2015–2019 | Replication 2020–2024 |
|---|---|---|
| D1 reports per 2.7-fold rise in attention 1–2 weeks earlier (primary) | 1.48 (1.07–2.04), p 0.017, Holm p 0.050 | 1.02 (0.85–1.23), one-sided p 0.40 |
| D2 odds a report is about an event 90+ days old | 0.96 (0.40–2.30) | 1.85 (0.99–3.46) |
| D3 placebo, attention 3–4 weeks later | 1.18 (0.83–1.68) | 1.00 (0.82–1.22) |
| D4 serious reports | 1.42 (1.01–1.99) | 1.03 (0.85–1.23) |
| Reports in model | 1,375 | 1,939 |

- **Verdict. Null.** The discovery estimate pointed up (48% more reports after an attention spike) but its Holm-adjusted p was 0.0502, just over the pre-registered 0.05 line. The replication estimate was 1.02, flat. Had I relaxed the threshold, this would have been a false lead that the held-back data killed.
- **What it rules out.** In 2020 to 2024, a 2.7-fold jump in Wikipedia attention is followed by at most about 23% more CAERS reports for these supplements (upper bound of the interval).
- **Mechanism test.** D2 was flat in discovery and borderline in replication (p 0.053), which doesn't count because D1 failed.
- **Caveat.** The sample is small. Report volumes per supplement are tens to hundreds a year, so a modest real effect could hide under this.
- **Near neighbour.** A 2026 Dataverse/OSF study tests attention-stimulated reporting for 22 prescription drug-event pairs in FAERS, using Wikipedia pageviews. Study D is an extension to supplements and CAERS, not a first claim.

## Study E. Wildfire smoke and bird strikes at US airports (H08, added overnight)

Plan in `prereg/PREREG_E_smoke_birdstrikes.md`, hashed and uploaded at 03:18 UTC. It replaced H06 (smoke × OSHA injuries), which the novelty search found already published.

- **Data.** NOAA HMS satellite smoke polygons tested against the 100 busiest strike airports every day 2006–2024 (695,400 airport-days, under 1.5% of days missing a smoke file). Locations came from NOAA's station list because the public FAA file has blank coordinates. Sanity check passed. KSFO on 9 Sept 2020, KSEA on 12 Sept 2020 and KJFK/KLGA on 7 June 2023 all register heavy smoke.

| Test | Discovery 2006–2014 | Replication 2015–2024 |
|---|---|---|
| E1 any smoke over airport (primary) | 0.99 (0.96–1.03), p 0.63 | 1.02 (1.00–1.05), p 0.08 |
| E2 medium or heavy smoke | 1.01 (0.92–1.09) (2010–2014) | 1.03 (1.00–1.07) |
| E3 damaging strikes | 0.96 (0.78–1.17) | 1.09 (0.95–1.24) |
| E4 placebo, smoke 14 days later | 1.01 (0.98–1.05) | 1.01 (0.99–1.04) |
| Raw ratio, no fixed effects | 1.61 | 1.73 |
| Smoke airport-days / strikes | 18,157 / 53,941 | 61,442 / 83,789 |

- **Verdict. Null, and tight.** Discovery 0.99, replication 1.02, opposite sides of 1. Smoke over an airport doesn't move strikes by more than about 5% either way.
- **Confound.** As in Study B, the raw comparison shows a large fake effect (61% to 73% more strikes on smoke days), because smoke season and fall migration overlap. Comparing days within the same airport and month removes it.
- **Limit.** There's no daily flight count, and HMS marks smoke anywhere in the air column, not at bird height.

## Deviations from the pre-registrations (all of them)

1. **Study B window wording.** The plan said the 21 UTC to 12 UTC window has "eight" 3-hour slots. It has five, and the defined time window was used.
2. **Study B zero-count fixed-effect groups.** Year-months, weeks and weekdays with zero strikes were dropped. They carry no information in Poisson or negative-binomial fixed-effect models. A Poisson-robust fallback was coded for sparse subsets but never triggered.
3. **Study B north/south split.** It used a fixed list of states whose centroid is at or above 40°N. The plan said "states at or above 40°N" without naming them.
4. **Study A Poisson sensitivity analysis.** The planned county-hour Poisson model was implemented as its exact conditional equivalent, a time-stratified case-crossover.
5. **Study A outage fraction.** It was capped at 1, because a few county-hours report more customers out than the modelled customer count.
6. **Study A coverage restriction.** State-years before 2018 used each state's first available coverage value, as the plan specified.
7. **Study C negative-binomial dispersion.** Estimated by method of moments. The plan didn't specify the estimator.
8. **Study selection.** Study C (H32) replaced H26 after the FTC blocked automated access. This happened before any data from either was analysed.
9. **Late novelty hit for Study A.** A possibly overlapping 2026 SSRN paper surfaced in the novelty log after Study A was chosen. It's flagged and unresolved.
10. **Study D serious-report flag (bug fix).** The first discovery run's code dropped "Other Serious or Important Medical Event" from serious and treated provider visits as non-serious, which didn't match the plan's wording. It was fixed to the plan's definition (any outcome other than "Other Outcome") before replication was run. D1 was unchanged. D4 moved from 1.47 to 1.42 and its Holm p from 0.157 to 0.083.
11. **Study D User-Agent pacing.** Wikimedia rate-limited the generic User-Agent, so the fetch honoured Retry-After and slowed to about one article a minute. No data was changed.
12. **Study D supplements.** St John's wort matched 0 CAERS reports with the "st john" term. It, phenibut, tianeptine, yohimbine, kava, DMAA, garcinia and berberine failed the 50-report rule in one or both periods. This followed the pre-registered rule.
13. **Study E model fitting.** The airport × year-month dummy GLM needed 18 GB of memory, so it was fitted by the exact conditional Poisson likelihood. A simulated check matched the dummy fit to every printed digit for estimates and to four digits for standard errors.
14. **Study E sensitivity 3.** Negative binomial with 8,800 fixed effects was not feasible on a laptop. It was replaced with the conditional Poisson clustered by airport, which also guards against overdispersion and serial correlation.
15. **Study E airport locations.** They came from the NOAA station list, matched by ICAO code, as the plan stated. 97% of strikes with a known airport matched.

## Multiple-comparison summary
- **Within studies.** Holm correction within each study.
- **Across studies.** Bonferroni across the five, α = 0.01.
- **Result.** No primary test passed either threshold in its discovery period. Study D's raw p (0.017) would have passed an uncorrected 0.05 test, and its replication was flat.
