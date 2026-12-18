# Audit of G12. Winter-storm road deaths, Storm Events vs FARS

Auditor rerun from the pre-registration only. Code is `round3/audit/audit_G12.py`. Full output is `round3/audit/audit_G12_results.json` and `round3/audit/audit_G12_run.log`. The original code and results were opened only after my numbers were final.

## Verdict

**SURVIVES WITH CAVEATS.** The pre-registered ratio reproduces exactly and holds under every sensitivity check. But F is not a count of deaths caused by storms. Storm windows have fewer total road deaths than matched non-storm days. So the result shows how Storm Events tallies weather-coded crash deaths. It does not show that storms kill four times more people on roads than the record says.

## Reproduced numbers

| Quantity | Discovery, audit | Discovery, original | Replication, audit | Replication, original |
| :---- | :---- | :---- | :---- | :---- |
| State-storms (merged) | 3,591 | 3,591 | 2,790 | 2,790 |
| Episodes merged | 7,062 | 7,062 | 5,679 | 5,679 |
| ΣG | 442 | 442 | 300 | 300 |
| ΣF | 1,684 | 1,684 | 1,106 | 1,106 |
| ρ | 0.262 | 0.262 | 0.271 | 0.271 |
| 95% bootstrap CI | 0.223 to 0.305 | 0.223 to 0.305 | 0.196 to 0.376 | 0.196 to 0.376 |
| SD of log ρ | 0.080 | 0.080 | 0.167 | 0.167 |
| z | −8.07 | −8.07 | −3.65 | −3.65 |
| p | 6.9e−16 (two-sided) | 6.9e−16 | 1.3e−4 (one-sided) | 1.3e−4 |
| Uncounted ΣF − ΣG | 1,242 | 1,242 | 806 | 806 |
| FARS winter-weather deaths, all days | 2,477 | 2,477 | 1,733 | 1,733 |
| Share outside any episode | 32.0% | 32.0% | 36.2% | 36.2% |
| Unmerged (buggy) ΣF and ρ | 3,901, 0.113 | 3,901, 0.113 | 2,689, 0.112 | not run |

Every number matches to the last digit. Holm across the 17-test ledger passes easily, since 6.9e−16 is far below 0.05/17. Replication one-sided p is below 0.01. The hit criteria are met.

ρ by start year is stable. It runs 0.28, 0.32, 0.17, 0.25, 0.29 for 2015 to 2019 and 0.26, 0.24, 0.35, 0.20 for 2020 to 2023.

My code and theirs differ in two small ways that did not change any number. I load all FARS years, so a December storm can pick up January crashes from the next year. They load only the years in the period. I also build units across both periods before splitting by start year.

## 1. Data errors

**Date parsing.** Storm Events dates come from BEGIN_YEARMONTH, BEGIN_DAY, END_YEARMONTH and END_DAY. No record ends before it begins. FARS dates come from YEAR, MONTH and DAY. No FARS crash in 2015 to 2023 has an invalid date. Both systems use local dates.

**State matching.** Storm Events STATE_FIPS and FARS STATE are both FIPS codes. All 50 states with winter records plus DC appear in FARS. No winter record falls in a code FARS lacks. Marine zones and territories have no winter-type records.

**Double counting.** EVENT_ID is unique across the nine Storm Events files. (YEAR, ST_CASE) is unique in FARS. After merging, each state-day sits in at most one unit. Before merging, F was 3,901 against a true total of 2,477. So the deviation fixed a real bug. My unmerged run gives the same 3,901.

**FARS weather coding by year.** I checked every year.

- 2015 to 2019 have WEATHER, WEATHER1 and WEATHER2, with names. Codes 3, 4, 11 and 12 map to Sleet or Hail, Snow, Blowing Snow and Freezing Rain or Drizzle in every year.  
- 2020 to 2023 have only WEATHER in accident.csv. All listed conditions move to a new weather.csv file.  
- I tested whether this drops secondary snow codes in the replication years. It does not. In 2020 and 2022, every crash with a snow, sleet or freezing condition in weather.csv already has a matching WEATHER value in accident.csv. Using weather.csv changes nothing.  
- The label for code 99 changes from "Unknown" to "Reported as Unknown" in 2018. That does not touch the regex.  
- "Sleet or Hail" also matches summer hail. This can only count inside a winter-episode window, so the effect is tiny.  
- The 2021 and 2022 accident files have a BOM on STATE. Both scripts strip it.

**Boundary truncation.** Units that start in late December 2023 can run into January 2024. FARS 2024 is not in the data, so those days add nothing to F. This is a very small effect and it pushes ρ up, toward the null.

No data error that changes the result was found.

## 2. Leaks

- The replication used no discovery output except the fixed method. The original script runs each period on its own years.  
- The pre-registration was committed at 11:22:02. The discovery result was committed at 11:23:10 and the replication at 11:23:40. Storm Events files for 2016 to 2023 have download times of 11:22 to 11:23. That fits with data being pulled after the pre-registration.  
- One design choice was made after seeing results. This is the episode merge. It is logged, it fixes a real counting error, and it moved ρ from 0.113 to 0.262, toward the null. It was applied the same way to replication. I do not count it as a leak.  
- The null of 0.5 and the type list were fixed in the committed pre-registration. Nothing else changed between the two commits.

No leak found.

## 3. Confounds and validity

This is the main problem.

F counts crash deaths where the officer coded snow, sleet or freezing weather. That shows the weather was present. It does not show the storm added deaths. Storms also keep people off the roads, so fewer crashes of other kinds happen.

**Test.** For each state-storm day I compared all FARS crash deaths, of any weather, with the mean on matched control days. Control days are in the same state, on the same weekday, within four weeks. Control days exclude any day within one day of a winter-type or cold-type Storm Events record in that state. The bootstrap resamples state-storms, with 2,000 draws and the same seed.

|  | Discovery | Replication |
| :---- | :---- | :---- |
| Storm-window days | 6,826 | 5,382 |
| Observed deaths, all weather | 11,021 | 9,365 |
| Expected from matched days | 11,588 | 10,256 |
| Excess deaths | −567 | −891 |
| 95% CI | −832 to −306 | −1,138 to −653 |
| Relative excess | −4.9% | −8.7% |
| Excess in weather-coded deaths | \+1,349 | \+896 |
| Excess in other deaths | −1,915 | −1,787 |

Weather-coded crash deaths go up on storm days, and other crash deaths go down by more. Net road deaths fall.

**Robustness of the excess.** All variants are negative with CIs that exclude zero.

- Controls within two weeks gives −366 (−611 to −130) in discovery and −564 (−788 to −337) in replication.  
- Controls within eight weeks gives −767 and −1,340.  
- Units without Winter Weather give −558 and −760.  
- Units with a Winter Storm, Blizzard or Ice Storm record give −410 and −671.  
- Days one to three after the window give −1,148 and −884. There is no catch-up rebound after the storm.  
- A placebo that shifts every window back 52 weeks gives −178 on about 11,000 deaths, or −1.6%. The estimator may lean slightly negative. Removing that lean still leaves a clear net drop.

**Capture ratio against excess.** ΣG divided by net excess is negative in both periods. In every bootstrap draw the net excess is at or below zero. So the ratio cannot be expressed as a share of storm-caused road deaths. There are no net storm-caused road deaths to capture in these data.

A gross version is possible. Compare G with the rise in weather-coded deaths only. That gives 418 / 1,349 \= 0.31 in discovery and 297 / 896 \= 0.33 in replication. But this ignores the larger fall in other crash deaths. It should not be read as the share of storm harm that was recorded.

So F is not harm caused by the storm in a net sense. Each weather-coded death may still be linked to the weather at the level of a single crash. But the population of road deaths during storms would have been larger on a normal day.

## 4. Scope of NWS Directive 10-1605

**What I could not verify.** The directive is hosted on [www.weather.gov](http://www.weather.gov) and [www.nws.noaa.gov](http://www.nws.noaa.gov). Both are blocked from this session. I did not try other hosts. I could not read the section on winter storms or any text on vehicle crashes.

**What I could verify.**

- The NCEI bulk-format documents in the csvfiles directory quote Section 2.6 of the directive. A direct death is one "directly attributable to the hydro-meteorological event itself" or to debris. An indirect death occurs "in the vicinity of a hydrometeorological event, or after it has ended, but not directly caused by impact or debris from the event (weather event was a passive entity)". A crash on an icy road fits the indirect wording.  
- The NCEI Storm Events site says that "Indirect fatalities and injuries are based on available reporting and may be inaccurate."  
- Offices do enter these deaths in practice. In the Storm Events fatalities files for the seven winter types, 291 of the 442 discovery deaths are at location "Vehicle/Towed Trailer". 269 of those are indirect. In replication, 198 of 300 are in vehicles and 165 are indirect. About two thirds of G is vehicle deaths.  
- Among 555 winter records with deaths, 383 have narratives that mention a crash, vehicle or road. They hold 477 deaths, 416 of them indirect.

**Conclusion on scope.** The directive does not appear to exclude winter crash deaths. Offices enter them as indirect deaths, so they are in scope. The gap is incomplete entry, not a rule. This part of the claim holds. My memory is that the directive's winter entries name traffic deaths on icy roads as indirect, but I could not confirm that wording here.

## 5. Sensitivity

| Variant | Discovery ρ (95% CI) | Replication ρ (95% CI) |
| :---- | :---- | :---- |
| Primary | 0.262 (0.223 to 0.305) | 0.271 (0.196 to 0.376) |
| G only for deaths dated inside the window | 0.251 (0.213 to 0.290) | 0.258 (0.187 to 0.356) |
| G only for vehicle deaths | 0.173 (0.145 to 0.203) | 0.179 (0.142 to 0.221) |
| G only for vehicle deaths inside the window | 0.168 (0.140 to 0.197) | 0.171 (0.135 to 0.211) |
| Without Winter Weather type | 0.150 (0.111 to 0.199) | 0.191 (0.107 to 0.315) |
| Cap 3 days | 0.264 (0.225 to 0.310) | 0.275 (0.200 to 0.383) |
| Cap 14 days or no cap | 0.262 (0.223 to 0.307) | 0.271 (0.195 to 0.369) |
| F using all weather conditions (weather.csv) | 0.262 | 0.271 |
| F by winter road surface in vehicle file | 0.204 (0.175 to 0.235) | 0.221 (0.163 to 0.300) |
| F by weather or winter road surface | 0.177 (0.152 to 0.204) | 0.184 (0.134 to 0.250) |

Every variant stays well below 0.5 in both periods. The cap hardly matters, because 99% of merged units last six days or less. The most like-for-like version compares Storm Events vehicle deaths with FARS weather-coded deaths. It gives a ratio near 0.17, lower than the headline. Adding icy-surface crashes in clear weather lowers ρ further. So the primary result is, if anything, generous to Storm Events.

## Example cases (state and date totals only)

The largest units by F are mostly in Michigan. Several have F of 7 to 10 and G of 0, for example Michigan from 7 to 10 December 2016. The largest overall is Texas from 9 to 18 February 2021, with F of 16 and G of 21. That unit spans 10 days because 27 episodes were merged.

## What is supported

**Supported.** Storm Events records far fewer deaths than FARS records as weather-coded crash deaths in the same state and storm dates. The ratio is 0.262 (95% CI 0.223 to 0.305) in 2015 to 2019 and 0.271 (0.196 to 0.376) in 2020 to 2023. For vehicle deaths only, it is 0.173 (0.145 to 0.203) and 0.179 (0.142 to 0.221). About a third of weather-coded FARS deaths happen outside any Storm Events winter episode. These deaths are in scope for Storm Data as indirect deaths, so this is incomplete entry.

**Not supported.** The claim that the official record misses three quarters of the road deaths that winter storms cause, or that it makes storms look less deadly on the roads than they are. Total road deaths in storm windows are 4.9% (discovery) and 8.7% (replication) below matched days. The net excess is −567 (−832 to −306) and −891 (−1,138 to −653). There is no net storm-caused road death toll for the record to under-count.

**Wording to use.** "Storm Events lists about one indirect or direct death for every four weather-coded FARS crash deaths during winter storms. It is an incomplete tally of weather-attributed crashes, not proof of uncounted storm harm."