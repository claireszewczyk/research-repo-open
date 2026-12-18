# S5 results: retrieval on a named held-out dataset (Getzmann lifespan rest)

**Pre-registered verdict: KILLED.** P1 and P2 both pass, and both pass after Holm. The D-2 key secondary (amplitude residualisation, and joint artifact + amplitude residualisation) also passes. Kill 4a fired, though. The FILE twin, a 5-number summary of each recording file copied to every window and z-scored per person, retrieves eye state as well as UBM does (macro P@5 0.925 vs 0.924). The pre-registered rule says that kills the result. Here is the post-hoc check of which file feature does it (labelled post-hoc; it cannot change the verdict). Almost all of it comes from one number, the mean absolute DC offset over the posterior channels across the whole file. On its own, that number gets P@5 0.929. It is higher in the EO file than the EC file for 95% of people.

Data: ds005385 (Getzmann2024Resting, CC0), ses-1 acq-pre, 300 people drawn by seeded draw stratified across five age bands (60 per band). 13,468 eight-second windows (6,746 EC, 6,722 EO). Eye state is the only label. P2 reference windows come only from ds004148 (40 people, 2,960 windows) and ds003478 (40 people, 1,667 labelled windows). Analysis code sha256 cdae01c9… (D-2 version). All numbers below are from `results/results.json` and `results/tables.md`.

## Primary tests

| test | UBM\* | HAND+ART+AMP | Δ [95% subject-cluster CI] | perm p | Holm p | pass |
|---|---|---|---|---|---|---|
| P1 macro P@5, other-person neighbours | 0.924 | 0.888 | +0.036 [+0.029, +0.043] | 0.001 | 0.002 | yes |
| P2 balanced accuracy, reference labs only | 0.855 | 0.775 | +0.080 [+0.068, +0.094] | 0.001 | 0.002 | yes |

- PERM (UBM architecture, weights shuffled within each tensor, seed 7) gets P1 0.623 and P2 0.656. UBM\* beats it by +0.300 on P1 and +0.200 on P2, so the trained weights matter.
- P1 against the best single hand arm (HAND\* = hand|z, 0.886) is +0.038.
- The label-permutation null for P1 is centred on 0 (sd about 0.003). A global label shuffle gives 0.500 for both arms.
- Per person, UBM\* beats HAA for 220 people, loses for 73 and ties for 7 (sign test p = 1.4e-18).
- Δ does not track how unbalanced a person's EO/EC window counts are (Spearman 0.06).

## Key secondary (D-2, pre-declared before any metric)

Holm across {P1, P2, amp_resid, art_amp_resid}: every adjusted p = 0.004.

| both arms residualised on | Δ [95% CI] | pass |
|---|---|---|
| AMPz (amplitude / line noise; same as S3 `amp_resid` and kill 1) | +0.072 [+0.063, +0.080] | yes |
| ARTz + AMPz jointly (S3 `art_amp_resid`) | +0.074 [+0.064, +0.082] | yes |

P1 and amp_resid both pass. In S3, FRANCE's edge fell from +0.035 to +0.013 under the joint residualisation. Here it grows to +0.074. On this dataset, then, the hand-built arm leans on amplitude and artifact information more than UBM does.

## Kill tests (on P1, comparator HAA)

| kill | value | fired |
|---|---|---|
| 1 AMP residualised | +0.072 [+0.063, +0.080] | no |
| 2a ART\* arm (art\|z) vs UBM\* − 0.01 | 0.833 vs 0.914 | no |
| 2b ART residualised | +0.062 [+0.053, +0.071] | no |
| 3a TIME\* arm | 0.516 | no |
| 3b TIME residualised | +0.037 [+0.030, +0.045] | no |
| **4a FILE\* arm (filep\|z) vs UBM\* − 0.01** | **0.925 vs 0.914** | **yes** |
| 4b FILE residualised | +0.011 [+0.001, +0.021] | no (CI above 0, but Δ is below the +0.03 bar) |
| 5 CSLS / mutual-NN Δ | +0.036 / +0.018 | no |
| 6 leave-one-class-out (EC, EO) | +0.030, +0.041 | no |
| 7 equal count (22 per person per class) | +0.036 | no |
| 8 leave-one-subject-out minimum | +0.034 | no |
| (report) all twins residualised jointly | +0.057 [+0.049, +0.065] | — |

Kill 4b only fires on CI ≤ 0, so it did not fire. Once the five file features are regressed out of both arms, though, UBM's edge drops from +0.036 to +0.011. Both arms also lose most of their score (UBM 0.924 → 0.708, HAA 0.888 → 0.697). The file features overlap heavily with what both methods use to retrieve eye state.

## Post-hoc: what in the FILE twin carries eye state (D-3, not pre-registered)

Macro P@5 with the same metric and the same per-person z:

| features | P@5 |
|---|---|
| all five | 0.925 |
| posterior \|DC offset\| only | **0.929** |
| all but posterior \|DC offset\| | 0.581 |
| log 50/60 Hz line power only | 0.405 |
| log duration only | 0.540 |
| channel count, flat-channel count | 0.500 each (no variation) |

Group level: the EO file has a larger posterior |DC offset| than the EC file for 95.3% of people (median log difference +0.46).

How to read this. Each person's two files are z-scored together. A feature that is constant within a file therefore collapses to +1 for one file and −1 for the other. Any file-level property that differs between EO and EC in a consistent direction becomes a perfect eye-state code. A 3-minute mean DC offset is mostly electrode and amplifier physics, not brain activity. One plausible cause is recording order. Electrode offsets drift as the gel settles, so whichever block came first would carry the larger offset. The pre-registration declared order untestable, because the EDF header times are BIDS-conversion stamps. Eye movements are the other possible source. Large slow eye potentials in EO could shift the posterior mean, though posterior channels are far from the eyes. This test cannot tell those apart. It also has not checked whether UBM itself picks up the offset within each window. That is next test 1.

## Descriptives

- **Scaling (pile = N random other people, 5 seeds):** at 10 people, UBM 0.891 vs HAA 0.826 (Δ +0.066). At 30, Δ is +0.037; at 60, +0.037; at all 299, +0.036. UBM's edge is largest when the reference pile is small and levels off by 30 people.
- **Age bands (group level only):** Δ is +0.029 / +0.033 / +0.031 / +0.040 / +0.046 for the 20s through the 60s. Every band is positive. The 50s and 60s have a slightly bigger edge because HAA drops there.
- **P2 by reference lab:** UBM gets 0.856 from ds004148 alone and 0.842 from ds003478 alone. HAA gets 0.751 and 0.815. ART alone reaches 0.807 overall. A supervised logistic regression on HANDz, trained on the same reference labs, gets 0.864. That is slightly above label-free UBM kNN.
- **Within-Getzmann label transfer (10 grouped folds):** kNN-UBM 0.948, kNN-HAA 0.920, LR-HANDz 0.946, LightGBM-HANDz 0.957. With labels and a trained classifier, the hand features match or beat UBM.
- **Hubness:** UBM\* has the highest hub skew of the main arms (6.76 vs 4.64 for HAA). The CSLS-corrected Δ is unchanged (+0.036). The mutual-NN Δ is smaller but still positive (+0.018).

## Limitations

- Each recording file holds one eye state, so any file-level property is confounded with the label. The design cannot separate brain state from the recording block. Kill 4a was put in for exactly this reason, and it fired.
- True recording order is not in the data.
- Only ses-1 acq-pre was used. The acq-post block (same people, same day, later) was not touched.
- P2 reference labs are only two datasets with 40 people each.
- No medical, age or sex inference was made. Age bands appear only as group-level descriptives of the eye-state contrast.

## Files

`results/results.json` (all numbers), `results/tables.md`, `results/primary.csv`, `kills.csv`, `p1_arms.csv`, `p2_arms.csv`, `results/posthoc_file_twin.json`. The feature caches (380 npz files, 1.2 GB in total) stayed on the session disk. They are too large for the Drive connector's roughly 7 MB, text-only limit, and `code/rerun.sh` rebuilds them from the public S3 bucket.
