# Claim-Checker pilot: Many Labs 1 (public, CC0)

Source: Klein et al. (2014), "Investigating Variation in Replicability: A Many Labs Replication Project", OSF project wx7ck.
- Raw data: Data/Tab.delimited.Cleaned.dataset.WITH.variable.values.dat inside Datasets.zip (OSF pqf9r), SHA-256 of Datasets.zip c0d2ce04e3ea405baf5a2400e3d65bb71805e9d8a123ba7a71685f73bc4f3ff5. Released under CC0.
- Published values: ML-_Summary_Statistics.xlsx (OSF rn4ue), SHA-256 a3186e7d2b5baa32b048afa8aef75fd8095474a4bf70ce7e533abf28e0353ff3.

What this pilot checks: the published counts for two effects (gain/loss framing, and question-order reciprocity), re-expressed as percentages per site and overall, recomputed from the raw participant rows.

Data minimisation: the sources keep only three fields per participant row, namely site@condition, whether the person answered, and their answer. No demographics, IDs, dates or free text.

Coding (from the ML1 codebook): gainlossgroup 0 = loss frame ("people will die"), 1 = gain frame; gainlossDV 1 = chose the exact-outcome program. reciprocitygroup 0 = US question asked second, 1 = asked first; reciprocityus 1 = Yes.
Rules: eligible = answered the item; hit = chose exact outcome or answered Yes; 1 decimal place, rounded once.
