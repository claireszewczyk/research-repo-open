# Pre-registration B — Do geomagnetic storms change how often aircraft hit birds?

Written 2026-12-10, **before** any strike counts were tabulated. Only the FAA database table schema (column names) and the format of the Kp file have been looked at.

## Background and prediction
- Night-migrating birds use a magnetic compass. A 2023 PNAS radar study (Gulson-Castillo et al.) found that migration intensity *drops* during geomagnetic disturbance, and that birds which do fly appear to drift more under overcast skies.
- That cuts both ways:
  - **Fewer birds aloft** would mean fewer strikes.
  - **Disoriented, lower-flying birds** would mean more strikes.
- So the primary test is two-sided.

## Hypotheses (H03)
- **B1 (primary).** Daily count of *night-time bird strikes during migration seasons* (March–May and August–November) differs on geomagnetic storm days (Kp ≥ 5) versus other days.
- **B2 (secondary).** Same as B1 but using all strikes, any time of day, any month.
- **B3 (secondary).** A dose–response version of B1 using the daily maximum Kp as a continuous variable.

## Data
- **Outcome.** FAA Wildlife Strike Database, public download (wildlife.faa.gov/assets/database.zip, US public domain). Only these fields are exported: INCIDENT_DATE, TIME_OF_DAY, TIME, STATE, AIRPORT_ID, PHASE_OF_FLIGHT, HEIGHT, SKY, SPECIES, DAMAGE_LEVEL. Personal and identifying fields are dropped and never analyzed: reporter name and title, person, registration, flight number.
- **Exposure.** GFZ Potsdam Kp index, CC BY 4.0, 3-hourly.
- **Discovery period: 1990–2007. Replication period: 2008–2025.**
- **Planned second-source replication** (if a discovery holds): Chicago McCormick Place window-collision records from Winger et al. 2019 on Dryad (CC0). Dryad currently refuses automated download, so this is on the by-hand checklist. It runs if the file is supplied; otherwise it is reported as not run.

## Variable definitions
- **Birds only.** Drop records whose SPECIES matches mammal or reptile terms: deer, coyote, fox, bat, rabbit, hare, skunk, turtle, tortoise, alligator, opossum, raccoon, dog, cat, armadillo, woodchuck, squirrel, prairie dog, elk, moose, pronghorn, bobcat, muskrat, beaver, iguana, snake, cattle, horse, pig, porcupine, badger, marmot, mink, otter, weasel, javelina, caribou, wolf, bear, lizard, mouse, rat, vole, gopher. Unknown-bird categories are kept.
- **Night.** TIME_OF_DAY = "Night".
- **Exposure window.** The maximum Kp in the eight 3-hour slots running from 21 UTC on the strike date to 12 UTC the next day. That window spans the US night that begins on the local strike date. B2 uses the same window.
- **STORM** = 1 if that window's max Kp ≥ 5.

## Analysis
- **Model.** Negative binomial GLM of daily counts. The dispersion parameter is estimated by maximum likelihood from a first Poisson fit, then held fixed.
- **Controls.**
  - Year×month fixed effects: absorbs reporting growth, air traffic and COVID.
  - Week-of-year fixed effects: within-month migration ramps.
  - Day-of-week fixed effects.
  - A US federal holiday indicator.
- **Confounders addressed.**
  - Kp peaks near the equinoxes (the Russell–McPherron effect), which are also migration peaks. Handled by the week and month fixed effects.
  - Kp also follows the solar cycle. Handled by year-level fixed effects.
  - Terrestrial weather is physically independent of Kp.
- **Effect measure.** Rate ratio for STORM (B1, B2) and per unit of Kp (B3). Robust (HC1) standard errors.

## Multiple comparisons and decision rules
- B1 is the confirmatory test. Holm correction runs across B1, B2 and B3 at α=0.05.
- **Discovery.** Holm-adjusted p < 0.05 for B1 in 1990–2007.
- **Replicated.** In 2008–2025, same direction with one-sided p < 0.05.
- If B1 is null in discovery, the result is reported as a null. The replication fit is still run and shown, labelled exploratory.

## Known threats, stated in advance
- Reporting is voluntary and has grown from about 2,000 to about 20,000 reports a year. Handled by year×month fixed effects.
- Strike dates carry some error.
- There are few storm days (roughly 5% of days).
- National aggregation dilutes any latitude-specific effect. As an exploratory, pre-specified split, the analysis is also run separately for strikes in states at or above 40°N versus below.
