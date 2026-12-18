# Hypotheses (72 generated, 64 kept)

**Scores.** Weirdness, life (life-changing potential) and feasibility are each 1 to 10, set before any outcome data was opened. Composite is 0.35 × weirdness + 0.40 × life + 0.25 × feasibility.

**Cuts.** Anything under 7 on weirdness was cut. Cut rows stay in the table so the scoring can be checked.

**Collisions.** 63 of the 64 kept hypotheses join two or more datasets from unrelated domains. The novelty verdicts for the top 15 are in `novelty/NOVELTY_LOG.md`.

| ID | Hypothesis | Datasets | Collision | Weird | Life | Feasible | Composite | Status |
|---|---|---|---|---|---|---|---|---|
| H29 | Nursing-home staffing falls on heat-warning and snow days | CMS PBJ daily + Open-Meteo | yes | 8 | 9 | 8 | 8.4 | kept |
| H02 | County power outages at night raise pedestrian deaths (street lights out) | EAGLE-I + FARS | yes | 8 | 8 | 9 | 8.25 | kept |
| H23 | Heat waves raise state unemployment claims in states with large outdoor workforces | Open-Meteo + ETA 539 | yes | 8 | 8 | 9 | 8.25 | kept |
| H03 | Geomagnetic storms raise aircraft bird strikes during migration seasons | Kp + FAA Wildlife Strike Database | yes | 9 | 7 | 9 | 8.2 | kept |
| H04 | Geomagnetic storms raise night-migrant bird-window collisions | Kp + Chicago McCormick Place collisions | yes | 9 | 6 | 10 | 8.05 | kept |
| H31 | Nursing-home staffing falls during county power outages | CMS PBJ daily + EAGLE-I | yes | 7 | 9 | 8 | 8.05 | kept |
| H26 | Robocall complaints rise in area codes hit by disaster declarations (scam targeting) | FTC Do Not Call + FEMA declarations | yes | 8 | 8 | 8 | 8.0 | kept |
| H54 | Supplement fads (Wikipedia attention) precede adverse-event report spikes by weeks | Wikipedia pageviews + CAERS | yes | 8 | 8 | 8 | 8.0 | kept |
| H01 | County power outages raise fatal crashes at intersections (signals go dark) relative to non-junction crashes in the same county-hour | EAGLE-I + FARS | yes | 7 | 8 | 9 | 7.9 | kept |
| H22 | Electricity price spikes raise heatstroke transports in older adults (AC avoidance) | Japan FDMA + JEPX power prices | yes | 8 | 9 | 6 | 7.9 | kept |
| H13 | A drug shortage is followed by more medication-error reports for its substitutes | FDA drug shortages + FAERS | yes | 7 | 9 | 7 | 7.8 | kept |
| H32 | Home medical device malfunction reports spike after major outages | OE-417 + MAUDE | yes | 7 | 9 | 7 | 7.8 | kept |
| H48 | Days just above vs just below a heat-warning threshold differ in worker injuries (do warnings protect?) | IEM NWS warnings + OSHA SIR + Open-Meteo | yes | 7 | 9 | 7 | 7.8 | kept |
| H39 | Driver-assist crashes cluster at low sun angles (camera glare) | NHTSA SGO + solar geometry | yes | 8 | 8 | 7 | 7.75 | kept |
| H36 | Wheelchair mishandling rates rise when airline ground staffing per passenger falls | BTS mishandled wheelchairs + BTS airline employment | yes | 7 | 8 | 8 | 7.65 | kept |
| H37 | Wheelchair mishandling rates rise with passenger crowding | BTS mishandled wheelchairs + TSA throughput | yes | 7 | 8 | 8 | 7.65 | kept |
| H27 | Robocall complaints cluster around Social Security payment days | FTC Do Not Call + SSA pay calendar | yes | 8 | 7 | 8 | 7.6 | kept |
| H60 | Outage restoration is slower in poorer counties | EAGLE-I + census income | yes | 5 | 9 | 9 | 7.6 | CUT (weirdness < 7) |
| H24 | Wildfire-smoke episodes raise state unemployment claims | HMS smoke + ETA 539 | yes | 8 | 7 | 8 | 7.6 | kept |
| H08 | Wildfire-smoke days raise aircraft bird strikes (birds fly lower/disoriented) | HMS smoke + FAA Wildlife Strike Database | yes | 9 | 6 | 8 | 7.55 | kept |
| H50 | Library checkouts of job-hunting/anxiety books nowcast state unemployment claims | Seattle library checkouts + ETA 539 | yes | 9 | 6 | 8 | 7.55 | kept |
| H70 | Outages raise bird-window collisions (lights off saves birds) | EAGLE-I + Chicago collisions | yes | 9 | 6 | 8 | 7.55 | kept |
| H10 | Hot days raise amputations and crush injuries at work | Open-Meteo + OSHA Severe Injury Reports | yes | 6 | 8 | 9 | 7.55 | CUT (weirdness < 7) |
| H41 | Fall-back DST shifts commutes into darkness and raises grade-crossing crashes | DST + FRA Form 57 | yes | 7 | 7 | 9 | 7.5 | kept |
| H38 | Wheelchair/scooter mishandling rises in freezing months (cold cargo holds, batteries) | BTS mishandled wheelchairs + NOAA temps | yes | 8 | 8 | 6 | 7.5 | kept |
| H14 | Cosmic-ray flux (neutron monitors) rises with vehicle complaints about sudden electronic faults | NMDB + NHTSA complaints | yes | 10 | 5 | 8 | 7.5 | kept |
| H12 | Large outages are followed by national spikes in generator / candle injuries in ER narratives | OE-417 + NEISS | yes | 8 | 8 | 6 | 7.5 | kept |
| H30 | Nursing-home staffing falls on school snow-closure days (caregivers' children) | CMS PBJ daily + school closure proxies | yes | 8 | 8 | 6 | 7.5 | kept |
| H25 | Multi-day power outages raise state unemployment claims | EAGLE-I + ETA 539 | yes | 7 | 7 | 9 | 7.5 | kept |
| H68 | Nursing-home deficiency citations for infection control rise after wastewater virus surges | CMS deficiencies + NWSS | yes | 7 | 8 | 7 | 7.4 | kept |
| H06 | Wildfire-smoke days raise severe injuries (not heat illness) among outdoor workers | HMS smoke + OSHA Severe Injury Reports | yes | 7 | 8 | 7 | 7.4 | kept |
| H47 | Freezing-rain citizen reports raise severe fall injuries at work | mPING + OSHA SIR | yes | 7 | 8 | 7 | 7.4 | kept |
| H21 | Heatstroke ambulance transports of children jump in the first school week after summer break | Japan FDMA + school calendars | yes | 7 | 8 | 7 | 7.4 | kept |
| H58 | Heat raises e-bike/battery fire reports | SaferProducts + NOAA temps | yes | 7 | 8 | 7 | 7.4 | kept |
| H57 | Contractor-fraud robocalls follow flood-insurance claim waves | FTC Do Not Call + NFIP claims | yes | 8 | 7 | 7 | 7.35 | kept |
| H28 | SNAP store de-authorizations precede rising pedestrian deaths (longer walks to food) | SNAP retailer historical + FARS | yes | 8 | 7 | 7 | 7.35 | kept |
| H53 | Wikipedia attention to a drug precedes FDA shortage announcements | Wikipedia pageviews + FDA drug shortages | yes | 7 | 7 | 8 | 7.25 | kept |
| H71 | Robocall complaints spike after state unemployment claim surges (benefit scams) | FTC Do Not Call + ETA 539 | yes | 7 | 7 | 8 | 7.25 | kept |
| H67 | Heavy-rain days raise mine roof-fall injuries | Open-Meteo + MSHA | yes | 7 | 7 | 8 | 7.25 | kept |
| H09 | Wildfire-smoke nights raise migrant window collisions | HMS smoke + Chicago collisions | yes | 9 | 5 | 8 | 7.15 | kept |
| H51 | Library cookbook checkouts track food price inflation | Seattle library checkouts + BLS average prices | yes | 9 | 5 | 8 | 7.15 | kept |
| H15 | Geomagnetic storms raise vehicle complaints about electronics/airbag warning lights | Kp + NHTSA complaints | yes | 9 | 5 | 8 | 7.15 | kept |
| H11 | The spring daylight-saving transition raises severe workplace injuries the following week | DST calendar + OSHA Severe Injury Reports | yes | 6 | 7 | 9 | 7.15 | CUT (weirdness < 7) |
| H17 | Low sun along east-west roads raises grade-crossing crashes at sunrise/sunset | solar geometry + FRA Form 57 | yes | 8 | 7 | 6 | 7.1 | kept |
| H63 | Geomagnetic storms raise wildlife (deer) vehicle collisions | Kp + California Roadkill Observation System | yes | 9 | 6 | 6 | 7.05 | kept |
| H05 | Geomagnetic storms raise bird strikes reported in Canadian aviation occurrences | Kp + CADORS | yes | 9 | 6 | 6 | 7.05 | kept |
| H33 | Pre-workout supplement adverse events peak in hot months beyond seasonal exercise | CAERS + NOAA temps | yes | 7 | 7 | 7 | 7.0 | kept |
| H18 | High-tide (sunny-day) flooding days raise coastal fatal crashes | CO-OPS tide flooding + FARS | yes | 8 | 6 | 7 | 6.95 | kept |
| H72 | Heatstroke transports rise more on hot days that follow cool spells (acclimatization) | Japan FDMA + JMA temps | yes | 5 | 8 | 8 | 6.95 | CUT (weirdness < 7) |
| H55 | Outages drive Wikipedia attention to carbon-monoxide poisoning | Wikipedia pageviews + OE-417 | yes | 7 | 6 | 8 | 6.85 | kept |
| H19 | Extreme heat raises hazmat over-pressurization releases in transport | Open-Meteo + PHMSA hazmat | yes | 7 | 6 | 8 | 6.85 | kept |
| H40 | Robotaxi crash rates rise in fog | NHTSA SGO + Open-Meteo | yes | 7 | 7 | 6 | 6.75 | kept |
| H59 | Cold snaps raise EV range complaints | NHTSA complaints + NOAA temps | yes | 6 | 6 | 9 | 6.75 | CUT (weirdness < 7) |
| H69 | High pollen? (not open) — replaced: smoke days raise nursing-home deficiency citations for respiratory care | HMS smoke + CMS deficiencies | yes | 7 | 7 | 6 | 6.75 | kept |
| H45 | Red-tide events raise unemployment claims in Florida | HABSOS + ETA 539 | yes | 8 | 6 | 6 | 6.7 | kept |
| H34 | Laser strikes on aircraft spike on school holidays and full moons | FAA laser reports + calendar/moon | yes | 7 | 5 | 9 | 6.7 | kept |
| H64 | Smoke days raise deer/wildlife roadkill reports | HMS smoke + California Roadkill Observation System | yes | 8 | 6 | 6 | 6.7 | kept |
| H16 | Cosmic-ray flux predicts avionics fault reports | NMDB + FAA SDRS | yes | 9 | 5 | 6 | 6.65 | kept |
| H07 | Wildfire-smoke days raise surface-mine injuries | HMS smoke + MSHA accidents | yes | 7 | 6 | 7 | 6.6 | kept |
| H42 | Geomagnetic storms raise mine injuries | Kp + MSHA | yes | 9 | 3 | 9 | 6.6 | kept |
| H52 | Libraries open longer hours mean fewer heat-related injuries nearby | IMLS PLS + OSHA SIR | yes | 7 | 7 | 5 | 6.5 | kept |
| H44 | Animal rescues by firefighters rise in heat waves | London Fire Brigade + Open-Meteo | yes | 8 | 3 | 10 | 6.5 | kept |
| H62 | Drug-shortage durations depend on manufacturer count | FDA drug shortages | no | 4 | 7 | 9 | 6.45 | CUT (weirdness < 7) |
| H20 | Heat raises track-buckling derailments | Open-Meteo + FRA Form 54 | yes | 5 | 6 | 9 | 6.4 | CUT (weirdness < 7) |
| H49 | Geomagnetic storms raise grid outages | Kp + OE-417 | yes | 5 | 6 | 9 | 6.4 | CUT (weirdness < 7) |
| H43 | Dog bites rise on July 4 and fireworks nights | NYC dog bites + calendar | yes | 7 | 4 | 9 | 6.3 | kept |
| H35 | Drone sightings by pilots rise with geomagnetic activity (GPS/compass confusion) | FAA UAS sightings + Kp | yes | 8 | 3 | 9 | 6.25 | kept |
| H46 | Hail reports (citizen) predict windshield/ADAS sensor complaints weeks later | CoCoRaHS + NHTSA complaints | yes | 8 | 4 | 7 | 6.15 | kept |
| H65 | Lightning-dense days raise pipeline incidents | NOAA GLM + PHMSA pipeline | yes | 7 | 6 | 5 | 6.1 | kept |
| H61 | Bird strikes cause more damage on Friday the 13th | FAA Wildlife Strike Database | no | 8 | 1 | 10 | 5.7 | kept |
| H56 | Historic heat in ship logs matches London plague-era death spikes | CLIWOC + Bills of Mortality | yes | 8 | 3 | 6 | 5.5 | kept |
| H66 | Radon washout (RadNet gamma spikes) aligns with rainy-day OSHA injuries (coincident confound test) | RadNet + OSHA SIR | yes | 8 | 2 | 7 | 5.35 | kept |