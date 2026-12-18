# Pre-registration C — Do big power outages show up as failures of the home medical devices people depend on?

Written 2026-12-10, **before** any MAUDE counts were pulled. Only FDA product-code names (from the classification endpoint) and the EAGLE-I header have been looked at.

## Hypotheses (H32)
- **C1 (primary).** On days with severe national outage load, FDA MAUDE adverse-event reports (by event date) rise more for *electricity-dependent home devices* than for *non-powered comparison devices* used by similar patients. The test is a difference-in-differences on a log rate ratio, two-sided.
- **C2 (secondary).** Daily counts of MAUDE reports whose narrative mentions a power outage rise with national outage load. This is partly a manipulation check, but its size is of interest.
- **C3 (secondary).** C1 as a dose–response on log national customers out.

## Data
- **Outcome.** openFDA device adverse event API (api.fda.gov/device/event), public domain / CC0. Only aggregate daily counts are pulled, via `count=date_of_event`. No individual report is downloaded.
- **Power-dependent group (product codes):**
  - CAW: oxygen generator/concentrator
  - NOU: home continuous ventilator
  - NQY: home minimal-support ventilator
  - BZD: non-continuous ventilator (CPAP/BiPAP)
  - ITI: powered wheelchair
  - LLI: AC-powered home therapeutic bed
  - FNL: AC-powered adjustable hospital bed
  - LZH: enteral infusion pump
  - JCX: portable AC-powered suction
  - NPF: home apnea monitor
- **Comparison group (non-powered home equipment):**
  - IOR: mechanical wheelchair
  - FNJ: manual bed
  - GCY: non-powered portable suction
- **Outage-mention outcome.** `mdr_text.text` matching any of: "power outage", "power outages", "power failure", "lost power", "loss of power", "blackout".
- **Exposure.** EAGLE-I national customers out: the daily mean over 15-minute snapshots, summed across counties.
  - **SEVERE** = day in the top 2% of that period's daily distribution.
  - Lags 0–3 days are combined. The exposure is an indicator that any of days t−3 to t was SEVERE.
- **Discovery period: 2015–2019. Replication period: 2020–2024.** 2024 may be incomplete because of reporting lag; any truncation applies equally to both device groups.

## Analysis
- **Model.** Stacked daily counts with one row per (group, date). Negative binomial GLM:
  `count ~ group × SEVERE + group × year×month FE + group × day-of-week FE`
- **Effect measure.** C1 = the group×SEVERE interaction coefficient, as a ratio of rate ratios. Robust HC1 standard errors.
- **C2.** Negative binomial of the outage-mention count on SEVERE, with year×month and day-of-week fixed effects.
- **Confounders.**
  - Season and reporting campaigns: year×month fixed effects specific to each group.
  - Recalls (for example the 2021 Philips CPAP recall, which flooded BZD reports): sensitivity analysis excluding BZD, and an indicator excluding June 2021 to Dec 2022.
  - Weekday reporting artefacts: day-of-week fixed effects.

## Multiple comparisons and decision rules
- **Correction.** Holm across C1, C2 and C3 at α=0.05. C1 is the confirmatory test.
- **Discovery.** Holm-adjusted p < 0.05 in 2015–2019.
- **Replicated.** In 2020–2024, same direction with one-sided p < 0.05.
- **C2 caveat.** C2 is almost guaranteed to be positive, because reports that mention outages happen on outage days. It does not count as a "discovery" on its own; it is reported for its size.

## Known threats, stated in advance
- MAUDE event dates are often missing, approximate or recorded as the report date.
- Reports are dominated by manufacturers and lag the event.
- MAUDE has no event geography, so the exposure is national.
- Ecological design: the analysis cannot show that any individual device failed because of an outage.
- No diagnosis or individual-level claims will be made.
