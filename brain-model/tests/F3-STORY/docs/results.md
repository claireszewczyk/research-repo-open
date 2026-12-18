# F3 results: story-moment matching across people

Run on 2026-12-18. Pre-registration hashed at 02:47Z (docs/00_hashes.txt). The final pre-registered run used `analysis.py prettymouth merlin` with 10k bootstrap resamples and 1000 time shifts. Every deviation is in docs/deviations.md (D1 to D4).

## Data
- Narratives (OpenNeuro ds002345). The raw BOLD was projected to 91k grayordinates with fMRIPrep's own transforms (no SDC, no slice timing).
- **prettymouth** (story 1): 40 people, 64 windows, chance top5 = 0.078.
- **merlin** (story 2): 36 people, 85 windows, chance top5 = 0.059.
- Nobody was excluded for motion (FD > 0.5).
- Narratives was not in UBM's pretraining (docs/pretraining_overlap.md).
- The task: each person's 20-s window has to find the same story moment among other people's windows. Every arm is per-person centred and compared by cosine. There is no training.

## Primary cells (UBM readout frozen on story 1 = `ubm_time`; HAND = best of 3 handcrafted arms)

| Story | Setup | UBM top5 | best HAND top5 | Gap | 95% CI | Holm p | Time-shift p | People positive | Pass? |
|---|---|---|---|---|---|---|---|---|---|
| prettymouth | pairwise | 0.335 | 0.209 (hand_ts) | **+0.126** | 0.117 to 0.137 | <0.001 | 0.001 | 40/40 | yes |
| prettymouth | ISC-average | 0.579 | 0.592 (hand_ts) | −0.014 | −0.057 to 0.029 | 1.0 | 0.92 | 16/40 | no |
| merlin | pairwise | 0.209 | 0.105 (hand_ts) | **+0.103** | 0.095 to 0.112 | <0.001 | 0.001 | 36/36 | yes |
| merlin | ISC-average | 0.325 | 0.345 (hand_ts) | −0.019 | −0.071 to 0.032 | 1.0 | 0.98 | 16/36 | no |

The pairwise cells pass on both stories and the ISC-average cells fail on both. By the pre-registered rule that is **WEAK**.

## Kill tests
| Test | Result | Fires? |
|---|---|---|
| K1 PERM (same architecture, shuffled weights) | ubm_time beats perm_time pairwise by +0.198 (story 1) and +0.122 (story 2) | no |
| K2 auditory cortex removed (26 parcels zeroed) | noaud UBM 0.331 vs best noaud HAND 0.189: +0.142 | no |
| K3 motion / global signal | Both FD-only and GS-only retrieval beat their shift nulls, so the conditional re-run applied. After regressing FD, dFD and GS out of every grayordinate and re-embedding story 1, UBM scores 0.380 vs HAND 0.289: **+0.091** (CI 0.080 to 0.103, 40/40 people). The threshold was +0.03. | no |
| K4 drop the first window and the last 3 | pairwise gap +0.133 (story 1), +0.108 (story 2) | no |
| K5 few people | positive in 100% of people; leave-one-out gaps 0.123 to 0.130 (story 1), 0.101 to 0.106 (story 2) | no |

## All arms (top5; pairwise | ISC-average)
| Arm | prettymouth | merlin |
|---|---|---|
| hand_ts | 0.209 \| 0.592 | 0.105 \| 0.345 |
| hand_ts_pca | 0.187 \| 0.507 | 0.097 \| 0.292 |
| hand_mean | 0.165 \| 0.393 | 0.090 \| 0.197 |
| ubm_pooled | 0.226 \| 0.477 | 0.138 \| 0.267 |
| **ubm_time** | **0.335 \| 0.579** | **0.209 \| 0.325** |
| perm_pooled | 0.113 \| 0.226 | 0.075 \| 0.135 |
| perm_time | 0.137 \| 0.328 | 0.086 \| 0.189 |
| hand_ts_audonly (26 auditory parcels) | 0.285 \| 0.613 | 0.147 \| 0.399 |
| fd_ts / gs_ts | 0.087 / 0.187 (pairwise) | 0.063 / 0.063 (pairwise) |

Secondary results:
- Uncentred cosine gives the same ordering.
- In the few-shot ridge to story time, HAND-ts is best (median error 128 s on story 1 and 179 s on story 2, against 146 and 217 for UBM-time). That task is hard for every arm.

## Exploratory: a stronger boring twin (D4, not in the verdict, logged before it was run)
Full hand_ts averages 379 parcels equally, and its auditory-only subset beats it. So I weighted each parcel by its inter-subject correlation, measured on the **other** story so the weights aren't circular.

| | prettymouth pair | prettymouth ISC | merlin pair | merlin ISC |
|---|---|---|---|---|
| hand_ts | 0.209 | 0.592 | 0.105 | 0.345 |
| hand_ts, ISC-weighted | 0.299 | **0.717** | 0.133 | **0.436** |
| hand_ts, top-50 ISC parcels | 0.314 | 0.699 | 0.144 | 0.428 |
| ubm_time | **0.335** | 0.579 | **0.209** | 0.325 |
| UBM minus ISC-weighted | +0.036 | −0.138 | +0.075 | −0.111 |
| UBM minus top-50 | +0.021 | −0.120 | +0.065 | −0.103 |

Against this twin:
- UBM's pairwise lead shrinks to around the +0.03 margin on prettymouth and holds at about +0.07 on merlin.
- In the ISC-average setup, weighted HAND beats UBM clearly on both stories.
- The weights rank the same areas first in both stories: superior temporal, auditory and language cortex.

## Secondary story: pieman (D5, not in the verdict)
Pieman ran after the verdict, as the pre-registered secondary story (40 people, 39 windows, chance top5 0.128). Its numbers come from `analysis.py prettymouth merlin pieman` (results/results_with_pieman.json). The verdict file is untouched.

| Pieman top5 | UBM (`ubm_time`) | HAND (`hand_ts`) | Gap | 95% CI | People positive |
|---|---|---|---|---|---|
| Pairwise | 0.465 | 0.234 | +0.230 | [0.220, 0.241] | 40/40 |
| ISC-average | 0.665 | 0.585 | +0.081 | [0.028, 0.135] | 24/40 |

- The ISC-average gap has bootstrap p 0.001 and time-shift p 0.028. This is the only story where UBM wins that setup.
- K1 (shuffled weights) +0.263, K4 (edge trim) +0.257 pairwise, and K5 (every person positive, leave-one-out 0.227 to 0.234) are all clean. K3 triggered here too (fd and gs shift p 0.005). I didn't re-embed pieman with motion and GS regressed out.
- **Against the D4 weighted twin** (weights from the mean parcel ISC of prettymouth and merlin, so pieman's own data aren't used; results/explore_weighted_pieman.json):

| Pieman top5 | Pairwise | ISC-average |
|---|---|---|
| ISC-weighted HAND | 0.290 | 0.671 |
| Top-50-ISC HAND | 0.314 | 0.656 |
| UBM minus ISC-weighted | +0.175 [0.158, 0.192] | −0.006 [−0.066, +0.058] |
| UBM minus top-50 | +0.151 [0.133, 0.170] | +0.010 [−0.049, +0.072] |

- So on pieman UBM's pairwise lead survives the stronger twin by a wide margin, and its ISC-average win disappears against it.
- Pieman is the shortest story (about 7 minutes), so its 39 windows are fewer and easier than the main stories'.

## What this means
- Frozen UBM-fMRI embeddings help when one noisy person's 20-s window has to find another single person's matching window. They help beyond equal-weight parcels, beyond shuffled weights, without auditory cortex, and after motion and global-signal regression.
- They don't help once the comparison is against the average of many people. Averaging removes the noise that UBM was cleaning up, and a plain parcel feature then carries as much story information or more.
- Much of the pairwise gain, though not all of it, is reproduced by simply weighting the parcels that track stories. So the best reading is "UBM is a decent per-person denoiser and area weighter for naturalistic fMRI", not "UBM finds story content that parcels miss".

## Predictions vs outcome
| | Predicted | Observed (story 1 / story 2) |
|---|---|---|
| Verdict | NULL 60%, WEAK 25% | WEAK |
| HAND-ts pairwise top5 | 0.25 to 0.40 | 0.209 / 0.105 (lower) |
| UBM-time pairwise | 0.20 to 0.35 | 0.335 / 0.209 |
| UBM-pooled pairwise | 0.12 to 0.20 | 0.226 / 0.138 |
| PERM pairwise | 0.08 to 0.15 | 0.137 / 0.086 |
| ISC-average HAND | 0.75 to 0.95 | 0.592 / 0.345 (much lower) |

I overestimated how easy the task is overall, especially in the ISC-average setup. My raw-BOLD projection (no SDC, no slice timing) is probably noisier than a full fMRIPrep CIFTI, and that may favour a denoiser like UBM. That is a caveat on how far this result generalises.

## Caveats
- A home-made projection: the raw BOLD was projected with fMRIPrep's transforms, not the official CIFTI outputs. Geometry checks passed (99% of cortex points in the ribbon). An extra 1.5% noise could still flatter UBM in the pairwise cells.
- The verdict rests on two stories. Pieman (secondary) agrees with them, as reported above.
- The small encoder only. The base encoder was too slow on 4 CPUs.
- People don't overlap between prettymouth and merlin. Within a story, the same people are queries and candidates, but a person is never matched against themself.
