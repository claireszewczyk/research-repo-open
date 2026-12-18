# Premortem: W6 seen-image matching (THINGS-EEG)

Written before any fit.

## What the two critics insist on (and how it's folded in)

**A skeptic of foundation-model claims** would insist on four things:
- truly zero-shot test concepts: all main trials of the 200 test concepts are dropped from training
- no arm or α chosen on test data: both are chosen on inner validation concepts, with arm selection on half A only
- a strong linear baseline on the *same channels*: HAND32
- PERM, chance, a refit shuffle null and an independent replication: half B

They'd also ask whether CLIP text targets are so anisotropic that a few "hub" candidates win by default. Hubness is reported per arm.

**An artifact-hunting signal engineer** would insist on these:
- Exact timing. Verified: events.tsv onsets match the EEG markers to 1 ms, and a synthetic impulse lands on the planned patch boundary with 0 samples of error.
- Respecting that a 10 Hz stream puts ~10 stimuli inside every 1-s epoch. Handled with a neighbour-label control (K5).
- Eye artefacts. Frontal channels are excluded, and an EOG regression is rerun (K3).
- The flat reference channel (Cz). Excluded.
- Line noise. The processor notches 50 Hz, and HAND is band-limited.
- Patch-edge effects. Stimuli always sit at patches 2–13 of a window.
- Identical numerics for real and PERM. Both use bf16 and are checked against fp32.
- Responses to the fixation colour-change targets (button presses). These are random with respect to image identity, so they add noise, not signal. Kept, and noted.

## Boring twins and how each is ruled out

| Boring twin | Why it could fake a UBM "win" | How it's handled |
|---|---|---|
| Low-level image statistics (luminance, contrast, colour, spatial frequency) | Early visual ERPs track these, and they correlate with category | **Can't be run**: no images in the dataset. Stated as a limitation of any positive result. A nonsense-target (spelling-only) twin checks the pipeline instead (K2). |
| Eye movements and blinks | Saccades and blinks differ by image content | 32 non-frontal channels only, plus an EOG-regression rerun (K3) |
| Temporal adjacency in the stream | Features locked to the next or previous image | Neighbour (±1) label control (K5). Train and test come from different sequences. |
| Weight-free architecture (random-feature expansion) | The transformer's random features alone might decode | PERM for every UBM arm (K1, P2) |
| A few subjects | One or two high-SNR subjects carry the mean | Leave-two-out (K4) and a per-subject count |
| Hubness of CLIP text space | Popular candidates rank high whatever the brain says | Standardised targets, correlation similarity, hubness reported, and the shuffle null includes this |
| Repetition averaging | Averaging could pick up repeat-specific drift | Averaging only within the test set, and single-trial results are also reported |

## The five likeliest reasons this fails, ranked

1. **UBM's 0.5-s patches blur the 10 Hz stream.** Each patch mixes the responses to about 5 images, and channel pooling throws away the posterior topography that ERP decoders use. *Kill/diagnostic:* compare `reg` vs `pt` vs `tm`. If `reg` is far better than `tm`, the pooling is the bottleneck. HAND restricted to the same channels is the fair comparison.
2. **The signal is too weak overall** (one presentation per training image at 10 Hz), so every arm sits near chance and nothing separates. *Diagnostic:* HAND32 vs chance and vs the shuffle null. If HAND itself can't beat the null, the test is uninformative, and I'll report it as NULL-uninformative, not as evidence against UBM.
3. **Text targets lose the visual information that EEG carries.** Early EEG reflects shape and texture, which concept names don't encode, so all arms are capped low. *Can't be killed here* without images. Noted.
4. **PERM matches UBM** because a random transformer is a decent feature expander for ridge with 20k trials (seen before in this project). *Kill test:* K1.
5. **An apparent UBM gain comes from eye or muscle signal or from a few subjects.** *Kill tests:* K3, K4.
