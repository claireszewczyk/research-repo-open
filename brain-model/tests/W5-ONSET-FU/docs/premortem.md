# Premortem and boring twins (written before any result)

The W4 premortem (skeptic's demands 1-9, boring twins T1-T8, kill tests K1-K6) is carried over unchanged; see `W4 sleep onset base/docs/premortem.md`. Below are only the additions for this follow-up.

## New ways this could fool me
1. **Grid-shopping.** A wider C grid is a second look at ds007181. Guard: the grid is fixed here (15 values, 1e-4 to 1e3), applied to every logistic arm in every dataset, and never widened again even if C hits an edge.
2. **Surrey is small (19 nights).** A shuffled-label null with few nights is wide; a real +0.01-0.02 may not clear it. A pass in Surrey is therefore strong evidence, a fail is weak evidence. Reported as such.
3. **Surrey EEG is 128 Hz.** Above 64 Hz there is no EEG; UBM's processor upsamples to 200 Hz. HAND's gamma band (30-45 Hz) is inside the band. The EMG is 256 Hz, so the EMG features (10-100 Hz) are valid. Constant within the lab.
4. **Surrey's EDF and profile clocks.** If the profile were offset by an epoch, N1 labels would be misaligned and every model would suffer, UBM and HAND alike. Guard: the loader follows W4 UBMz (which checked the offset); the first epoch onset is 11 s on the plumbing night.
5. **The GBM-HAND baseline is a straw man if under-tuned, or overfits with few nights.** Guard: a fixed 4-point grid with inner night-grouped CV, early stopping, and HAND+HANDz (raw and z-scored) as inputs, so the boosted model can use level and level-free information.
6. **PCA-32 might throw away the UBM information that matters.** If so, Family B underestimates UBM. Guard: the best-vs-best descriptive (linear base+HANDz vs GBM-HAND) uses all 768 dimensions.
7. **Two families, three datasets, many arms.** Guard: one contrast per family per dataset, Holm over the two primary datasets within each family, HMC outside all families, secondaries Holm over 6, everything else descriptive.
8. **W4's selection keeps all W epochs**, not 150 (the code adds all W/N1 epochs; the 150 cap applies only to the 5-stage sample). Reused unchanged; noted so nobody reads W4's text literally.

## Kill tests
K1-K6 exactly as in W4 (see the preregistration), with Surrey's eye-adjacent channels = F3, F4.
