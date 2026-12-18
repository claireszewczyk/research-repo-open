# Next experiments

Updated after the kill tests (`docs/15_kill_results.md`). The rain finding survives at one site as a sensor effect. These are the experiments that would settle what's left, ordered by how much each one could change the conclusion.

1. **Get the ivy site's maintenance log** from the PhytoNode team, and drop every visit day. If the brain model's lead over scrambled weights disappears too, nothing brain-specific is left.

2. **Get the vineyard channel map** from Chiolerio and colleagues. Their plants include dead stumps. If some channels are on dead wood, compare living and dead channels on the day/night and temperature signals the brain model *did* pick up there. That's a direct test of whether it reads plants or electrodes.

3. **A dummy electrode at an outdoor plant site.** A pair of electrodes in a wet sponge or a dead stick next to living plants, logged on the same hardware through a rainy season. If the dummy gives the same rain AUC, the ivy result is fully an electrode effect.

4. **Expert-labelled human artifacts.** Register for the TUH EEG Artifact Corpus (steps in `docs/13_tuar_access_steps.md`), train a probe on real electrode pops only, and apply it zero-shot to ivy. The synthetic pops (K7) were designed after seeing the ivy data, and the real movement artifacts from AMBER (K13, K14, `docs/19_amber_results.md`) didn't transfer, so electrode pops themselves are still untested on real human data.

5. **A rain gauge with finer timing.** Repeat the timing test at a site with a 1-minute tipping-bucket or optical rain sensor. That would tell whether the jump just before the first recorded tip is drizzle the gauge missed, or a real lead.

6. **More sites from new deployments.** The search found only one other public outdoor dataset with a rain gauge (`docs/11_second_site_search.md`). New open datasets with logged weather and maintenance would make this kind of check routine.

7. **The vineyard day/night and temperature result.** It was exploratory, but the brain model beat both controls there (0.82 vs 0.64 vs 0.70 for day/night). Pre-register it and test it with whole days held out, at both sites, to see whether frozen brain features carry anything useful about plant daily rhythms.

8. **The large model, when released.** Only if items 1 to 3 leave something brain-specific to scale.

The volcano work isn't on this list. Both volcano tests came back as a tie or a null, and nothing since has pointed back to them.
