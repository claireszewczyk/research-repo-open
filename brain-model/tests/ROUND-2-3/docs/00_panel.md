# What the best people would do that wasn't asked for

The brief asked for a panel of four, made up of a brain-decoding researcher from Meta FAIR who knows what UBM was trained on, an artifact-hunting signal-processing engineer, a skeptical reviewer of foundation-model transfer claims, and a statistician from a replication lab. Each note below ends with what was folded into this round.

## Raw material they'd start from

- **FAIR researcher.** "Start where the model has a fighting chance and the labels don't come from you. UBM saw 113k hours of *human* EEG/MEG, much of it sleep and rest, and no animals. So the cleanest transfer question is a brain state that humans and other mammals share and that experts label independently: sleep. Use expert-scored animal sleep, never a label you derived from the signal." → **Folded in:** the pick uses MSSV, 92 mice scored by 5 labs' own experts.
- **Engineer.** "Get a recording with *no brain in it*. A phantom head, an empty room, a dead electrode. Whatever the model says about that is your artifact floor." → **Folded in:** the phantom-head dataset (ds004784: brain-only, eye, jaw, neck, walking and all-artifact conditions) is a pre-registered danger check.
- **Reviewer.** "Zero-shot, or I don't believe it. Last time the probe was trained on the target site, so it could learn that site's quirks (wet electrodes). Train only on humans, freeze everything, then score the animals." → **Folded in:** the probe never sees a mouse or rat label.
- **Statistician.** "The independent unit is the animal, and above that the lab. The 8-second window doesn't count." → **Folded in:** metrics are averaged per mouse, bootstraps resample mice, and every lab is reported separately.

## Controls they'd insist on

1. **The textbook twin.** Rodent sleep scorers use delta power and EMG. A single delta-power feature trained on the same humans is the bar to beat, ahead of scrambled weights (K1). Scrambled weights (PERM) are a weak control. Beating them is cheap. HAND (9 features) and DELTA (1 feature) are the real bars.
2. **The movement twin.** Wake differs from sleep in movement, and movement makes artifacts. Compare NREM only against *quiet* wake (lowest-EMG third of each mouse's wake windows) (K2). For rats, compare only *immobile* windows with each other (long still bouts vs short still bouts), so movement can't drive it.
3. **The spectrum twin.** Phase-randomised surrogates keep each window's spectrum and destroy its waveform. If the model scores surrogates as well as real data, it is reading spectra, and a spectral feature set should match it (K3).
4. **The montage/position twin.** Declare the mouse electrode at Oz instead of Fp1. If the answer moves a lot, the "transfer" rides on a made-up coordinate (K5).
5. **The time-scale twin.** Mouse rhythms are faster than human ones. Sweep playback speed (×0.5, ×2, ×3) and report where it peaks for UBM and for HAND (K11).
6. **The null.** Shuffle the *human* labels within each person, refit, score the mice, 200 times.
7. **The human sanity check.** If the probe can't stage held-out humans, nothing it says about mice means anything (S1).

## What, other than us, would prove a result is real

- **Independent labels from the five labs' own expert scorers**, none of whom saw our analysis.
- **A second species, lab and device we didn't pick for convenience.** Syngap1 rats on a 32-channel NeuroNexus skull array with an onboard accelerometer (ds006269). The accelerometer is a label made by physics, not by a person or by us.
- **A recording with no brain** (phantom head), where the right answer is known in advance.
- **A timestamped commit of the predictions before the data existed on this machine.** The SHA-256 in `04_preregistration.sha256` and the git log show this.
- **Eventually, someone else rerunning it.** `code/run_all.sh` rebuilds everything from public URLs, so a stranger can run it without asking us anything.

## Things the panel would do that weren't asked for, and what was done here

| Suggestion | Done? |
|---|---|
| Write predicted numbers next to every test, so a miss is visible | Yes, in the pre-registration |
| Add a "danger" ranking for results that could be silently wrong | Yes, in `06_results.md` |
| Use the label sequence, never the signal, to decode the stage code key | Yes (the label-only rule in the pre-registration) |
| Report per-lab numbers even when the pooled result is clean | Yes (K6) |
| Ask the dataset authors for the stage-code key | **Not done.** Not yet asked |
| Re-run with a second human training set (Sleep-EDF on PhysioNet) | **Not done.** physionet.org is blocked here, see `README.md` |
