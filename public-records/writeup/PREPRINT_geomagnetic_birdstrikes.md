# Geomagnetic storms do not change how often aircraft hit birds: a pre-registered, replicated null across 36 years of US strike reports

*Draft preprint, 2026-12-10. Code, data pointers and the pre-registration (hashed and timestamped before analysis) are in the accompanying folder.*

## Abstract

Night-migrating birds steer partly by Earth's magnetic field. Radar work shows that fewer birds migrate during geomagnetic disturbances, and that those still flying drift more. If that changed how many birds end up near runways, space-weather forecasts could join the weather inputs that airports use to plan bird-hazard work. I tested this with every bird strike reported to the FAA from 1990 to 2025 (362,700 reports), joined to the GFZ Kp geomagnetic index. The analysis plan was fixed and timestamped before any strike counts were made. The primary outcome was the daily number of night-time bird strikes in the spring and autumn migration months. The discovery period was 1990–2007, and 2008–2025 was held back for replication.

Storm nights (Kp ≥ 5) had the same strike rate as quiet nights in discovery (rate ratio 0.98, 95% CI 0.92–1.05, 12,343 strikes) and in replication (1.00, 0.94–1.06, 35,180 strikes). All bird strikes year-round and a per-unit Kp dose–response were also flat in both periods. Without seasonal adjustment, the same data show storm nights 10% safer in one period and 21% riskier in the other. That reversal comes from geomagnetic storms clustering around the equinoxes, which are also migration peaks. Any effect of geomagnetic storms on US bird-strike counts is smaller than about 8%, and simple comparisons will produce convincing false positives.

## Why ask

US aircraft now report more than 20,000 bird strikes a year, and strikes have caused fatal accidents and the 2009 Hudson River ditching. Airports already schedule wildlife-control effort around migration and weather radar. Biology gives a plausible reason space weather could matter too. Gulson-Castillo and colleagues (PNAS, 2023) used 23 years of radar data and found that migration intensity falls under strong geomagnetic disturbance, and that birds aloft during disturbance show more drift. Fewer birds aloft predicts fewer strikes, while disoriented low-flying birds predict more. So the direction wasn't obvious, and the test was planned as two-sided.

My literature search (arXiv, Europe PMC, PubMed, OpenAlex and web search, logged in `novelty/NOVELTY_LOG.md`) found no study linking space weather to aircraft strikes or window collisions.

## Data

- **Strikes.** FAA Wildlife Strike Database public download (US public domain), 362,700 reports from 1990 to late 2026. Reporter names, aircraft registrations and flight numbers were dropped on export and never analysed. Mammal and reptile strikes were removed with a fixed word list.
- **Space weather.** GFZ Potsdam Kp index (CC BY 4.0), 3-hourly since 1932.
- **Exposure.** For a strike dated day *D*, I took the maximum Kp across the 3-hour slots from 21 UTC on *D* to 12 UTC on *D*+1, which covers the US night that starts on the local date. A storm night has Kp ≥ 5 (NOAA G1 or stronger).

## Methods (as pre-registered)

The primary outcome (B1) was the daily count of night-time bird strikes in March–May and August–November. Secondary outcomes were all bird strikes on all days (B2) and the B1 count against continuous Kp (B3).

Each was a negative-binomial regression on daily counts with fixed effects for year × month, week of year and day of week, plus a federal-holiday flag. Year × month absorbs the tenfold growth in reporting over the period, air-traffic swings (including 2020) and the solar cycle. Week of year absorbs the steep within-month rise and fall of migration. Standard errors are heteroskedasticity-robust. Holm correction ran across the three tests. A discovery needed Holm p < 0.05 in 1990–2007 and a same-direction one-sided p < 0.05 in 2008–2025. A northern-versus-southern state split was pre-specified as exploratory.

## Results

![Forest plot](../figures/fig_B_forest.png)

| | Discovery 1990–2007 | Replication 2008–2025 |
|---|---|---|
| Strikes in primary outcome | 12,343 over 3,821 days | 35,180 over 3,852 days |
| Storm nights | 528 | 238 |
| B1 rate ratio, storm vs quiet | 0.98 (0.92–1.05), p = 0.63 | 1.00 (0.94–1.06), p = 0.98 |
| B2 all strikes | 0.99 (0.97–1.02) | 1.00 (0.98–1.02) |
| B3 per +1 Kp | 0.99 (0.97–1.00) | 1.00 (0.98–1.01) |
| Raw ratio, no adjustment | 0.90 | 1.21 |

Nothing passed the discovery threshold, and the replication estimates sit almost exactly on 1. The exploratory northern-state estimate leaned slightly below 1 in both periods (0.93 and 0.97), with intervals crossing 1. I don't treat that as evidence of anything.

The last row matters most for anyone repeating this. In 2008–2025, a raw comparison shows 21% more strikes on storm nights, a number that could easily get written up as a finding. It vanishes with seasonal controls because storms and migration both peak near the equinoxes (the Russell–McPherron effect for storms, daylength for birds). In 1990–2007 the raw ratio pointed the other way.

## Limitations

- Strike reporting is voluntary and incomplete, and its completeness has changed over time. Year × month effects absorb slow changes, but not reporting that varies day to day.
- Dates are local and times are often missing. The exposure window assumes a strike labelled "night" happened during the US night that starts on its date.
- The analysis is national. A real effect confined to high latitudes, a few species or certain flight phases could be diluted, and the latitude split had little power.
- Kp is a planetary index. Local magnetometer data might track what birds sense more closely.
- The planned second-source replication with Chicago window-collision records (Winger et al. 2019) didn't run, because Dryad now blocks automated downloads.
- A null in strike *counts* doesn't rule out changes in bird behaviour. It only rules out changes large enough to show up in reported strikes.

## Who this helps

Airport wildlife biologists and the FAA can leave space weather out of bird-strike risk models and spend that effort on migration radar and weather, which do predict strikes. Researchers working with strike data get a concrete warning. Geomagnetic and other equinox-linked exposures will produce false positives unless week-of-year is controlled.

## Data and code

- **Code.** `code/study_B_birdstrikes.py` reproduces every number here from the public FAA file and the GFZ Kp file.
- **Results.** `results/B/results_B.json`.
- **Pre-registration.** `prereg/PREREG_B_geomagnetic_birdstrikes.md` (SHA-256 8fb1a813…).
