# Premortem (final, written before any real fit)

## What two reviewers would insist on (folded into the preregistration)
- **Skeptical foundation-model reviewer:** PERMz for every UBM arm; a same-width random-projection twin of
  HANDz (so "more z-scored columns" can't pass as "UBM"); a linear and a tree probe, with the primary probe
  chosen on one lab and frozen; people held out, never windows; a shuffled-label null; Holm; nulls reported first.
- **Artefact-hunting signal engineer:** z statistics from ALL epochs of a recording, label-blind (the W4
  recipe leaked); one recording at a time, never concatenated; a time-of-night twin; EOG/EMG kept out of the
  primary and tested separately; filter-setting trap in HMC held fixed (35 Hz stratum only); scanner and BCG
  artefact in the fresh labs handled and reported, since they could hand UBM or HAND an easy cue.

## Boring twins and how each is ruled out
| twin | arm / check |
|---|---|
| time of night / elapsed fraction | TIMEz+HANDz (K4) |
| more columns + per-recording z | RPz+HANDz at UBM-b width (K2) |
| architecture without learned weights | PERMz-b+HANDz, PERMz-s+HANDz (K1) |
| eye movements / chin tone | EXG kept out of the primary; HANDz+EXGz vs UBMz-b+HANDz+EXGz (K5) |
| amplitude level per person | every block z-scored per recording; HANDz vs HAND reported |
| label-selected normalisation | z from all built epochs, labels ignored (fixed rule) |
| scanner residue (fresh labs) | same preprocessing for every arm; HMC (no scanner) is the anchor |

## The five likeliest reasons this fails, ranked
1. **No gain over HANDz in any lab.** W4 confirmation (-0.007 / +0.035) and W5 (-0.013, -0.031) point this way.
   Kill/check: the primary itself; reported per N.
2. **Extra 768 columns hurt at N = 1-3 more than the information helps** (W4: any added block costs at N <= 4).
   Check: UBMz-s+HANDz (384 columns) and RPz+HANDz show the width cost separately.
3. **Scrambled weights or random projection match it** (W5 meta: PERM adds +0.02 in HMC). K1, K2.
4. **Scanner/BCG residue in the fresh labs dominates the features**, making staging hard for every arm and
   any UBM edge artefact-driven. Check: absolute kappa levels per lab; HMC as a clean anchor; qc logs (beats
   detected, volumes).
5. **ds003574 is underpowered** (14 people, 5 test, pool 9, N = 10 impossible). No kill; reported as a
   power limit, and the 2-of-3 rule then needs both HMC and ds003768.
