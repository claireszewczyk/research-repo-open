# Hypothesis card: R3-61 "a human-only sleep probe reads worm sleep"

**Idea #61 from the idea scout** (W = 10, T = M, C = 3, rank score 60).

**Claim.** A sleep-stage probe trained only on human PSG EEG, sitting on frozen Universal Brain Model (UBM small, EEG) features, will call C. elegans whole-brain calcium activity more "NREM-like" (higher P(N2)+P(N3)) in worms in lethargus (developmental sleep) than in pre-lethargus worms, and in starved (sleep-like) than in fasted worms. No worm label trains or tunes anything.

**Why it would matter.** If true beyond the boring explanations, a model trained on human brains carries a notion of "sleep" that is about brain-wide dynamics and is shared across ~600 million years of evolution, not just about EEG band power. It would give worm labs a zero-shot sleep readout and sleep-evolution research a new cross-species bridge.

**How a worm becomes "EEG".** Six neurons (AVAL, AVAR, AIBL, AIBR, VB2, RMED; chosen by coverage) become six electrodes (C3, C4, F3, F4, O1, O2). Their calcium traces are sped up 20x (4 Hz -> 80 Hz) so slow neural dynamics land in the EEG band, scaled robustly per worm, cut into 8-s windows and passed through the UBM processor and encoder.

**Boring twins.** (1) lethargus brains are simply quieter/slower; (2) UBM reads each neuron's spectrum, not coordination; (3) the sleep neuron RIS does the work; (4) the arbitrary neuron-to-electrode map; (5) recording length / normalisation.

**Data.** Nichols 2017 (44 worms; N2 and npr-1, lethargus vs pre-lethargus) as primary; Skora 2018 (12 worms; starved vs fasted) as second set (same lab, different paper and paradigm). Human probe: BOAS (ds005555), 128 nights / 100 people, human-consensus stages.

**Pre-registration:** docs/04_preregistration.md (SHA-256 in docs/00_hashes.txt), deviations in docs/05_deviations.md.
