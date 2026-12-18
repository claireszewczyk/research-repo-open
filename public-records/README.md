# Neglected public datasets: hunt, collisions and five pre-registered tests

**Result.** Nothing survived replication. All five pre-registered studies came back null. Three ran first, and two more (D and E) were swapped in and run overnight to the same standard. The closest call was Study D, where a discovery-period signal missed the corrected threshold by 0.0002 and then vanished in the held-back years. The best of them, geomagnetic storms and aircraft bird strikes, is a tight null that rules out effects bigger than about 8%. It's written up as a short preprint. The checks built into the other two studies worked, so these are real nulls and not broken data joins.

## Deliverables

| What | Where |
|---|---|
| 114-dataset inventory with neglect counts and scores | `inventory/INVENTORY.md`, `inventory/dataset_inventory.csv` |
| 72 hypotheses with scores (64 kept at weirdness ≥ 7, 63 of them collisions) | `hypotheses/HYPOTHESES.md` |
| Novelty search log for the top 15 | `novelty/NOVELTY_LOG.md`, raw `novelty/search_log.jsonl` |
| Five pre-registered plans, timestamped before analysis | `prereg/` |
| Code, results and replication for all five | `code/`, `results/RESULTS.md`, `results/A`–`E/` |
| Preprint-style write-up | `writeup/PREPRINT_geomagnetic_birdstrikes.md` |
| Figures | `figures/` |
| Sources to download by hand | `BY_HAND_CHECKLIST.md` |

## The five studies in one line each

- **A. Power outages × fatal crashes (EAGLE-I × FARS).** When at least 10% of a county loses power, fatal crashes are no more likely to be at traffic signals or to kill pedestrians in the dark. That held for 2015–2018 and again for 2019–2023, though only about 0.2% of fatal crashes happen during such outages, so effects up to about 1.5× can't be ruled out. Police did code far more crashes as happening at a dead signal during outages, which shows the data join worked.
- **B. Geomagnetic storms × bird strikes (Kp × FAA).** Storm nights have the same strike rate as quiet nights, 1990–2007 and 2008–2025. Raw counts without seasonal controls would have shown a 21% "effect".
- **C. Power outages × home medical device reports (EAGLE-I × FDA MAUDE).** Null in 2015–2019. A 2020–2024 bump turned out to be one bed manufacturer batch-filing reports, not outage harm.
- **D. Wikipedia attention × supplement adverse-event reports (pageviews × FDA CAERS).** In 2015–2019, reports rose 48% after a 2.7-fold attention spike, but the corrected p was 0.0502, just over the line. In 2020–2024 the effect was flat (1.02). A textbook case of why the held-back data matters.
- **E. Wildfire smoke × bird strikes (NOAA HMS × FAA).** Smoke days at 100 airports have the same strike rate as clear days in both 2006–2014 (0.99) and 2015–2024 (1.02). The raw comparison shows a fake 61–73% effect from smoke season overlapping fall migration.

## For dinner

I spent a day looking for useful patterns hiding in public data nobody analyses, things like every bird an airplane has hit since 1990 and every county power outage in fifteen-minute steps. I wrote down my exact tests before looking, so I couldn't fool myself. All five ideas died. Solar storms that scramble birds' magnetic sense don't make planes hit more birds, and neither does wildfire smoke, and blackouts don't measurably change which fatal crashes happen, even though police reports clearly show the traffic lights going dark. The most interesting thing was a near-miss. If you skip one seasonal correction, the bird data shows a convincing 21% jump on storm nights. It's completely fake, because storms and migration both peak around the equinoxes. Another idea, that people file more supplement-harm reports after a supplement trends on Wikipedia, looked real in the first five years and then went flat in the next five. The one lead I'd chase is that the FDA's medical device safety reports barely notice even the biggest blackouts, so if someone's oxygen machine stops during a hurricane, that system probably never hears about it.

## Next experiments that would confirm or kill these

1. **Device-safety blind spot (the strongest lead, exploratory so far).** Write a fresh pre-registration. Use the HHS emPOWER county counts of electricity-dependent Medicare beneficiaries to find counties where many people rely on home devices. Then compare outage days there against an outcome that does register harm, such as state emergency-department data, while checking whether MAUDE stays flat. A rise in harm with no rise in MAUDE would confirm the gap.
2. **Bird strikes, second source.** Download the Chicago and Cleveland window-collision files by hand (checklist item 2) and run the same pre-registered model. A null there closes H03/H04. A clear effect there but not in the FAA data would point at reporting noise in the strike database.
3. **Bird strikes, better exposure.** Use local magnetometer data (USGS observatories) and radar-measured migration volume (BirdCast) to test whether storms change birds aloft near airports. That's the mechanism step the count data can't see.
4. **Outages and crashes, more power.** Fatal crashes are too rare. Repeat Study A with all police-reported crashes from states that publish crash-level open data with time and location, using a crash-level outage match instead of a county one. At about 100 times the sample, a 20% effect would be detectable.
5. **H26 scam calls after disasters.** It's still the best untested hypothesis on the list (novel, money-relevant, simple design). It needs the FTC Do Not Call files downloaded by hand (checklist item 1).

6. **Study D with more power.** If attention-driven reporting is worth chasing, use the full CAERS bulk file with ingredient-level matching rather than brand-name text, which roughly multiplies the sample, and pre-register the replication-period design as the new discovery.

## What stopped me, plainly

- **Kaggle.** No counts, as agreed.
- **Blocked automated access.** FTC Do Not Call data, Dryad, SSRN and Google Scholar all refuse automated access, so those pieces are on the by-hand checklist. H26 was swapped for H32 for that reason, before any analysis.
- **Possible prior work.** A 2026 SSRN paper on public-safety effects of US outages may overlap Study A. I couldn't read its abstract automatically.
- **Overnight swaps.** H06 (smoke × workplace injuries) was dropped before any data was touched, because the novelty check found it already published (NBER w32232 and an Oregon workers' compensation study). H08 (smoke × bird strikes) took its place. H54 turned out to have a 2026 near neighbour on prescription drugs, so Study D is framed as an extension.
- **Wikimedia rate limit.** Wikimedia throttles anonymous scripts. I used a generic User-Agent with no personal details and waited out every rate-limit response instead of adding contact details.
- **Raw data storage.** The roughly 10 GB of raw EAGLE-I files were streamed, aggregated and deleted rather than copied to Drive, since figshare hosts them permanently.
