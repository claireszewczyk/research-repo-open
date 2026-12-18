# Pre-registration A — Do power outages make fatal crashes at traffic signals and pedestrian deaths in the dark more likely?

Written 2026-12-10, **before** any outage–crash linkage was computed. What had been looked at so far: FARS file schemas and codebook labels (distinct code→name pairs only, no counts) and the EAGLE-I file header. No outcome tabulation has been run.

## Hypotheses (H01, H02 in the hypothesis list)
- **A1 (primary).** Among fatal crashes, a crash is more likely to be a *signalized-intersection* crash when its county is in a major power outage in that hour. Mechanism: dark traffic signals.
- **A2 (primary).** Among fatal crashes in darkness, a crash is more likely to kill a pedestrian when its county is in a major outage in that hour. Mechanism: street lights out.
- **M1 (manipulation check, not a discovery claim).** During outage hours, more crashes are coded "traffic control device not functioning" (VTCONT_F ∈ {1,2,4}).
- **M2 (manipulation check).** Among crashes in darkness on urban roads, the share coded "Dark – Not Lighted" (LGT_COND=2) rises during outages.

All tests are two-sided.

## Data
- **Exposure.** EAGLE-I county outage snapshots, 15-minute, UTC (Brelsford et al., figshare 10.6084/m9.figshare.24237376, CC BY 4.0). Aggregated to county-hour: max customers out ÷ modeled customers (MCC.csv).
- **Outcome.** NHTSA FARS national CSV files (accident, vehicle and person files), public domain.
- **Discovery period: 2015–2018. Replication period: 2019–2023.** The replication data is not opened for analysis until the discovery results are written to disk.

## Variable definitions
- **Crash UTC hour.** Local HOUR:MINUTE plus the IANA time zone at the crash LATITUDE/LONGITUD (timezonefinder). If coordinates are missing, use the state's majority zone. Crashes with HOUR=99 are dropped.
- **County.** FIPS = STATE×1000+COUNTY.
- **Exposure, primary.** OUT10 = 1 if outage fraction ≥ 0.10 in the crash county-hour (0 if the county-hour is absent from EAGLE-I).
- **Exposure, dose.** Outage fraction in bands: <1%, 1–5%, 5–10%, 10–25%, ≥25%.
- **Coverage restriction.** Keep state-years whose EAGLE-I `min_pct_covered` ≥ 0.5 (coverage_history.csv). Years before 2018 have no coverage rows, so use the first available year's value for that state. Keep counties present in MCC.csv.
- **SIGNAL** (A1 outcome) = RELJCT2 ∈ {2,3} (intersection or intersection-related) AND any vehicle with VTRAFCON ∈ {1,2,3,4,7,8,9}.
- **PEDDEATH** (A2 outcome) = at least one person with PER_TYP=5 and INJ_SEV=4. Sample: crashes with LGT_COND ∈ {2,3,6} (dark).
- **NOTFUNC** (M1) = any vehicle with VTCONT_F ∈ {1,2,4}.
- **Covariates.**
  - WEATHER category: clear, cloudy, rain, snow/sleet/freezing, fog/smoke, wind/blowing, other/unknown.
  - Surface condition of vehicle 1 (VSURCOND: dry, wet, snow/ice, other/unknown).
  - Light condition (A1 only; dark/dawn-dusk/day).
  - RUR_URB.
  - Fixed effects for state, year, month, local hour of day and day of week.

## Analysis
- **Model.** Crash-level logistic regression of each outcome on OUT10 plus all covariates. Cluster-robust standard errors by county. Report the odds ratio (OR) with 95% CI.
- **Why a case-only (ratio) design.** It compares crash mix inside and outside outages. That cancels changes in total traffic volume and the general rise in crashes during storms. Weather is also adjusted directly from the crash report.
- **Sensitivity analyses** (reported, not used for the discovery decision):
  1. Dose bands.
  2. A 5% threshold.
  3. Excluding crashes in snow/ice.
  4. County fixed effects in place of state fixed effects, via conditional logit by county.
  5. A county-hour Poisson count model of SIGNAL crashes with county×year×month and hour×day-of-week fixed effects.

## Multiple comparisons and decision rules
- **Within study.** Holm correction across A1 and A2 at α=0.05 (discovery period). The manipulation checks are reported without being counted as discoveries.
- **Across studies.** The write-up also reports whether p < 0.05/3 (Bonferroni over the three studies).
- **Discovery.** Holm-adjusted p < 0.05 in 2015–2018.
- **Replicated.** In 2019–2023, same direction with one-sided p < 0.05.
- **Null.** No discovery, or a discovery that fails replication. Nulls are reported as nulls.
- **Plausibility guard.** If M1 shows no rise in "device not functioning" during outages, the exposure is treated as unvalidated and A1 is interpreted with that caveat.

## Known threats, stated in advance
- Outages coincide with storms. This is handled by weather and surface covariates and the ratio design, but residual confounding is possible.
- EAGLE-I coverage grows over time.
- FARS records only fatal crashes.
- Ecological exposure: the whole county is treated as exposed even if the crash location had power.
- Timestamps are assumed to be UTC. This gets a sanity check on one known storm (Hurricane Irma landfall, 2017-09-10, Florida) before the outcome analysis.
