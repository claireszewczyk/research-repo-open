# Vanishing ponds · 22 December 2026

Protecting ten ponds that connected other ponds kept a larger group linked on average than protecting ten shaded ponds. Clustering narrowed this advantage in the primary simulation. The mean paired difference was −5.715 percentage points (95% bootstrap interval −7.760 to −3.635, median −5.5). The interval met the locked prediction. These are model results for 200 synthetic maps, not evidence of animal movement or conservation effectiveness.

| Threat pattern | Bridge | Shade | Random | Bridge minus shade |
|---|---:|---:|---:|---:|
| Clustered | 56.445 | 47.280 | 48.145 | 9.165 |
| Shuffled distances | 54.175 | 39.295 | 40.920 | 14.880 |

Cells are means out of 100 original ponds in the largest surviving group. Bridge protection did better in absolute terms under clustering, but shade gained more. In the clustered condition, 5.33 of ten bridge picks versus 2.84 shade picks faced loss. Of the ten protected ponds, 0.235 bridge and 1.415 shade picks had no surviving neighbor on average. Equal budgets did not rescue equal numbers.

## Where the finding changed

Removing shade’s direct effect on risk gave −6.085 points. Wrapping the edges gave −2.745, two drought centers −3.410 and shortening the link radius to 0.12 gave −7.855. At radius 0.18 the effect reversed to +1.820. Bridge protection still led shade in both settings. These are descriptive sensitivity checks. The result depends on how far a link can reach.

## Audit

The lock ZIP SHA-256 is 9871a685eef2d1cf26c9aa8924bec25a3668677c72d1b41cf4148985ff675b24. No changes to the locked code. One run produced 7,200 records. Run python3 summarize.py against maps.csv and primary.txt to recalculate the contrasts and bootstrap without generating new maps. summary.csv contains means and medians for all metrics. The bootstrap describes map sampling uncertainty under fixed assumptions. It does not capture uncertainty about the model itself.
