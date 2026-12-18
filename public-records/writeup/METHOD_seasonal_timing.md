# The birds didn't care about the storms. The calendar fooled me twice.

I spent a day testing odd ideas against public data, and two of them produced convincing effects that were completely fake. Both were caught by one correction. Here's what happened.

**First idea.** When the sun throws a geomagnetic storm at Earth, migrating birds, which steer partly by the magnetic field, might get confused, fly lower, and get hit by more aircraft. The FAA keeps a record of every reported bird strike since 1990, and the space-weather record goes back even further. So I compared strikes on storm nights with strikes on quiet nights.

**Second idea.** When satellite-mapped wildfire smoke drifts over an airport, birds might lose their bearings in the haze. NOAA maps smoke plumes every day, so I compared strikes at the 100 busiest strike airports on smoky days and clear days.

## The raw numbers looked exciting

| Comparison | Raw ratio | After comparing within the same season | Held-back years, raw | Held-back years, corrected |
|---|---|---|---|---|
| Storm nights vs quiet nights (night strikes, migration months) | 0.90 (1990–2007) | 0.98 | 1.21 (2008–2025) | 1.00 |
| Smoky days vs clear days, 100 airports | 1.61 (2006–2014) | 0.99 | 1.73 (2015–2024) | 1.02 |

- **Smoke.** Strikes were 61% higher on smoke days in the first period and 73% higher in the second. That's a big, consistent effect over two decades and more than 130,000 strikes.
- **Storms.** The raw data showed 21% more strikes on storm nights in recent years, and 10% fewer in the earlier years. Each period on its own looks like a finding.

## Why they were fake

Bird strikes follow the calendar. They peak from July to October, when young birds fledge and migrate south, and again in spring.

- **Smoke follows the same calendar.** Western fire season runs from late summer into autumn, so smoky days were also, mostly, high-migration days. The smoke didn't add birds. The season did.
- **Geomagnetic storms follow a calendar too.** They cluster around the spring and autumn equinoxes, for reasons to do with the tilt of Earth's magnetic field toward the solar wind. Those are also the two migration peaks.
- **Why the storm effect flipped sign.** Which way the fake effect pointed depended on which years' storms happened to fall in busy months. That flip is a warning sign in itself.

The fix was to compare like with like. Instead of all smoky days against all clear days, I compared a smoky day at one airport with clear days at that same airport in the same month of the same year. For storms, I compared storm nights with quiet nights in the same month and week of the year. Once the season is held fixed, both effects collapse to almost exactly nothing, and they stay at nothing in years that were held back and never looked at during the first analysis.

## The lesson

Two things that each follow the seasons will look related even when they have nothing to do with each other. Flu and Christmas shopping, ice cream and drownings, smoke and bird strikes. It's the oldest trap in data analysis, and it still produced numbers that would have made a good headline: "Wildfire smoke raises aircraft bird strikes by 60%."

Three habits caught it.

1. **Write the plan down first.** Both seasonal controls were in my pre-registered plan before I opened the data, so the corrected number was the official one, not a second guess after seeing a result I liked.
2. **Look at the raw number anyway.** The gap between raw and corrected is the size of the trap. If the correction moves an estimate from 1.6 to 1.0, the season was doing all the work.
3. **Hold data back.** Each study kept a block of years untouched until the first analysis was frozen. The corrected results agreed across both blocks. The raw storm result didn't even agree with itself on direction.

None of this means smoke and storms never affect birds. Radar studies suggest geomagnetic disturbance does change how birds migrate. It means that whatever they do, it doesn't show up as more aircraft strikes, at least not by more than about 5% for smoke or 8% for storms. Those are the limits these data can rule out.

---

*Numbers come from two pre-registered analyses of the FAA National Wildlife Strike Database (1990–2025), the GFZ Potsdam Kp geomagnetic index and NOAA Hazard Mapping System smoke polygons (2006–2024). The corrected models are negative-binomial (storms) and Poisson (smoke) regressions with fixed effects for season. The full code and pre-registrations are available on request.*
