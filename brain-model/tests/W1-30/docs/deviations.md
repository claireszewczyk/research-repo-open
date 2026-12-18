# Deviations from docs/preregistration.md

Each entry was written **before any model output on real battery data was computed or looked at**, unless the entry says otherwise. Pre-registration SHA-256: `e087ccb7da38a6cf9ca43a09debf33dd74d365c0e8b6c444a262848f0d083b73` (committed 02:18 UTC).

## D1. Verdict-rule ambiguity (written 02:33 UTC, before results)
Section 7 says both "WEAK … also if only H1 or H2 holds (within-lab only)" and "NULL: H3 not significant". These conflict when H3 fails but H1 or H2 holds. Resolution: the cross-lab question decides the headline. Such a case is reported as **"NULL across labs; WEAK within lab"**. This is the stricter reading.

## D2. Aalborg SOH label: wrong discharge picked by the parser (written 02:32 UTC, before results)
The pre-registration (section 2) said Aalborg capacity is "the first C/4 constant-current discharge". The data QC, which looked at labels against round only, with no model involved, showed this is wrong for this protocol. Each checkup starts by discharging at C/4 from **whatever charge state the cell arrived at from the forklift ageing**. That first discharge measures leftover charge, not capacity.

The symptoms: SOH jumped from 1.00 at Round00 to 0.75 at Round01, while the C/2 charge duration fell only 3%, and a few rounds showed SOH of 0.8–0.97 in the middle of a decline. The checkup's actual capacity measurement is the C/4 discharge that **follows the first full C/4 charge** (to 3.65 V plus CV). The label is now that discharge.

After the fix, SOH falls smoothly in all three cells: 1.00 to 0.78, 0.82 and 0.84 over 50–58 rounds. Q0 = 190.7, 189.5 and 189.3 Ah, and one more Cell2 round is kept (56 instead of 55). The input window (the first C/2 charge from empty) is unchanged. This was a bug fix to match the pre-registered intent ("capacity"), made before any probe was fit.

## D3. Things the pre-registration didn't pin down, fixed here before results (02:33 UTC)
- **HUST DUR** is the time span of all charge steps in the cycle: the 5C CC step plus the 1C CC-CV step, from the first charge sample to the last.
- **Aalborg DUR** is from the start of the CC charge run to the last sample before current drops below 0.5 A, so CC plus CV.
- **Dropped HUST windows (main band).**
  - Cycles where the 5C step stops before q = 0.60 have no main-band window. This happens only late in life: 52% of SOH < 0.80 cycles are kept, 96% at 0.80–0.85, and 100% above that.
  - So the main-band HUST training set under-samples the weakest cycles. Aalborg's SOH floor (0.78) sits inside HUST's kept range (0.73–1.02).
  - Totals: 13,566 main windows out of 14,427 sampled cycles from 76 cells. The K2 band [0.05, 0.45] keeps more of the late-life cycles.
- **Aalborg SOH range.** 0.78–1.00, so the AUC for SOH < 0.90 has both classes in Aalborg.
- **Clusters for the Aalborg block bootstrap:** cell × floor(round/6), which gives 28 clusters.

## D4. Engineering only: faster ridge refits (written 02:58 UTC, before any results were read)
The first full analysis run was stopped during the shuffled-label null because it was too slow, recomputing the same projections for every alpha. Its partial log said only "primary done". No numbers were printed or opened. The ridge code now computes all 8 alphas in one matrix product and caches the test-set projections. The maths is identical: same SVD ridge, same alpha grid, same inner GroupKFold, same seeds. The full analysis was then rerun from scratch.

## D5. Reporting fix after results: K4 median (written 03:10 UTC, after the first full results)
K4's "median within-cell partial ρ" came out NaN because a few HUST cells have a degenerate within-cell partial correlation: after removing cycle rank, SOH or the prediction has no remaining variance. The code now uses nan-aware median and mean and reports how many cells are undefined. K4 is diagnostic only, not part of the verdict, and nothing else changed. The full analysis was rerun so every JSON comes from the same code.
