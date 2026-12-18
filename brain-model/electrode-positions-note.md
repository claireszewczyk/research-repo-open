# Methods note. Made-up electrode positions can make a brain model look like it understands animals


## The problem

UBM wants a 3D position on a human scalp for every input channel. When the signal isn't from a human scalp (a mouse electrode, a muscle sensor, a plant, a seismometer, a worm neuron), someone has to invent that position. Nobody reports it as a parameter, and it isn't a neutral choice.

## What we measured

| Setting | What changed | How much the result moved | Source |
|---|---|---|---|
| Human sleep probe applied zero-shot to 92 mice | Mouse electrode declared at Oz instead of Fp1 | NREM vs wake AUC 0.42 to 0.86 | R2-38 |
| Same, with humans and mice declared at the same position | 8 positions | NREM vs wake 0.198 to 0.703; REM vs NREM 0.473 to 0.864; share of windows called "wake" 52% to 99% | R3-POSITION, Q3 |
| Probe trained and tested on mice at one position | 8 positions | NREM vs wake 0.897 to 0.928 (range 0.031). UBM's lead over handcrafted features is +0.015 to +0.027, and flips to −0.004 at Pz | R3-POSITION, Q1 |
| Mouse muscle (EMG) channel fed in as "EEG", trained and tested at one position | 8 positions | NREM vs wake range 0.026; REM vs NREM range 0.040 with two flips against handcrafted | R3-POSITION, Q2 |
| Same network with scrambled weights | 8 positions | 0.882 to 0.887, flat | R3-POSITION |
| Worm neurons mapped to electrodes | Different neuron-to-electrode mappings | up to 0.31 | R3-61 |
| Ivy plant rain detection, trained and tested at one site | 8 positions | 0.9435 to 0.9479 (range 0.004); lead over handcrafted holds at all 8 | R1-IVY-POSITION |
| Earthquake P waves | Moving the vertical channel from Cz to C3, or permuting positions | under 1% of the error (up to 4% on three-component data) | R3-12 |

## What it means

1. Zero-shot transfer across species or signal types is where the danger lives. A swing of 0.4 to 0.5 AUC can turn a below-chance result into one that looks like a discovery.
2. When the probe is trained and tested in the same domain, the swing is small (0.004 to 0.04). That's still enough to flip a claim that UBM beats handcrafted features, because those leads are also small (0.01 to 0.03 on mice).
3. The swing comes from what the model learned. Scrambled weights don't move.

## Recommendation for anyone doing this

Treat the declared position as a hyperparameter. Pre-register a sweep over several positions, report the full range, and only claim a result that holds at every position, or at a position fixed before seeing any data. Run the same sweep for the scrambled-weight control.

Numbers here are from frozen UBM-small (weights CC BY-NC 4.0, Banville et al. 2026), used for non-commercial research.
