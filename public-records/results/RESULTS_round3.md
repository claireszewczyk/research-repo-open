# Round 3 results

Every study is listed with its pre-registration, its numbers and what happened to it. The ledger (ledger.csv) holds every primary test from rounds 1 to 3. A discovery counts only if its p-value survives Holm correction across the whole ledger and its replication passes one-sided at p < 0.01. Studies that were skipped or screened out are in SCREENING_LOG.md.

## G1. Do FDA device reports see deaths in big power outages? (gap #2)

Pre-registration in prereg/PREREG_G1_maude_outage_audit.md.

- **Test.** In the 16 days around each of the 25 biggest national outages, compare deaths in FDA's device database (MAUDE) that mention a power outage with deaths the storm record (Storm Events) ties to a medical device.  
- **Discovery, 2015–2019.** MAUDE 46, Storm Events 48. Ratio 0.96 (95% CI 0.63 to 1.47), p \= 0.92.  
- **Replication, 2020–2024.** MAUDE 59, Storm Events 2. The ratio went the other way (29.5).  
- **What it means.** Nothing. The storm-record count rests almost entirely on one Hurricane Irma narrative in Florida. MAUDE's rate of outage-mention reports was the same inside outage windows as outside them (4.19 vs 4.14 a day in discovery, 10.6 vs 10.7 in replication). Most "power failure" deaths in MAUDE are about a device's own battery or circuit, not the grid.  
- **Ledger.** One test, p \= 0.918. Dead.

## G2. Does the storm record count the excess deaths after big outages? (gap #1)

Pre-registration in prereg/PREREG_G2_stormevents_vs_excess.md.

- **Power check.** 46 state-level outage events (10% or more of a state's customers out), 2015–2019. Weekly all-cause deaths for a state over 4 weeks swing by so much that the pooled noise was 1,289 deaths. The smallest gap the test could reliably find was about 4,900 deaths. The ceiling set in advance was 1,000.  
- **Outcome.** Stopped before testing. No ledger entry.  
- **What it means.** Weekly state deaths are too coarse to audit storm death tolls event by event. Daily or county-level death data would fix this. That data isn't public. It's on the by-hand checklist as restricted CDC data.

## G8. Does the storm record see generator carbon-monoxide poisonings? (gap #8, reframed)

Pre-registration in prereg/PREREG_G8_generator_co_vs_storm_record.md.

- **Power check.** CPSC's emergency-room sample (NEISS) holds only 448 generator CO cases in 11 years. The smallest detectable pooled gap was about 2,950 weighted ED visits, against a ceiling of 500.  
- **Outcome.** Stopped before testing. No ledger entry.  
- **What it means.** NEISS is too thin for this. Hospital discharge data with dates would do it, but it isn't public with dates (see the round 2 harm inventory).

## G11. Do scam-call complaints rise in counties hit by a disaster declaration? (round 1 H26, using FTC files downloaded by hand)

Pre-registration in prereg/PREREG_G11_scam_calls_after_disasters.md.

- **Test.** FTC Do Not Call complaints by county and fiscal year, FY2021–FY2025, against FEMA major disaster declarations. Comparisons are within the same state and year. Noise is measured by shuffling which counties were declared.  
- **Power check.** Passed. A 9% rise was detectable.  
- **Discovery, FY2021–FY2023.** Complaints were 5.2% higher in declared county-years (rate ratio 1.052, 95% CI 1.005 to 1.102), p \= 0.028. After Holm correction across the 16 tests in the ledger, p \= 0.42, so it doesn't count.  
- **Replication, FY2024–FY2025.** Rate ratio 0.971 (0.918 to 1.028). The wrong direction.  
- **Checks.** Declarations in the following year showed no effect (β \= 0.005), so there was no sign of pre-existing trends. FEMA names matched FTC county names 98% of the time.  
- **What it means.** There's no reliable rise in complaints after declarations at this resolution. Yearly county counts may be too coarse to see a short burst of scam calls. Monthly data by area code would be the next step. The FTC doesn't publish that.  
- **Ledger.** One test, p \= 0.028. Dead.

## G12. Does the storm record count road deaths during winter storms? (new candidate). Passed the statistics, killed by the audit

Pre-registration in prereg/PREREG_G12_winter_road_deaths.md. Audit in audit/AUDIT_G12.md.

- **Test.** For each winter storm in each state, compare the deaths in the storm record (Storm Events, all causes) with deaths in the federal crash census (FARS) from crashes in snow, sleet or freezing rain, in the same state and dates.  
- **Deviation.** One fix was made after the first run and logged. Overlapping storm episodes were double-counting crash deaths. The fix moved the result toward the null.  
- **Discovery, 2015–2019.** The storm record held 442 deaths against 1,684 weather-coded crash deaths. Capture ratio 0.262 (95% CI 0.223 to 0.305) against a null of 0.5, p \= 7e-16, Holm-global p \= 1e-14.  
- **Replication, 2020–2023.** 300 against 1,106. Ratio 0.271 (0.196 to 0.376), one-sided p \= 0.00013. It met both statistical criteria.  
- **Independent audit.** A separate agent rewrote the analysis from the pre-registration and matched every number exactly. It found no data errors and no leaks. Crash deaths are in scope for the storm record: two thirds of its winter deaths are already listed as in-vehicle. Every sensitivity check stayed far below 0.5. A vehicle-deaths-only ratio is about 0.17.  
- **Why it died.** The audit then asked whether those crash deaths were caused by the storm. Total road deaths on storm days were lower than on matched non-storm days in the same state and season. That's −567 deaths (−832 to −306) in discovery and −891 (−1,138 to −653) in replication. Crashes coded as snowy went up, but other crashes fell by more, because fewer people drive. So the independent count shows no net harm from the storms for the record to miss. The hit definition needed exactly that.  
- **What survives.** A bookkeeping fact. Official winter storm tolls list about one death for every four (or six, counting vehicle deaths only) crash deaths that happen in snow during the storm. That matters for anyone who uses the toll to describe who died in storms. But it isn't evidence that storms kill more people than the record says.  
- **Lesson for the rest of the loop.** The independent count has to be excess harm, compared with what would have happened anyway. A raw count of events that happen during the storm isn't enough.

## G13. Does the storm record count the people extreme heat weeks kill? (new candidate)

Pre-registration in prereg/PREREG_G13_heat_weeks_excess.md.

- **Power check.** The 100 hottest weeks relative to normal (2 per state, 2015–2019, at least 2 °C above normal), with excess deaths over the heat week and the week after. Even with a 2-week window the pooled placebo noise was 702 deaths. The smallest gap the test could reliably find was about 2,670, against a ceiling of 1,000.  
- **Outcome.** Stopped before testing. No ledger entry.

## Where the loop stopped, and why

Six studies counted toward the 12-study limit: G1, G2, G8, G11, G12 and G13. None is a hit.

| Study | How it died |
| :---- | :---- |
| G1 MAUDE in outages | Null, then reversed in replication |
| G2 Excess deaths after outages | Power check. Weekly state deaths too noisy |
| G8 Generator CO | Power check. Emergency-room sample too thin |
| G11 Scam calls after disasters | p \= 0.028 didn't survive Holm (0.42). Replication went the wrong way |
| G12 Winter road deaths | Passed both statistical bars. Killed by the independent audit, because storms don't raise total road deaths, so there was no missed harm |
| G13 Heat-week deaths | Power check. Weekly state deaths too noisy, even with 2-week windows |

I stopped at six rather than running to twelve because the remaining candidates all hit the same wall.

- **The data.** Every "the system doesn't see the harm" design that's left needs an independent count of excess harm at fine resolution, meaning deaths or ED visits by county or by day. The public, allowed sources give weekly deaths by state. Three studies (G2, G8, G13) showed that's too coarse to find gaps smaller than several thousand deaths.  
- **The hosts.** The other candidates need hosts the network blocks: EPA for boil-water notices, CMS for nursing homes, DOE OE-417, and TCEQ.  
- **Why not run the rest anyway.** Running more studies on the same coarse data would only add tests to the ledger and raise the Holm bar for any real finding later.

What would unblock it is in BY_HAND_CHECKLIST.md, item 7.