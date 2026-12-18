# Premortem, skeptic's demands and boring twins: W5 light fine-tuning sleep

Written before any real-label training, alongside the pre-registration.

## Skeptic's demands

1. **"You fine-tuned, so of course it fits better."** Only held-out data counts. Setting B scores labs the model
   never saw in training, validation, early stopping, model choice or stacking. The stack weight is chosen on
   validation nights from the training labs only.
2. **"Fine-tuning just learned the lab."** Leave-one-lab-out makes lab fitting useless for the primary test, and
   S3 measures how much lab identity the fine-tuned features carry vs frozen UBM and HAND.
3. **"Any trained net would do."** The scratch CNN twin has the same trainable-parameter count, the same windows,
   schedule, early stopping and seeds (K2).
4. **"Pretraining doesn't matter, the architecture does."** The PERM-start twin fine-tunes the same block from
   scrambled weights, with scrambled frozen lower blocks too (K1).
5. **"The expert baseline was weak."** GBM-HAND is tuned (4-point grid on validation kappa) on W3's 390 HAND +
   HANDz + context features, which beat everything in W3 and W5.
6. **"The stack can only help."** It can: w = 0 is GBM alone, so a gain needs the validation split to pick w > 0
   and the choice to transfer to a new lab. A stack that over-trusts the net loses kappa on test.
7. **"One lucky seed."** Three seeds per arm, and K5 requires the gain in each seed.
8. **"One lab did it."** K3 drops each lab in turn. W3's only positive lab was HMC, and only its 128-Hz half (K4).
9. **"Kappa on a stage-balanced sample isn't the real task."** True: it weights N1 and N3 up. Same epochs for
   every arm, so contrasts are fair; absolute kappas aren't comparable with W3.

## Boring twins (the dullest explanation for a win, and how it is ruled out)

| twin | would look like | ruled out by |
|---|---|---|
| any trained 450k-param net on these windows | FT ≈ CNN, CNN+GBM ≈ FT+GBM | K2 / H3 |
| architecture, not pretraining | FT ≈ PERM-FT | K1 / H2 |
| a second model to average with (ensembling) | every net's stack gains similarly | K1, K2 compare stacked twins |
| lab amplitude / filter fingerprint | gain only within lab, lab-ID up | setting B primary; S3 |
| HMC 128-Hz hardware quirk | gain only in HMC-128 | K4 |
| seed luck | sign flips across seeds | K5 |
| stage prevalence | gain only from class balance | balanced sampling is shared by every arm; class-weighted losses everywhere |

## Premortem: "it's six months later and this result was wrong. Why?"

- **The stack picked w by noise.** Validation is ~20% of nights; w could swing. Mitigation: ties go to smaller w;
  we report the chosen w per fold and seed.
- **Early stopping on mixed-lab validation favoured the majority lab.** Reported as a limit; validation draws
  20% of nights from each training lab.
- **Caching broke equivalence.** Guarded: the cache step asserts the cached tail reproduces the encoder's output
  tokens (max abs error < 1e-3 relative).
- **HAND context features leak labels.** They are label-free (night medians over all scored epochs).
- **Selection by stage changes what HANDz sees.** HANDz uses all scored epochs of the night, not the sample.
- **Leak of the held-out lab.** Asserted in `data.splits()`: no held-out-lab night in train or validation.
- **CPU budget forces cuts mid-way.** The fallback rule is fixed in the pre-registration and any cut is logged.
- **OOM restarts.** Every training epoch is checkpointed and runs resume; features are cached per night.

## Kill tests (copied from the pre-registration)

K1 PERM twin matches · K2 scratch CNN matches · K3 one lab carries it · K4 HMC-128 artefact · K5 gain
vanishes in any of 3 seeds. Any one firing on a significant H1 makes the verdict KILLED.
