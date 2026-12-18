# 01 · The idea (R3-80, with #99 folded in as its kill test)

**Claim tested.** In awake people, the 2 s after a single TMS pulse read as more N2/N3-like (a TMS-evoked K-complex) to a
sleep probe trained only on human sleep EEG, using frozen Universal Brain Model (UBM, small/eeg) features, compared with
the 2 s before the pulse. The shift should be larger than what delta power, evoked amplitude (HAND features) or a
scrambled-weight encoder (PERM) gives, and should not appear for a coil click with no cortical stimulation (#99).

**Why it could be interesting.** Sleep slow waves / K-complexes are bistable cortical down-states. TMS in awake people
evokes a large slow response that, in sleep, becomes a full down-state. If a probe that has only ever seen natural sleep
calls the awake post-TMS period "N2", the encoder has learned something about the cortical state, not just about delta.

**Ideas file rows.** #80 (W=8, T=H, score 48, eligible) and #99 (coil click alone gives the same call; not eligible on
its own, folded into #80 as kill test P3/K2).

**Scope rules.** Public, consented, de-identified CC0 data only; no diagnosis claims; CPU only; UBM weights CC BY-NC,
non-commercial research use.
