# Premortem: it's the end of the run and the pick failed. Why?

Written before any primary data was downloaded. Ranked by how likely I think each is. Each has a kill test that runs in the same run (IDs refer to `04_preregistration.md`).

| Rank | Most likely reason it failed | Why I think so | Kill test built in |
|---|---|---|---|
| 1 | **It's all delta power.** The probe transfers, but only because NREM has big slow waves in every mammal. Nine handcrafted features, or one delta feature, do as well. | Rodent scorers have used delta/theta ratios for 40 years. Round 1 failed on a HAND tie like this. | P3 (UBM > HAND), K1 (UBM > DELTA), K3 (phase-randomised surrogates) |
| 2 | **It's movement.** Wake windows contain movement artifacts and EMG bleed, and any detector separates them from still sleep. | Mouse EEG screws pick up muscle. The ivy result was an artifact detector in disguise. | K2a/K2b (NREM vs lowest-EMG third of wake), P6 (rat comparison uses only *immobile* windows) |
| 3 | **One lab or one recording style carries it.** Lab_3 has 32 of 92 mice. Per-recording scaling makes recordings with more sleep look different. | Round 1's second site scored 0.49. Pooled numbers hide lab splits. | Per-mouse AUC as the primary metric; K6 (each of 5 labs separately, ≥4/5 required) |
| 4 | **Wrong timescale or wrong pretend position.** Mouse rhythms run faster (theta 6–9 Hz) and the 128 Hz files stop at 64 Hz. The made-up Fp1 coordinate matters more than the signal. | Mouse REM looks like human wake in the spectrum, so REM transfer may simply fail. | K9 (REM read as wake, a pre-registered prediction), K5 (position swap to Oz), K11 (playback-speed sweep), K4 (time reversal) |
| 5 | **The human side is broken.** The forehead patch picks up eye movements, so the human probe's "REM" is really "eyes moving". Mice have no such signal at the skull screw, or the human probe never worked in the first place. | Forehead EEG sits next to the eyes. | S1 (held-out-human sanity check must reach macro AUC ≥ 0.80 or the run is uninterpretable); P4 read alongside K9 |
| (6) | **The stage key is decoded wrong.** I don't have the dataset's code key. | The documentation doesn't state it. | Label-only decoding rule with two hard checks (REM rarest; NREM precedes REM in ≥80% of REM entries); the run stops if either fails |

## What I can't kill tonight

- **A second human training set.** If the forehead patch is a weird source, a scalp set (Sleep-EDF) would show it. physionet.org is blocked here.
- **Expert REM scoring on rats.** The rat set has none. The accelerometer gives sleep-likely vs quiet-wake-likely, not stages.
- **The phantom isn't a mouse.** It shows what the probe does with no brain, but it can't prove what it does with a mouse brain.
