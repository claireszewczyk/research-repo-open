# Dataset inventory (114 datasets)

Every dataset was searched by an exact quoted phrase (the `query` column). Datasets whose first phrase found 30 or fewer hits were searched again with a second, more natural phrase (`alt_phrase`), and the larger count was kept, so a badly worded phrase can't make a popular dataset look neglected.

**Sources.** Paper counts come from OpenAlex (a free scholarly index used here in place of Google Scholar, which blocks bots), Europe PMC (abstracts plus open-access full text) and PubMed. arXiv and GitHub were searched too. GitHub counts are repositories that mention the phrase in a name, description or README. Kaggle wasn't measured, at your request.

**Scores.**
- Neglect comes from the footprint (OpenAlex hits plus GitHub repos). A footprint of 10 or fewer scores 10, 30 or fewer scores 9, 100 scores 8, 300 scores 7, 1,000 scores 6 and 3,000 scores 5. Anything larger scores 4 or below.
- Life (life-changing potential) and doable (feasible on a laptop) are 1 to 10 judgement scores, set before any counts were run.
- Overall is the mean of the three.
- A PubMed value of 'phrase not indexed' means PubMed doesn't index that exact phrase, so its count would be meaningless.

**Caveat.** Phrase counts undercount informal use and overcount when a phrase is generic. Treat a footprint as an order of magnitude.

| ID | Dataset | Publisher | Licence | Paper hits (OpenAlex) | Europe PMC | PubMed | arXiv | GitHub repos | Footprint | Life | Neglect | Doable | Overall |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| D036 | [FDA drug shortages database](https://open.fda.gov/apis/drug/drugshortages/) | FDA | US public domain | 43 | 10 | phrase not indexed | 0 | 0 | 43 | 8 | 8 | 10 | 8.67 |
| D030 | [DOL ETA 539 weekly UI claims by state](https://oui.doleta.gov/unemploy/claims.asp) | DOL ETA | US public domain | 22 | 3 | phrase not indexed | 0 | 2 | 24 | 7 | 9 | 10 | 8.67 |
| D024 | [OSHA Severe Injury Reports](https://www.osha.gov/severe-injury-reports) | OSHA | US public domain | 104 | 11 | 4 | 1 | 8 | 112 | 8 | 7 | 10 | 8.33 |
| D028 | [DOL Wage and Hour compliance actions](https://enforcedata.dol.gov/views/data_summary.php) | DOL WHD | US public domain | 10 | 0 | phrase not indexed | 0 | 4 | 14 | 8 | 9 | 8 | 8.33 |
| D016 | [NHTSA Standing General Order ADAS/ADS crash reports](https://www.nhtsa.gov/laws-regulations/standing-general-order-crash-reporting) | NHTSA | US public domain | 79 | 0 | phrase not indexed | 0 | 0 | 79 | 7 | 8 | 10 | 8.33 |
| D081 | [FTC Do Not Call complaint data](https://www.ftc.gov/policy-notices/open-government/data-sets/do-not-call-data) | FTC | US public domain | 6 | 0 | phrase not indexed | 0 | 2 | 8 | 6 | 10 | 9 | 8.33 |
| D112 | [BLS CPI average price data (item-level)](https://www.bls.gov/cpi/data.htm) | BLS | US public domain | 27 | 0 | phrase not indexed | 0 | 2 | 29 | 6 | 9 | 10 | 8.33 |
| D004 | [FAA laser strike reports](https://www.faa.gov/about/initiatives/lasers/laws) | FAA | US public domain | 4 | 0 | phrase not indexed | 0 | 0 | 4 | 5 | 10 | 9 | 8.0 |
| D006 | [BTS mishandled wheelchairs and scooters](https://www.transportation.gov/airconsumer/air-travel-consumer-reports) | US DOT / BTS | US public domain | 82 | 0 | phrase not indexed | 0 | 0 | 82 | 8 | 8 | 8 | 8.0 |
| D043 | [CMS nursing home health deficiencies](https://data.cms.gov/provider-data/) | CMS | US public domain | 102 | 10 | 7 | 0 | 0 | 102 | 8 | 7 | 9 | 8.0 |
| D099 | [NYC DOHMH dog bite reports](https://data.cityofnewyork.us/) | NYC | public | 0 | 0 | phrase not indexed | 0 | 3 | 3 | 5 | 10 | 9 | 8.0 |
| D085 | [Eviction Lab court filings tracking](https://evictionlab.org/eviction-tracking/) | Princeton Eviction Lab | CC BY-NC (check) | 39 | 6 | phrase not indexed | 0 | 1 | 40 | 8 | 8 | 8 | 8.0 |
| D034 | [FDA CAERS food/supplement adverse events](https://open.fda.gov/apis/food/event/) | FDA CFSAN | US public domain / CC0 | 100 | 38 | phrase not indexed | 0 | 5 | 105 | 7 | 7 | 10 | 8.0 |
| D007 | [DOT air travel disability complaints](https://www.transportation.gov/airconsumer) | US DOT | US public domain | 1 | 0 | phrase not indexed | 0 | 0 | 1 | 6 | 10 | 7 | 7.67 |
| D025 | [MSHA accident/injury data set](https://arlweb.msha.gov/OpenGovernmentData/OGIMSHA.asp) | MSHA | US public domain | 174 | 22 | phrase not indexed | 0 | 3 | 177 | 7 | 7 | 9 | 7.67 |
| D031 | [CPSC SaferProducts.gov incident reports](https://www.saferproducts.gov/) | CPSC | US public domain | 43 | 5 | 1 | 1 | 0 | 43 | 6 | 8 | 9 | 7.67 |
| D014 | [PHMSA pipeline incident data](https://www.phmsa.dot.gov/data-and-statistics/pipeline/source-data) | PHMSA | US public domain | 56 | 0 | phrase not indexed | 0 | 4 | 60 | 6 | 8 | 9 | 7.67 |
| D001 | [FAA Wildlife Strike Database](https://wildlife.faa.gov/) | FAA | US public domain | 111 | 3 | phrase not indexed | 0 | 7 | 118 | 7 | 7 | 9 | 7.67 |
| D015 | [NHTSA vehicle owner complaints (ODI)](https://www.nhtsa.gov/nhtsa-datasets-and-apis) | NHTSA | US public domain | 10 | 0 | phrase not indexed | 0 | 23 | 33 | 6 | 8 | 9 | 7.67 |
| D078 | [FEMA NFIP redacted claims](https://www.fema.gov/openfema-data-page/fima-nfip-redacted-claims-v2) | FEMA | US public domain | 85 | 2 | phrase not indexed | 0 | 1 | 86 | 7 | 8 | 8 | 7.67 |
| D063 | [EIA OE-417 electric emergency disturbance reports](https://www.oe.netl.doe.gov/OE417_annual_summary.aspx) | DOE / EIA | US public domain | 181 | 8 | 1 | 0 | 2 | 183 | 7 | 7 | 9 | 7.67 |
| D101 | [Chicago building violations (elevators, porches)](https://data.cityofchicago.org/) | City of Chicago | public | 3 | 1 | phrase not indexed | 0 | 7 | 10 | 5 | 10 | 8 | 7.67 |
| D045 | [EPA BEACON beach advisories](https://watersgeo.epa.gov/beacon2/) | EPA | US public domain | 3 | 0 | phrase not indexed | 0 | 0 | 3 | 6 | 10 | 7 | 7.67 |
| D050 | [NOAA Hazard Mapping System smoke polygons](https://www.ospo.noaa.gov/products/land/hms.html) | NOAA NESDIS | US public domain | 57 | 21 | phrase not indexed | 0 | 0 | 57 | 7 | 8 | 8 | 7.67 |
| D037 | [FDA food enforcement (recall) reports](https://open.fda.gov/apis/food/enforcement/) | FDA | US public domain | 144 | 18 | phrase not indexed | 0 | 4 | 148 | 6 | 7 | 10 | 7.67 |
| D044 | [CMS Payroll-Based Journal nurse staffing (daily)](https://data.cms.gov/quality-of-care/payroll-based-journal-daily-nurse-staffing) | CMS | US public domain | 301 | 227 | 50 | 0 | 17 | 318 | 8 | 6 | 8 | 7.33 |
| D009 | [TSA checkpoint throughput](https://www.tsa.gov/travel/passenger-volumes) | TSA | US public domain | 10 | 3 | phrase not indexed | 0 | 13 | 23 | 3 | 9 | 10 | 7.33 |
| D010 | [FRA highway-rail grade crossing incidents (Form 57)](https://data.transportation.gov/) | FRA | US public domain | 306 | 4 | 4 | 0 | 1 | 307 | 7 | 6 | 9 | 7.33 |
| D017 | [NHTSA FARS (fatal crashes)](https://www.nhtsa.gov/research-data/fatality-analysis-reporting-system-fars) | NHTSA | US public domain | 4401 | 851 | 452 | 11 | 74 | 4475 | 9 | 4 | 9 | 7.33 |
| D042 | [CDC NWSS wastewater surveillance](https://data.cdc.gov/) | CDC | US public domain | 598 | 254 | 31 | 2 | 2 | 600 | 7 | 6 | 9 | 7.33 |
| D040 | [Japan FDMA heatstroke ambulance transports](https://www.fdma.go.jp/disaster/heatstroke/post3.html) | Fire and Disaster Management Agency | Japan Gov Standard Terms (CC BY-compatible) | 1750 | 410 | phrase not indexed | 0 | 0 | 1750 | 9 | 5 | 8 | 7.33 |
| D038 | [USDA FSIS recall archive](https://www.fsis.usda.gov/recalls) | USDA FSIS | US public domain | 128 | 7 | phrase not indexed | 0 | 5 | 133 | 6 | 7 | 9 | 7.33 |
| D012 | [FRA trespasser casualties](https://safetydata.fra.dot.gov/) | FRA | US public domain | 196 | 1 | phrase not indexed | 0 | 2 | 198 | 7 | 7 | 8 | 7.33 |
| D011 | [FRA rail equipment accidents (Form 54)](https://data.transportation.gov/) | FRA | US public domain | 72 | 2 | phrase not indexed | 0 | 1 | 73 | 5 | 8 | 9 | 7.33 |
| D082 | [USDA SNAP retailer historical data](https://www.fns.usda.gov/snap/retailer/historical-data) | USDA FNS | US public domain | 368 | 50 | phrase not indexed | 0 | 13 | 381 | 7 | 6 | 9 | 7.33 |
| D033 | [CPSC recall narratives (Recalls API)](https://www.saferproducts.gov/RestWebServices/Recall) | CPSC | US public domain | 107 | 6 | phrase not indexed | 0 | 48 | 155 | 5 | 7 | 10 | 7.33 |
| D027 | [OSHA inspection & accident investigation (IMIS)](https://enforcedata.dol.gov/) | OSHA | US public domain | 45 | 9 | phrase not indexed | 0 | 1 | 46 | 7 | 8 | 7 | 7.33 |
| D077 | [FEMA IHP valid registrations](https://www.fema.gov/openfema-data-page/individuals-and-households-program-valid-registrations-v1) | FEMA | US public domain | 245 | 13 | phrase not indexed | 0 | 1 | 246 | 8 | 7 | 7 | 7.33 |
| D084 | [HUD Fair Market Rents (historical)](https://www.huduser.gov/portal/datasets/fmr.html) | HUD | US public domain | 148 | 0 | phrase not indexed | 0 | 16 | 164 | 6 | 7 | 9 | 7.33 |
| D080 | [CFPB consumer complaint database](https://www.consumerfinance.gov/data-research/consumer-complaints/) | CFPB | US public domain | 281 | 8 | phrase not indexed | 0 | 88 | 369 | 7 | 6 | 9 | 7.33 |
| D067 | [NOAA HABSOS harmful algal bloom observations](https://www.ncei.noaa.gov/products/harmful-algal-blooms-observing-system) | NOAA NCEI | US public domain | 75 | 8 | phrase not indexed | 0 | 4 | 79 | 6 | 8 | 8 | 7.33 |
| D079 | [SBA disaster loan data](https://www.sba.gov/document/support-sba-disaster-loan-data) | SBA | US public domain | 262 | 5 | phrase not indexed | 0 | 7 | 269 | 7 | 7 | 8 | 7.33 |
| D023 | [France BAAC road injury accident files](https://www.data.gouv.fr/fr/datasets/bases-de-donnees-annuelles-des-accidents-corporels-de-la-circulation-routiere/) | ONISR / data.gouv.fr | Licence Ouverte 2.0 | 4595 | 280 | phrase not indexed | 0 | 748 | 5343 | 8 | 4 | 9 | 7.0 |
| D066 | [National Inventory of Dams](https://nid.sec.usace.army.mil/) | USACE | US public domain | 858 | 60 | phrase not indexed | 0 | 11 | 869 | 6 | 6 | 9 | 7.0 |
| D071 | [Chicago McCormick Place bird-window collisions](https://doi.org/10.5061/dryad.8rr0498) | Winger et al. / Field Museum (Dryad) | CC0 | 1314 | 164 | phrase not indexed | 0 | 2 | 1316 | 6 | 5 | 10 | 7.0 |
| D049 | [NWS Local Storm Reports](https://mesonet.agron.iastate.edu/request/gis/lsrs.phtml) | NWS via IEM | US public domain | 197 | 4 | phrase not indexed | 0 | 12 | 209 | 5 | 7 | 9 | 7.0 |
| D005 | [FAA UAS (drone) sighting reports](https://www.faa.gov/uas/resources/public_records/uas_sightings_report) | FAA | US public domain | 90 | 0 | phrase not indexed | 0 | 3 | 93 | 4 | 8 | 9 | 7.0 |
| D013 | [PHMSA hazmat incident reports](https://www.phmsa.dot.gov/hazmat-program-management-data-and-statistics/data-operations/incident-statistics) | PHMSA | US public domain | 155 | 0 | phrase not indexed | 0 | 1 | 156 | 6 | 7 | 8 | 7.0 |
| D048 | [Iowa Env. Mesonet NWS warning (VTEC) archive](https://mesonet.agron.iastate.edu/request/gis/watchwarn.phtml) | Iowa State Univ IEM | free with attribution | 1232 | 84 | phrase not indexed | 0 | 11 | 1243 | 7 | 5 | 9 | 7.0 |
| D032 | [CPSC NEISS injury sample](https://www.cpsc.gov/Research--Statistics/NEISS-Injury-Data) | CPSC | US public domain | 3868 | 2068 | 1243 | 4 | 11 | 3879 | 8 | 4 | 9 | 7.0 |
| D110 | [Federal Register document metadata](https://www.federalregister.gov/developers) | OFR | US public domain | 39 | 1 | phrase not indexed | 0 | 30 | 69 | 3 | 8 | 10 | 7.0 |
| D083 | [IRS SOI county-to-county migration](https://www.irs.gov/statistics/soi-tax-stats-migration-data) | IRS | US public domain | 130 | 19 | phrase not indexed | 0 | 10 | 140 | 5 | 7 | 9 | 7.0 |
| D107 | [NPS visitor use statistics](https://irma.nps.gov/Stats/) | National Park Service | US public domain | 38 | 5 | phrase not indexed | 0 | 0 | 38 | 4 | 8 | 9 | 7.0 |
| D064 | [EAGLE-I county power outage records 2014-2022](https://doi.org/10.6084/m9.figshare.24237376) | ORNL / DOE | CC BY 4.0 | 3193 | 217 | 20 | 9 | 316 | 3509 | 9 | 4 | 8 | 7.0 |
| D065 | [EIA-861 utility reliability (SAIDI/SAIFI)](https://www.eia.gov/electricity/data/eia861/) | EIA | US public domain | 693 | 14 | phrase not indexed | 0 | 18 | 711 | 6 | 6 | 9 | 7.0 |
| D074 | [California Roadkill Observation System](https://www.wildlifecrossing.net/california/) | UC Davis Road Ecology | CC BY-NC | 43 | 2 | phrase not indexed | 0 | 0 | 43 | 6 | 8 | 7 | 7.0 |
| D057 | [USGS NWIS groundwater levels](https://waterdata.usgs.gov/) | USGS | US public domain | 46 | 0 | phrase not indexed | 0 | 1 | 47 | 5 | 8 | 8 | 7.0 |
| D102 | [Toronto TTC subway delay logs](https://open.toronto.ca/) | City of Toronto | Open Government Licence - Toronto | 5 | 0 | phrase not indexed | 0 | 99 | 104 | 4 | 7 | 9 | 6.67 |
| D069 | [USDA AMS Market News terminal prices](https://mymarketnews.ams.usda.gov/) | USDA AMS | US public domain | 321 | 10 | phrase not indexed | 0 | 6 | 327 | 6 | 6 | 8 | 6.67 |
| D113 | [openFDA drug NDC directory](https://open.fda.gov/apis/drug/ndc/) | FDA | US public domain | 436 | 165 | 13 | 0 | 6 | 442 | 4 | 6 | 10 | 6.67 |
| D056 | [NOAA CO-OPS high-tide flooding counts](https://tidesandcurrents.noaa.gov/) | NOAA CO-OPS | US public domain | 5440 | 75 | phrase not indexed | 0 | 15 | 5455 | 7 | 4 | 9 | 6.67 |
| D055 | [Seismometer background noise (IRIS/EarthScope PSDs)](https://ds.iris.edu/) | EarthScope | open | 0 | 0 | phrase not indexed | 0 | 0 | 0 | 4 | 10 | 6 | 6.67 |
| D008 | [TSA claims data (lost/damaged property)](https://www.tsa.gov/travel/passenger-support/claims-data) | TSA | US public domain | 8 | 0 | phrase not indexed | 0 | 27 | 35 | 3 | 8 | 9 | 6.67 |
| D046 | [EPA CyAN cyanobacteria satellite product](https://www.epa.gov/water-research/cyanobacteria-assessment-network-cyan) | EPA/NASA/NOAA/USGS | US public domain | 106 | 24 | 3 | 0 | 0 | 106 | 7 | 7 | 6 | 6.67 |
| D035 | [FDA MAUDE device adverse events](https://open.fda.gov/apis/device/event/) | FDA | US public domain / CC0 | 3613 | 1263 | 570 | 3 | 23 | 3636 | 7 | 4 | 9 | 6.67 |
| D114 | [CMS Medicare Part D prescribers](https://data.cms.gov/) | CMS | US public domain | 460 | 113 | 53 | 0 | 32 | 492 | 6 | 6 | 8 | 6.67 |
| D088 | [IMLS Public Libraries Survey](https://www.imls.gov/research-evaluation/data-collection/public-libraries-survey) | IMLS | US public domain | 564 | 10 | phrase not indexed | 0 | 17 | 581 | 5 | 6 | 9 | 6.67 |
| D096 | [Regulations.gov public comments](https://open.gsa.gov/api/regulationsgov/) | GSA | US public domain | 49 | 0 | phrase not indexed | 0 | 5 | 54 | 4 | 8 | 7 | 6.33 |
| D104 | [Data.police.uk street-level crime](https://data.police.uk/) | Home Office | OGL v3 | 196 | 26 | phrase not indexed | 0 | 75 | 271 | 4 | 7 | 8 | 6.33 |
| D100 | [Austin Animal Center intakes/outcomes](https://data.austintexas.gov/) | City of Austin | public | 25 | 3 | phrase not indexed | 0 | 181 | 206 | 3 | 7 | 9 | 6.33 |
| D105 | [Paris 'Dans ma rue' anomaly reports](https://opendata.paris.fr/) | Ville de Paris | ODbL | 28 | 0 | phrase not indexed | 0 | 31 | 59 | 3 | 8 | 8 | 6.33 |
| D052 | [NMDB neutron monitor database](https://www.nmdb.eu/) | NMDB consortium | free for research w/ ack | 270 | 6 | phrase not indexed | 1 | 1 | 271 | 3 | 7 | 9 | 6.33 |
| D053 | [NOAA SWPC GOES X-ray flare reports](https://www.ngdc.noaa.gov/stp/space-weather/solar-data/) | NOAA SWPC | US public domain | 194 | 3 | phrase not indexed | 6 | 2 | 196 | 3 | 7 | 9 | 6.33 |
| D039 | [FDA warning letters](https://www.fda.gov/inspections-compliance-enforcement-and-criminal-investigations/compliance-actions-and-activities/warning-letters) | FDA | US public domain | 834 | 130 | 42 | 0 | 22 | 856 | 5 | 6 | 8 | 6.33 |
| D019 | [FHWA TMAS continuous traffic counts](https://www.fhwa.dot.gov/policyinformation/tables/tmasdata/) | FHWA | US public domain | 62 | 1 | phrase not indexed | 0 | 1 | 63 | 5 | 8 | 6 | 6.33 |
| D003 | [FAA Service Difficulty Reporting System](https://sdrs.faa.gov/) | FAA | US public domain | 197 | 0 | phrase not indexed | 0 | 14 | 211 | 5 | 7 | 7 | 6.33 |
| D018 | [FMCSA roadside inspection / MCMIS crash file](https://ai.fmcsa.dot.gov/) | FMCSA | US public domain | 357 | 7 | 5 | 0 | 1 | 358 | 6 | 6 | 7 | 6.33 |
| D041 | [CDC NNDSS weekly notifiable disease tables](https://data.cdc.gov/) | CDC | US public domain | 4033 | 1112 | phrase not indexed | 0 | 44 | 4077 | 6 | 4 | 9 | 6.33 |
| D086 | [Unclaimed retirement? PBGC unclaimed pensions search](https://www.pbgc.gov/search-unclaimed-pensions) | PBGC | US public domain (individual records) | 0 | 0 | phrase not indexed | 0 | 0 | 0 | 6 | 10 | 3 | 6.33 |
| D062 | [EPA UV index archive](https://www.epa.gov/sunsafety/uv-index-1) | EPA | US public domain | 258 | 22 | phrase not indexed | 0 | 6 | 264 | 4 | 7 | 8 | 6.33 |
| D002 | [NASA Aviation Safety Reporting System narratives](https://asrs.arc.nasa.gov/search/database.html) | NASA | US public domain | 2003 | 101 | 20 | 3 | 12 | 2015 | 6 | 5 | 7 | 6.0 |
| D026 | [NIOSH FACE fatality investigation reports](https://www.cdc.gov/niosh/face/) | NIOSH | US public domain | 722 | 81 | 42 | 0 | 0 | 722 | 6 | 6 | 6 | 6.0 |
| D111 | [USAspending federal awards](https://api.usaspending.gov/) | Treasury | US public domain | 309 | 11 | 5 | 0 | 449 | 758 | 4 | 6 | 8 | 6.0 |
| D097 | [NIH RePORTER grants](https://api.reporter.nih.gov/) | NIH | US public domain | 1732 | 1139 | 190 | 3 | 83 | 1815 | 4 | 5 | 9 | 6.0 |
| D051 | [GFZ Kp geomagnetic index](https://kp.gfz-potsdam.de/) | GFZ Potsdam | CC BY 4.0 | 7697 | 253 | 44 | 23 | 89 | 7786 | 4 | 4 | 10 | 6.0 |
| D058 | [CoCoRaHS volunteer precipitation reports](https://www.cocorahs.org/) | CoCoRaHS | free w/ attribution | 776 | 28 | 1 | 0 | 28 | 804 | 4 | 6 | 8 | 6.0 |
| D047 | [EPA RadNet ambient radiation monitoring](https://www.epa.gov/radnet/radnet-csv-file-downloads) | EPA | US public domain | 1271 | 539 | 182 | 8 | 103 | 1374 | 4 | 5 | 9 | 6.0 |
| D091 | [CLIWOC ships' logbooks climate database](https://www.historicalclimatology.com/cliwoc.html) | CLIWOC (EU) | open | 210 | 8 | phrase not indexed | 0 | 11 | 221 | 3 | 7 | 8 | 6.0 |
| D087 | [Seattle Public Library checkouts by title](https://data.seattle.gov/) | Seattle Public Library | public domain | 1175 | 13 | phrase not indexed | 0 | 62 | 1237 | 4 | 5 | 9 | 6.0 |
| D108 | [NPS Integrated Resource Mgmt? NPS mortality (park deaths) via FOIA logs](https://www.nps.gov/) | NPS | US public domain | 36 | 0 | phrase not indexed | 0 | 2 | 38 | 6 | 8 | 4 | 6.0 |
| D109 | [USCG Search and Rescue case data (SARMIS)](https://www.dco.uscg.mil/) | US Coast Guard | US public domain (FOIA) | 269 | 9 | phrase not indexed | 0 | 2 | 271 | 7 | 7 | 4 | 6.0 |
| D098 | [NYC 311 service requests](https://data.cityofnewyork.us/) | NYC | public | 413 | 24 | 6 | 7 | 667 | 1080 | 5 | 5 | 8 | 6.0 |
| D093 | [Smithsonian Open Access collection metadata](https://www.si.edu/openaccess) | Smithsonian | CC0 | 76 | 3 | phrase not indexed | 0 | 20 | 96 | 3 | 8 | 7 | 6.0 |
| D029 | [DOL H-2A labor certification disclosure](https://www.dol.gov/agencies/eta/foreign-labor/performance) | DOL OFLC | US public domain | 27056 | 3918 | phrase not indexed | 0 | 884 | 27940 | 6 | 3 | 8 | 5.67 |
| D070 | [USDA NASS honey bee colony loss](https://www.nass.usda.gov/) | USDA NASS | US public domain | 19338 | 2896 | phrase not indexed | 0 | 21 | 19359 | 5 | 3 | 9 | 5.67 |
| D103 | [London Fire Brigade animal rescues](https://data.london.gov.uk/) | London Fire Brigade | OGL v3 | 933 | 78 | phrase not indexed | 0 | 121 | 1054 | 2 | 5 | 10 | 5.67 |
| D068 | [NOAA fisheries landings](https://www.fisheries.noaa.gov/foss) | NOAA Fisheries | US public domain | 9094 | 313 | phrase not indexed | 0 | 13 | 9107 | 5 | 4 | 8 | 5.67 |
| D021 | [Marine Cadastre AIS vessel traffic](https://marinecadastre.gov/ais/) | BOEM/NOAA | US public domain | 151 | 15 | phrase not indexed | 0 | 19 | 170 | 4 | 7 | 5 | 5.33 |
| D072 | [dBird / Project Safe Flight collision reports](https://dbird.org/) | NYC Audubon | research request | 288 | 79 | 6 | 0 | 53 | 341 | 4 | 6 | 6 | 5.33 |
| D022 | [Transport Canada CADORS occurrence reports](https://wwwapps.tc.gc.ca/saf-sec-sur/2/cadors-screaq/) | Transport Canada | Open Government Licence - Canada | 1355832 | 2 | 1 | 2 | 28538 | 1384370 | 6 | 3 | 7 | 5.33 |
| D089 | [Library of Congress Chronicling America newspapers](https://chroniclingamerica.loc.gov/) | Library of Congress | public domain | 2233 | 15 | phrase not indexed | 8 | 84 | 2317 | 4 | 5 | 7 | 5.33 |
| D094 | [iDigBio natural-history specimen records](https://www.idigbio.org/) | iDigBio | CC0/CC BY | 1342 | 423 | 42 | 1 | 99 | 1441 | 4 | 5 | 7 | 5.33 |
| D073 | [USGS Bird Banding Lab encounters](https://www.sciencebase.gov/) | USGS | US public domain | 1202 | 209 | phrase not indexed | 0 | 0 | 1202 | 4 | 5 | 7 | 5.33 |
| D020 | [USCG marine casualty and pollution (MISLE public)](https://www.dco.uscg.mil/) | US Coast Guard | US public domain | 143181 | 53 | phrase not indexed | 0 | 454 | 143635 | 6 | 3 | 6 | 5.0 |
| D054 | [USGS 'Did You Feel It?' reports](https://earthquake.usgs.gov/data/dyfi/) | USGS | US public domain | 59513 | 14907 | phrase not indexed | 3 | 269 | 59782 | 4 | 3 | 8 | 5.0 |
| D059 | [mPING crowd-sourced precipitation type](https://mping.ou.edu/) | NOAA NSSL | research use | 3009 | 285 | 53 | 1 | 147 | 3156 | 4 | 4 | 7 | 5.0 |
| D095 | [Wikipedia pageviews dumps](https://dumps.wikimedia.org/other/pageviews/) | Wikimedia | CC0 | 1105 | 106 | 17 | 15 | 95 | 1200 | 4 | 5 | 6 | 5.0 |
| D106 | [NUFORC UAP sighting reports](https://nuforc.org/) | NUFORC | site terms | 75 | 2 | phrase not indexed | 0 | 126 | 201 | 2 | 7 | 6 | 5.0 |
| D060 | [Blitzortung community lightning](https://www.blitzortung.org/) | Blitzortung.org | non-commercial, ask | 177 | 2 | phrase not indexed | 0 | 92 | 269 | 4 | 7 | 4 | 5.0 |
| D061 | [NOAA GOES Geostationary Lightning Mapper](https://www.ncei.noaa.gov/) | NOAA | US public domain | 1148 | 47 | 17 | 7 | 10 | 1158 | 4 | 5 | 5 | 4.67 |
| D090 | [London Bills of Mortality transcriptions](https://www.wellcomecollection.org/) | Univ. projects | varies | 4150 | 1190 | 42 | 0 | 4 | 4154 | 3 | 4 | 7 | 4.67 |
| D076 | [iNaturalist research-grade observations](https://www.gbif.org/) | iNaturalist/GBIF | CC BY/CC0 per record | 58272 | 2534 | 347 | 149 | 1461 | 59733 | 4 | 3 | 7 | 4.67 |
| D075 | [eBird basic dataset](https://ebird.org/data/download) | Cornell Lab | custom terms (request) | 28191 | 1219 | 173 | 24 | 1307 | 29498 | 4 | 3 | 6 | 4.33 |
| D092 | [US Life-Saving Service annual reports](https://www.hathitrust.org/) | USCG / HathiTrust | public domain | 2298 | 124 | phrase not indexed | 0 | 8 | 2306 | 3 | 5 | 4 | 4.0 |