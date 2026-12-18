# F3: skeptic's demands, boring twins, premortem

Written 2026-12-18 ~02:45 UTC, before any retrieval was run on real data.

## 1. What a skeptical naturalistic-fMRI reviewer would insist on (and how it is folded in)

| Demand | Folded in as |
|---|---|
| Use the field's real baseline: inter-subject pattern similarity on the full parcel time series, and the leave-one-out ISC average (Chen et al. 2017 "time-segment matching"; Nastase 2019). | HAND-ts (379 parcels × 20 s, flattened) is the primary comparator, in both the pairwise and the ISC-average setup. The HAND comparator in each story/setup is the **best of three HAND arms**, chosen after the fact (oracle, favours HAND). |
| Stimulus alignment must come from the timing files, not from assumptions; jitter in onsets must not differ between arms. | Every window is locked to the `story` onset in each person's events.tsv, at 1 Hz by linear interpolation, and both arms read exactly the same 20 interpolated samples. |
| Scanner onset, drift and the story's first seconds dominate ISC; remove them. | First 20 s of story dropped in the primary; K4 re-runs with first and last 30 s dropped. Linear detrend per run. |
| Auditory cortex follows the sound envelope; story-moment matching could be pure acoustics. | K2: an auditory-only HAND arm is reported, and the UBM-vs-HAND gap is recomputed with all 26 auditory parcels removed from both arms (zeroed in UBM's input and dropped from its readout). |
| Motion (laughter, swallowing) and global signal can be stimulus-locked. | K3: FD and global-signal time courses are themselves used as retrieval features; if they retrieve above their null, the analysis is redone with them regressed out. |
| Report subject exclusions mechanically, and do not let a few people drive it. | Exclusion rule fixed below; K5 per-person sign test and leave-one-person-out. |
| The preprocessing is non-standard (Narratives' preprocessed BOLD is not on S3). Prove the projection is sane. | Geometry checks (cortex points 99% inside the subject's ribbon; MNI6 warp moves subcortex from 53% out-of-brain to 0.3%) and an auditory ISC check on an unused story (slumlordreach), documented in results/. Both arms are built from the *same* projected data, so any projection error hurts both. |
| Many arms and readouts invite cherry-picking. | UBM readout is selected on story 1 by a fixed rule and frozen for story 2; PERM must be beaten on the *same* readout; Holm over the 4 primary comparisons. |
| Retrieval within one dataset may ride on dataset/subject fingerprints. | All candidates are other people from the same study and scanner, so a lab fingerprint cannot help pick the right *moment*; a per-person fingerprint is removed by per-person centring of every arm (label-free, all windows of that person). Reported as a limitation both ways: it also means nothing here tests cross-lab transfer. |

## 2. Boring twins and how each is ruled out

1. **Acoustic envelope / word rate drives everything** (auditory cortex just follows loudness). Ruled out if UBM's gain over HAND survives removing all auditory parcels from both arms (K2), and reported next to an auditory-only HAND arm. (A stimulus-only envelope arm would be identical for every listener and so uninformative for cross-person retrieval; not run.)
2. **UBM's gain is architecture, not pretraining.** PERM (same network, weights shuffled within each tensor) on the same readout (K1).
3. **Shared motion or global signal locked to the story** (e.g. laughter at jokes). FD-only and GS-only retrieval arms (K3); if either is above its time-shift null, re-run the primary after regressing FD, its derivative and GS out of every grayordinate (conditional).
4. **Onset or drift artifact.** Windows are aligned to story time, not scan time, and every person's run has the same structure, so slow drift is shared across people at the same story time and could create "matches". Linear detrend; K4 drops the first and last 30 s.
5. **Dimensionality / normalisation artefact** (cosine on a 7,580-d noisy vector is handicapped vs a 384-d embedding). HAND-ts-PCA (PCA fitted on the OTHER stories) and HAND-mean (379-d) are HAND arms; the best HAND arm is used.
6. **Run length or onset leakage.** Features contain only brain data; window times come from events.tsv, and no feature encodes scan time or run length. Per-run z-scoring uses the whole run.
7. **A few people / one story.** K5 and the two-story requirement.
8. **Temporal smoothness of the embedding** (UBM may simply blur, making adjacent windows similar, which can inflate ±1 tolerance but *hurts* exact top-k). The exact-window metric is primary; ±1 is secondary only.

## 3. Premortem: how this test could fail or fool us

| Failure | Kill test / check | Fires when |
|---|---|---|
| UBM ≈ scrambled UBM | K1 | best-UBM − PERM (same readout) top-5 ≤ 0, or bootstrap p ≥ 0.05, on either primary story (pairwise setup) |
| Gain is acoustic | K2 (story 1; story 2 if CPU allows) | UBM-noaud − best HAND-noaud (top-5, pairwise) ≤ 0 |
| Gain is motion / GS | K3 | FD- or GS-retrieval beats its time-shift null (p < 0.05) **and** the primary gap falls below +0.03 after regression |
| Gain is onset/drift | K4 | gap with first+last 30 s dropped changes sign or falls below half the margin (0.015) |
| A few people | K5 | gap positive in < 60% of query people, or dropping any single person flips the sign |
| Projection broken | sanity | auditory ISC not above the shifted control on the unused story (passed: 0.18–0.24 vs −0.03) |
| Ceiling in ISC-average | rule | if best HAND top-5 ≥ 0.90 in a story/setup, that comparison uses top-1 instead (mechanical) |
| Not enough power | power note in prereg | — |
| CPU runs out | order of work | primary story first, then replication; third story and UBM-base only if time remains |

Predicted outcome (written now): HAND-ts is a strong baseline for this exact task; UBM-pooled (one 384-d vector per 20 s) throws away within-window timing, so it should lose. UBM-time (10 × 384) could tie. My prior: NULL 60%, WEAK 25%, STRONG 10%, KILLED 5%.
