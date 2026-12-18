# Pre-registration E: Wildfire smoke and bird strikes at US airports (H08)

Written 2026-12-10. The FAA strike table was already on disk from Study B, but no smoke exposure had been joined to it and no smoke-strike comparison had been run. This study replaces H06 (smoke × OSHA injuries), which turned out to be largely published (NBER w32232; Oregon workers' compensation study, PubMed 36177399).

## Question
Do bird strikes at a US airport rise or fall on days when satellite-mapped wildfire smoke covers that airport?

Smoke can cut visibility for birds, push them lower and change how they move during migration. Nocturnal flight-call work has linked smoke to changes in migration. No study found in the novelty search links smoke to aircraft strikes. The test is two-sided because the direction is not obvious.

## Data
- **Exposure.** NOAA Hazard Mapping System (HMS) daily smoke polygons, `satepsanone.nesdis.noaa.gov`, August 2005 onward. An airport-day is a smoke day if the airport's point lies inside any polygon for that date. Where the `Density` field exists (Light, Medium, Heavy), a heavy-smoke day is one inside a Medium or Heavy polygon.
- **Outcome.** FAA National Wildlife Strike Database (already downloaded and de-identified in Study B). Bird strikes only, by airport and incident date.
- **Airport locations.** The public FAA file has blank coordinates, so locations come from the NOAA Integrated Surface Database station list (`isd-history.csv`), matched by ICAO code.
- **Airport set.** The 100 airports with the most bird strikes in 2006 to 2014 that match an ICAO station in the contiguous US. Fixed before any smoke data is joined.

## Periods
- **Discovery.** 2006-01-01 to 2014-12-31.
- **Replication (untouched until discovery is frozen).** 2015-01-01 to 2024-12-31.

## Analysis
Unit is airport-day, for every day in the period (zero-strike days included).

- **E1 (primary).** Poisson GLM, strikes on smoke day indicator, fixed effects airport × year-month and day of week, HC1 standard errors. Poisson with these fixed effects compares smoke and non-smoke days within the same airport and month, which absorbs migration season, local traffic level and reporting habits. The estimate is a rate ratio. Negative binomial is used as a check.
- **E2 (dose).** As E1 with heavy-smoke day (Medium or Heavy) as the exposure, on years where density is recorded.
- **E3 (damage).** As E1 with damaging strikes only (DAMAGE_LEVEL not N or blank).
- **E4 (placebo, must be null).** As E1 with smoke at the same airport 14 days later as the exposure (future smoke cannot cause today's strikes).

## Multiple comparisons
Holm within this study across E1, E2, E3. Bonferroni factor 5 across the project's five studies is reported alongside.

## Discovery and null criteria
- **Discovery.** E1 Holm-adjusted p < 0.05 in discovery, E4 not significant, and the replication estimate in the same direction with one-sided p < 0.05.
- **Null.** Anything else, including a discovery effect that fails to replicate.

## Sensitivity (pre-specified)
1. Western airports only (longitude west of -100) and eastern only.
2. Migration months (Mar to May, Aug to Nov) only.
3. Negative-binomial instead of Poisson.

## Limits stated up front
There is no daily flight count per airport, so a smoke-driven drop in flights would read as fewer strikes. HMS polygons mark smoke anywhere in the air column, not at ground level. Strike reporting is voluntary and has grown over time, which the airport × year-month fixed effects absorb but cannot remove within a month.
