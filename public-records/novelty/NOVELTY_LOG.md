# Novelty search log: top 15 hypotheses

**When.** Searches ran 2026-12-10, 00:31–00:48 UTC automated, plus web searches. The ones for H01/H02 ran again at about 01:25 UTC, after a hit turned up.

**How.**
1. **Automated.** Each hypothesis got 3–5 fixed queries, run against four sources:
   - arXiv API
   - Europe PMC, which covers PubMed abstracts and PMC full text
   - PubMed E-utilities
   - OpenAlex, my automated stand-in for Google Scholar
2. **Saved output.** Counts and the first 15 titles for every query are in `search_log.jsonl`, and the table is below. I read the titles by hand.
3. **Web.** One or two general web searches per hypothesis, covering Google Scholar, SSRN, NBER, RePEc and grey literature.
4. **Not automated.** Google Scholar and SSRN block automated querying. SSRN and NBER results only reached me through web search, and Google Scholar was not queried directly. Manual checks are listed at the end.

**How to read the counts.** OpenAlex counts are keyword matches, not on-topic papers; most are irrelevant. Each verdict rests on reading the top hits, not on the raw numbers.

## Verdicts

| Rank | Hyp | Short name | Verdict | Evidence |
|---|---|---|---|---|
| 1 | H29 | Nursing-home staffing × heat/snow | **DROPPED: partly published** | Jester et al. 2023, *J Appl Gerontol* (Winter Storm Uri, PBJ staffing); a 2025 Research Square preprint links PBJ to NOAA heat. |
| 2 | H02 | Outages × night pedestrian deaths | **Kept, with a flag** | Nearest work: PSPS × motor-vehicle crashes in California (2025), which found no increase. **Flag:** SSRN 7498870 (2026), "Public-Safety Externalities of Power Outages: Evidence from the United States", surfaced in the OpenAlex hits after the study was chosen. Its abstract is not machine-readable and SSRN blocks bots, so overlap is unknown. It's on the manual checklist. |
| 3 | H23 | Heat × unemployment claims | **DROPPED: published** | NBER w34487 ("A Cold Stop"), a Waseda working paper on temperature and UI claims, Olaniran et al. 2025 (climate shocks and claims), and NBER w35529. |
| 4 | H03 | Geomagnetic storms × aircraft bird strikes | **Novel** | Nothing links space weather to strikes. Related: Gulson-Castillo et al. 2023 *PNAS* (geomagnetic disturbance reduces migration; radar only) and the Cornell NYC migration–strike study (no space weather). |
| 5 | H04 | Geomagnetic storms × window collisions | **Novel** | Same as H03. The Chicago collision literature (Winger, Van Doren) models light, wind and migration, not geomagnetism. |
| 6 | H31 | Nursing-home staffing × outages | **DROPPED: partly published** | Jester 2023 covers Uri, where 400 of 1,200 Texas homes lost power. |
| 7 | H26 | Robocall complaints × disaster declarations | **Novel, but data blocked** | No study found. FTC data pages refuse automated access (HTTP 403, "abusive automated request"), so it's on the manual checklist. |
| 8 | H54 | Wikipedia attention × supplement adverse events | **Novel** | CAERS signal-detection studies and Twitter-based supplement studies exist; none use pageviews to lead CAERS. |
| 9 | H22 | Electricity prices × heatstroke in Japan | **DROPPED: partly published** | Fukushima-era power-saving × mortality studies, a 2025 Claremont thesis on energy prices and heatstroke, and a J-STAGE cost comparison. |
| 10 | H01 | Outages × signalized-intersection crashes | **Kept, with a flag** | "Quantifying safety risks of signal outages at signalized intersections" (Bayesian network, single site); PSPS crash study; FHWA signal battery-backup guidelines (2009). No national county-hour analysis found, but see the SSRN flag on H02. |
| 11 | H32 | Outages × home medical-device reports | **Novel** | ASPR TRACIE guidance and modelling papers exist; no MAUDE × outage analysis found. Chosen as Study 3 after H26's data was blocked. |
| 12 | H13 | Drug shortage × medication errors | **DROPPED: published** | HKU working paper using the Hurricane Maria heparin shortage with FAERS (errors +152%, substitute enoxaparin also up); French CIRUPT study. |
| 13 | H48 | Heat-warning threshold × worker injuries | **Partly novel; crowded** | No regression-discontinuity study found, but Alahmad et al. (OSHA 2023 heat and injuries) and California heat-standard studies (NBER w35772; Dean & McCallum, *Health Affairs*) are close. |
| 14 | H39 | Driver-assist crashes × sun glare | **Novel** | No SGO glare analysis found. The SGO data may lack an environment field, which caps feasibility. |
| 15 | H37 | Wheelchair mishandling × crowding/staffing | **Novel** | Descriptive rankings exist (USAFacts, WheelchairTravel). One hit, "Passenger-Handling Resilience in U.S. Airline Networks" (2026), needs a manual read. |

**Selection for step four.** The order of preference was novel, then highest composite score, then data reachable legally:
1. **H01+H02 → Study A.** Tested together; same data, one pre-registration.
2. **H03 → Study B,** with H04 as the planned second-source replication.
3. **H32 → Study C.** It replaced H26, whose source blocks automated access.

## Web searches run (all on 2026-12-10)
1. "geomagnetic storm bird strikes aircraft study"
2. "power outages traffic fatalities county EAGLE-I FARS study signals dark"
3. "nursing home staffing payroll-based journal extreme weather heat snow daily staffing study"
4. "extreme heat unemployment insurance initial claims study ssrn"
5. "robocall complaints after natural disasters FTC Do Not Call data analysis"
6. "geomagnetic activity bird window collisions buildings migration study"
7. "\"power outage\" nursing home staffing payroll-based journal"
8. "Wikipedia pageviews dietary supplement adverse event reports CAERS predict"
9. "heat warning issuance effect occupational injuries regression discontinuity workers"
10. "power outage durable medical equipment MAUDE adverse event reports oxygen concentrator outage analysis"
11. "electricity price heatstroke elderly Japan air conditioning cost ambulance transport study"
12. "drug shortage substitute medication errors FAERS reports increase study"
13. "NHTSA standing general order ADAS crashes sun glare lighting analysis"
14. "mishandled wheelchairs airlines DOT data analysis study rates crowding staffing"
15. "\"Public-Safety Externalities of Power Outages: Evidence from the United States\"" (no abstract found)

## Overnight additions (2026-12-10, about 03:00–03:15 UTC)
| Hyp | Short name | Verdict | Evidence |
|---|---|---|---|
| H06 | Wildfire smoke × OSHA severe injuries | **DROPPED: published** | Cabral & Dillender, NBER w32232 (Texas workers' comp × NOAA smoke plumes); Oregon workers' compensation study (PubMed 36177399, IRR 1.04); Washington L&I 2025 report. |
| H54 | Wikipedia attention × supplement reports | **Kept, as an extension** | A 2026 Harvard Dataverse/OSF study ("Attention-Stimulated Reporting in the FDA Adverse Event Reporting System", doi 10.7910/dvn/tiuwgb) uses Wikipedia pageviews with FAERS for 22 prescription drug-event pairs. Nothing found for supplements or CAERS. |
| H08 | Wildfire smoke × aircraft bird strikes | **Novel** | OpenAlex and Europe PMC (queries below) plus web search found smoke × migration work (nocturnal flight calls, eBird detectability, nestling growth) and strike × migration work (Cornell NYC study), but nothing joining smoke to strikes. |

Automated queries (OpenAlex and Europe PMC): "wildfire smoke bird strike", "smoke bird aircraft collision", "wildfire smoke bird migration flight", "Wikipedia pageviews adverse event reporting", "Wikipedia page views pharmacovigilance dietary supplement". Web searches: "smoke traumatic worker injury", "OSHA severe injury reports wildfire smoke HMS", "Wikipedia pageviews kratom CAERS", "wildfire smoke bird strikes aircraft airports study".

## Manual checks still owed (automated access blocked or not possible)
- **SSRN 7498870.** Read the abstract at https://doi.org/10.2139/ssrn.7498870 and see whether it uses traffic crashes.
- **Google Scholar,** for each kept hypothesis:
  - `"bird strike" geomagnetic`
  - `"power outage" "traffic signal" fatal`
  - `MAUDE "power outage"`
  - `"Do Not Call" disaster`
- **SSRN search box:** "robocall disaster", "power outage crashes".

## Automated query table (counts of hits)
| Hyp | Query | arXiv | Europe PMC | PubMed | OpenAlex |
|---|---|---|---|---|---|
| H01 | blackout intersection crashes | 0 | 7 | 0 | 1404 |
| H01 | dark traffic signals outage collisions | 0 | 12 | 0 | 1205 |
| H01 | power outage traffic signal crashes | 1 | 30 | 1 | 4590 |
| H01 | traffic signal failure crash risk | 2 | 746 | 11 | 38274 |
| H02 | EAGLE-I outage traffic | 0 | 8 | 0 | 860 |
| H02 | blackout traffic fatalities | 0 | 50 | 15 | 1463 |
| H02 | power outage pedestrian fatalities | 0 | 12 | 0 | 794 |
| H02 | power outage traffic crashes | 1 | 53 | 5 | 7045 |
| H02 | streetlight outage crashes | 0 | 0 | 0 | 153 |
| H03 | geomagnetic bird strike | 0 | 23 | 0 | 1204 |
| H03 | geomagnetic storm aircraft bird strikes | 0 | 1 | 0 | 93 |
| H03 | solar activity bird aircraft collision | 0 | 29 | 0 | 2092 |
| H03 | space weather bird strikes | 0 | 240 | 0 | 39338 |
| H04 | geomagnetic bird collisions buildings | 0 | 4 | 0 | 691 |
| H04 | geomagnetic disturbance bird window collision | 0 | 3 | 0 | 228 |
| H04 | space weather migratory bird collisions | 0 | 124 | 0 | 3992 |
| H13 | drug shortage adverse event reports substitute | 0 | 871 | 7 | 25843 |
| H13 | drug shortage medication errors FAERS | 0 | 46 | 1 | 191 |
| H13 | drug shortages medication errors | 0 | 3903 | 114 | 43316 |
| H22 | air conditioning cost heatstroke | 0 | 162 | 4 | 1913 |
| H22 | electricity price heatstroke | 0 | 35 | 4 | 553 |
| H22 | electricity prices heat illness elderly | 0 | 168 | 4 | 5945 |
| H22 | energy poverty heatstroke Japan | 0 | 27 | 0 | 302 |
| H23 | extreme heat initial claims | 2 | 26317 | 6 | 210652 |
| H23 | heat unemployment insurance claims | 0 | 807 | 0 | 14817 |
| H23 | heat waves job loss outdoor workers | 0 | 312 | 0 | 9196 |
| H23 | temperature unemployment claims weekly | 0 | 638 | 0 | 8173 |
| H26 | Do Not Call complaints disaster | 0 | 2221 | 16 | 110639 |
| H26 | disaster fraud phone scams complaints | 0 | 21 | 0 | 788 |
| H26 | robocall complaints disaster | 0 | 1 | 0 | 54 |
| H26 | robocall natural disaster scam | 0 | 0 | 0 | 38 |
| H29 | nursing home staff absenteeism snow | 0 | 106 | 0 | 901 |
| H29 | nursing home staffing heat | 0 | 1335 | 4 | 38535 |
| H29 | nursing home staffing weather | 0 | 1210 | 13 | 42856 |
| H29 | payroll based journal storm staffing | 0 | 44 | 3 | 4041 |
| H29 | payroll-based journal weather | 0 | 299 | 0 | 10053 |
| H31 | nursing home outage residents | 0 | 123 | 10 | 2610 |
| H31 | nursing home power outage staffing | 0 | 63 | 0 | 3571 |
| H31 | power outage nursing home | 0 | 264 | 15 | 5113 |
| H32 | MAUDE power outage | 0 | 4 | 0 | 191 |
| H32 | power outage durable medical equipment adverse | 0 | 36 | 3 | 1235 |
| H32 | power outage medical device adverse events | 0 | 156 | 1 | 6086 |
| H37 | mishandled mobility devices airline | 0 | 6 | 0 | 238 |
| H37 | mishandled wheelchairs airlines | 0 | 0 | 0 | 381 |
| H37 | wheelchair damage air travel | 0 | 395 | 2 | 8454 |
| H39 | ADAS crashes glare | 0 | 27 | 0 | 878 |
| H39 | automated vehicle crash sun angle | 0 | 150 | 0 | 8018 |
| H39 | driver assistance crash sun glare | 0 | 21 | 0 | 1338 |
| H39 | standing general order crash sun | 0 | 317 | 0 | 27534 |
| H48 | heat advisory workers injuries regression discontinuity | 0 | 72 | 0 | 103 |
| H48 | heat alerts workplace injury | 0 | 371 | 10 | 9119 |
| H48 | heat warning occupational injuries | 0 | 1350 | 7 | 12793 |
| H54 | CAERS Google Trends supplement | 0 | 9 | 0 | 322 |
| H54 | Wikipedia page views pharmacovigilance | 0 | 12 | 0 | 298 |
| H54 | Wikipedia pageviews dietary supplement adverse events | 0 | 0 | 0 | 2 |
| H54 | internet search supplement adverse event reports | 0 | 8088 | 14 | 77290 |