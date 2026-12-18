# S3 premortem: skeptics, boring twins, kill tests

Written before the pre-registration hash and before any retrieval metric on real data.

## What a skeptical reviewer would insist on
1. **Beat the hardest label-free handcrafted arm, not a soft one.** S2's dent came from adding artifact features to
   HAND. So the baseline here is HAND+ART+AMP concatenated, each z-scored per recording over all its windows. HARD\* is
   an oracle over three versions picked on the test data per lab and per analysis set: plain concatenation (S2
   posthoc.py), PCA-whitened to 32 and to 64 components. That oracle favours the baseline.
2. **No-Wake as a co-primary with its own bar** (P-NW, +0.02). In S2, Wake was where UBM won most and where artifacts
   live.
3. **New labs only.** No BOAS or Surrey. HMC recordings are from shards W6 never touched (SN026–SN045). ds007181
   nights are the next 20 after W6's 20. EESM19 and both rest labs are new to the project.
4. **Holm across all 8 primary tests**, a label-permutation null (1,000 within-subject permutations, neighbour lists
   fixed) and a bootstrap over subjects. p = max of the two.
5. **PERM must lose**: the UBM − PERM bootstrap CI must sit above 0 in every counted lab.
6. **Predicted numbers in writing**, so a "win" can be compared with what was expected.
7. **No re-selection**: UBM\* (base, per-channel pooled, z per recording, cosine) is frozen from W6/S2.

## What an artifact-hunting signal engineer would insist on
1. **EOG and EMG twins with the real eye channels** where they exist (HMC E1/E2, ds007181 E1/E2, EESM19 EOGr/EOGl).
   ART is a retrieval arm (K-ART a) and is regressed out of BOTH arms (K-ART b).
2. **Amplitude and line noise**: AMP sits inside HARD and is also regressed out of both arms (reported).
3. **Time-of-night / time-in-file twin** (TIME). In rest files, block order is fixed (EC first), so TIME could track
   eye state. CUBA labels only the alternating part, not the 8-minute eyes-closed opening.
4. **Hubness**: CSLS (k = 10) and mutual-NN must keep the sign.
5. **One stage carrying it**: leave-one-class-out plus a per-stage breakdown (is it all N1 or REM?).
6. **One long recording carrying it**: equal count per recording, and leave-one-subject-out.
7. **Same filters for both arms**: UBM input is low-passed at 35 Hz for sleep (W6). HAND sleep is 0.3–35 Hz. ART is
   deliberately NOT low-passed, so it can see 30–45 Hz muscle.
8. **Reference differences across labs**: EESM19's scalp channels are average-referenced in the files and are
   re-referenced to the contralateral mastoid (F4-M1, C3-M2, C4-M1, O2-M1) to match the other labs. HMC's EDF is
   already pre-filtered 0.2–35 Hz. ds005305 is BioSemi CMS/DRL (no fixed reference). Each lab is analysed on its own,
   so a reference difference cannot create a cross-lab confound in the primaries.

## Boring twins (the dull explanations a win must survive)
| twin | what it is | how it is tested |
|---|---|---|
| ART | eye and muscle artifact texture | arm (≥ UBM − 0.01 kills), residualised from both arms (CI ≤ 0 kills); also inside HARD |
| AMP | overall amplitude, line noise | inside HARD; residualised from both arms (reported) |
| TIME | position in the night or file | arm (≥ UBM − 0.01 kills) |
| HUB | a few hub windows that are often neighbours | CSLS and mutual-NN Δ ≤ 0 kills |
| ONE CLASS | a single stage carries it | leave-one-class-out Δ ≤ 0.01 (ALL) or ≤ 0 (NW) kills; per-stage table |
| ONE RECORDING | long nights dominate | equal-count mean Δ < bar kills; LOSO min Δ ≤ 0 kills |
| PERM | any deep architecture does it | UBM − PERM CI must be > 0 |

## Premortem: if this goes wrong, the most likely reasons (ranked)
1. **HARD catches up in sleep without Wake** (the S2 BOAS pattern). P-NW Δ lands at +0.005 to +0.015, below the +0.02
   bar. Most likely failure. That would mean UBM's no-Wake edge is mostly artifact or amplitude information that
   handcrafted features also carry once they're combined.
2. **K-STAGE fires**: dropping N1 or REM takes Δ to ≤ 0, so the win is one stage.
3. **Rest labs are easy for everything** (eyes closed vs open is alpha). HARD and UBM both near ceiling, Δ < 0.03.
   S2 eyes had 0.885 vs 0.947, so there was headroom, but HARD's whitening may close it.
4. **EESM19 loader risk**: NaN channels (bad electrodes set to NaN), average reference, scorer disagreement. Data
   checked at pre-flight; NaNs are set to 0 before features and would show up as an outlier night.
5. **Few subjects per lab** (20 sleep nights): SE ≈ 0.010–0.012, so a true +0.02 no-Wake effect is a coin flip at
   Holm level. That is a power limit, not a flaw, and is written into the power section.
6. **HMC is pre-filtered at 35 Hz in the EDF**: ART's 30–45 Hz band is nearly empty there, so ART is weaker on HMC.
   That makes K-ART easier to pass on HMC; flagged in advance.
7. **CUBA**: 200 Hz, COVID-cohort dataset (only eye labels used), short blocks (15–20 s). Few labelled windows per
   person (about 25). Risk of noisy numbers.

## Kill-test list (pre-registered; see preregistration.md §6)
K-PERM, K-ART (a, b), K-TIME, K-HUB (CSLS, mutual-NN), K-STAGE (leave-one-class-out), K-LEN (equal count),
K-LOSO (leave-one-subject-out), plus per-stage breakdown (reported).
