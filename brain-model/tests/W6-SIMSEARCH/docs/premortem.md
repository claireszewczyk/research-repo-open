# Premortem — W6 label-free similarity search

## Boring twins and how each is ruled out
| twin | why it could fake a UBM win | how it's ruled out |
|---|---|---|
| Overall amplitude / amplifier gain | similar loudness → similar embedding, and states differ in amplitude (N3, eyes closed) | AMP twin arm; UBM residualised on AMP must keep Δ ≥ 0.03 (K2); processor removes absolute scale anyway |
| Line noise / recording setup | same rig/session conditions cluster | AMP twin includes line-noise ratio; other-subject rule; z per unit |
| Recording identity (ds004148 one class per file) | same-file neighbours share label | neighbours from the query's subject are excluded entirely |
| Adjacent epochs | neighbouring 30-s epochs share stage | excluded by the other-subject rule |
| Time in session / electrode drift (task order fixed in ds004148) | all subjects' EC files share a session position | z per subject; AMP twin; noted as residual risk for D3/D5 |
| Spectrum alone | UBM may just re-encode band power | HAND* already contains band powers, ratios, Hjorth, coherence; UBM must beat it |
| Hubness | a few hub points that happen to be the majority class inflate P@k | macro averaging over classes; CSLS and mutual-NN rescoring (K4); N5 skew reported |
| Label-balanced normalisation leak | z stats computed on label-capped subsets inflate z arms | z uses all windows of the unit, no labels |
| Selection bias | picking the best UBM of 12 variants on the test data | UBM* chosen on D1 only; D1 does not count; HAND gets the per-dataset oracle |

## Five likeliest reasons this fails (ranked) and kill tests
1. **HAND is simply as good or better at label-free retrieval of spectral states** (sleep, eyes): retrieval of
   slow-rhythm states is basically spectral similarity, which HAND encodes directly. Kill/diagnostic: primary Δ with
   the HAND oracle; per-class Δ.
2. **UBM embeddings are dominated by recording/subject/lab identity** (lab-ID probe 0.78–0.97 before), so raw UBM
   neighbours are "same-setup" not "same-state"; other-subject restriction then leaves noisy neighbours. Diagnostic:
   raw vs z vs zw table; cross-lab retrieval.
3. **Motor imagery L/R and the cognitive tasks are near chance for everyone** (lateralised µ/β is tiny without
   CSP-like supervision), so D4/D5 cannot pass → effectively need 3 of {D2, D3, D5} or fail. Diagnostic: chance
   level from the label-shuffle null; both arms near chance → reported as uninformative.
4. **Hubness / anisotropy of embeddings** makes cosine kNN poor for UBM (high-dimensional token means are known to be
   anisotropic); whitening may fix it, or not. Kill: CSLS, mutual-NN; zw arms included.
5. **A setup artifact makes UBM look good on one dataset** (e.g. amplitude differences between EC and EO files).
   Kill: K2 AMP twin and residualisation; K1 PERM.

Also possible: data problems (truncated files, mislabelled epochs). Pre-flight read every unit's labels; build errors
are logged per unit; any unit dropped is logged in deviations.md.
