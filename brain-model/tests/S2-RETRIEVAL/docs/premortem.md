# S2 premortem: skeptics, boring twins, failure modes

Written before any retrieval metric on real data.

## 1. What two skeptics insist on (and how it is folded in)

**Skeptical reviewer of foundation-model claims**
- *No re-selection.* W6's winning variant (UBM-base, per-channel pooled, z per recording, cosine) is frozen and is the
  only UBM arm that counts. No size, pooling, transform or k is chosen on the new data.
- *Fresh data.* Three labs never used in W6: BOAS ds005555, Surrey ds005207, Arizona ds003478.
- *Best baseline, chosen with hindsight.* HAND gets an oracle: the best of {HAND raw, HANDz, whitened HANDz} per lab
  and per analysis (P1 and P2 separately), picked on the test data itself. This favours HAND.
- *Scrambled-weight control.* PERM and PERMz (weights permuted within each tensor, seed 7) through the same pipeline.
- *Real null.* 1,000-rep within-subject label permutation with neighbour lists fixed, plus a subject bootstrap.
  Multiple testing: one Holm family of 8 primary tests.
- *Pre-registered numbers.* Predictions written below and hashed.

**Artifact-hunting signal engineer**
- *Amplitude and line noise.* Residualise BOTH arms on the same per-window RMS and 50/60 Hz line-noise ratio per
  channel (P3, symmetric, the fix for W6's lopsided K2).
- *Eye and muscle texture.* A dedicated artifact twin (ART): frontal 0.3-2 Hz power (absolute and relative),
  30-45 Hz power, 20-30 Hz power, kurtosis and max step per channel, plus EOG-channel power and kurtosis. Used as its
  own retrieval arm and as a residualisation control on both arms.
- *Wake is where artifacts live.* P2 drops Wake from both queries and pile.
- *Same input for both arms.* HAND and UBM see the same EEG channels (sleep: F4, C3, C4, O2; eyes: 19 10-20
  channels), the same time span, and never EOG/EMG. EOG enters only the ART twin.
- *Per-recording normalisation must be label-free.* z statistics use every window of the recording, including
  unscored epochs and inter-block windows. Never class-capped.
- *Timing.* A TIME twin (time since start, fraction of recording). In ds003478 the block order is counterbalanced
  (OCCOCO / COOCOC), so time alone partly predicts eye state: a real twin.
- *Recording length / epoch count.* Equal-count subsampling and a per-subject Δ vs window-count correlation.
- *One recording at a time.* The UBM processor sees one whole recording; no concatenation.

## 2. Boring twins and how each is ruled out

| twin | what it would mean | how it is ruled out (pre-registered) |
|---|---|---|
| PERM / PERMz | architecture + normalisation, not learned weights | UBM* − PERM* bootstrap CI lower bound > 0 in every passing lab |
| AMP (RMS + line noise) | "similar" = same loudness or same mains pickup | P3: both arms residualised on AMP; Δ must stay ≥ +0.03 and significant |
| ART (EOG/EMG-like) | UBM recognises eye/muscle artifact texture | KILL if ART* P@5 ≥ UBM* − 0.01, or if Δ after residualising both arms on ART has CI lower bound ≤ 0 |
| Wake-only gain | artifacts again | P2 (no-Wake) co-primary; must be > 0 and Holm-significant in ≥ 1 sleep lab |
| TIME | neighbours share position in the night / block order | KILL if TIME* P@5 ≥ UBM* − 0.01 |
| Hubness | a few hub points inflate kNN precision | KILL if CSLS (k = 10) Δ ≤ 0 or mutual-NN Δ ≤ 0 |
| One stage carries it | single-class artifact | KILL if any leave-one-class-out Δ ≤ 0.01 |
| Recording length / count | longer nights = more neighbours | KILL if Δ with equal windows per unit (mean of 5 subsamples) < 0.03 |
| One lab carries it | lab-specific quirk | pass needs 2 of 3 labs |
| Label leakage via z | class-balanced normalisation | z from all windows of a recording, labels never read (code review in build.py/analyze.py) |

## 3. Premortem: five likeliest reasons this fails, ranked

1. **The sleep gain is a Wake artifact gain (P2 fails).** W6: without Wake, ds007181 gave only +0.014.
   *Kill test:* P2 must be > 0 and Holm-significant in ≥ 1 sleep lab; ART-residualised P2 is reported.
   Likelihood: high. My prediction is that P2 is positive but small and fails Holm in at least one lab.
2. **The ART twin explains the gain** (UBM ≈ a better eye/muscle detector). *Kill test:* ART arm and ART
   residualisation (both arms). Likelihood: moderate; W6 low-passed at 35 Hz so true EMG is mostly gone, but
   EOG-like slow frontal activity is not.
3. **The eyes result does not travel.** ds004148 had EO and EC in separate files; ds003478 has them as 1-min
   blocks within one file. If UBM's eyes win came from file-level drift, it vanishes here. *Kill test:* P1/P3 on
   ds003478 with TIME twin. Likelihood: moderate.
4. **HAND catches up on new labs.** The oracle HAND variant may simply be better matched to BOAS/Surrey montage
   and filters. *Kill test:* P1 itself. Likelihood: moderate.
5. **Hubness or recording-length artefact.** UBM had twice the hub skew in W6. *Kill test:* CSLS, mutual-NN,
   equal-count subsampling. Likelihood: low (W6 survived CSLS).

Also possible but lower: Surrey has only 19 nights (low power; SE of Δ maybe ~0.012); Surrey and EESM19 share an
author group (EESM19 is not used, so no issue).
