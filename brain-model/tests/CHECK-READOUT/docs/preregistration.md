# CHECK readout-and-model: pre-registration

Written 2026-12-16 before any rebuilt window was embedded and before any readout other than the original was computed on any of these data. SHA-256 goes in `docs/00_hashes.txt`.

## Question

Every past UBM run used the `small` EEG encoder, one mean over all tokens per window, and a linear/logistic probe. Did that setup throw away what UBM knows? Concretely: does any richer readout, or a bigger encoder, turn a past NULL into a pass **by that run's own pre-registered bar**?

## Encoder inventory (inspected, not guessed)

From the installed `universal_brain` 0.1.1 source (`checkpoints.py`: `Size = Literal["xtiny","tiny","small","base"]`, `SIZES`), `configs/model_sizes.yaml`, and the four Hugging Face model cards / file listings (`facebook/universal-brain-<size>`, all CC BY-NC 4.0, not gated):

| Size | Encoder | Params (encoder / +input proj) | safetensors | Released? | 4 CPU / 16 GB |
|---|---|---|---|---|---|
| xtiny | 6 layers, width 128 | 1.6M / 46M | 185 MB | yes | yes (smaller than what we use) |
| tiny | 12 layers, width 192 | 5.3M / 50M | 200 MB | yes | yes (smaller) |
| **small** (all past runs) | 12 layers, width 384 | 21M / 66M | 265 MB | yes | measured 22.5 sixteen-channel 8-s windows/s, 2.2 GB RSS |
| **base** | 12 layers, width 768 | 85M / 130M | 522 MB | yes | measured 6.9 windows/s (3.3x slower than small), 2.7 GB RSS: **feasible** |
| large | 24 layers, width 1024 | 302M | - | **no** ("coming soon" on the card; only a training config in `model_sizes.yaml`) | n/a |
| huge | 32 layers, width 1280 | 632M | - | **no** (training config only) | n/a |

So the only bigger encoder that exists is `base`. The model card says the encoder returns "one token per channel and time patch, which you can average, or pool with a trained attention layer", and NeuralBench's frozen setting for UBM is `frozen_no-agg_attentive`, i.e. an attention-pooling head. That is readout (c) below. (The card also mentions `representation="registers"`; the released `load_encoder` in 0.1.1 has no such argument, so register tokens are out of scope.)

## Runs chosen (3)

Criteria: clear labels, a NULL/KILLED primary that is a probe-quality question (so a readout could matter), data rebuildable from the run's own code on this machine in a few hours.

1. **W2 70 chaos vs seizure** (Drive "W2 70 chaos vs seizure"). Data: OpenNeuro ds003029 single-channel 8-s SOZ windows (rebuilt with its `build_real.py`, same SOZ table, same channel cap and seeds) and the synthetic chaos/surrogate set (its `synth.py`, same seeds). Original verdict NULL (H3 failed).
2. **W2 4 orca dialects** (Drive "W2 4 orca dialects"). Data: DCLDE 2027 cuts, the run's own saved `dclde_sample.csv` (9,128 clips, same rows), rebuilt with its `fetch.py` and `build_features.py`. Original verdict KILLED; primary H2 (UBM > HAND) was a plain null.
3. **89 hypnosis reads as N1** (Drive "89_hypnosis_reads_as_N1"). Data: BOAS ds005555 (48 nights, same subject list rule, same per-stage caps and seeds) for the sleep probe, and ds004572 (52 people) for the hypnosis test, rebuilt with a lean copy of its `build_boas.py`/`build_h4572.py` that caches the exact processor input. Original verdict NULL (P1 and P3 failed).

Not chosen: round 2 human sleep sanity check (its code was never uploaded to Drive, and its S1 already passed); R3-1 reef soundscapes (about 50 GB of audio to re-stream, and its UBM already beat HAND but lost to PERM, so the failing bar is PERM, not readout capacity). Both are listed in the README.

## Readouts (all on frozen tokens; tokens are (channels x 16 time patches) x D)

- **(a)** original: mean over all tokens, the run's original probe (logistic, same C grid, same inner CV, same PCA where the run used it). This is the reproduction check.
- **(b)** mean + standard deviation + max over all tokens (3D), the run's original linear probe.
- **(c)** tokens kept separate, attention-pooling head trained on CPU: per-token LayerNorm, one learned query, 4 heads, softmax attention over all channel x time tokens, linear output (2 or K classes). AdamW (lr 1e-3, weight decay 1e-2), 30 epochs, batch 256, class-balanced loss, fixed seed 0; no early stopping on test data. Trained inside the run's own outer folds only.
- **(d)** nonlinear probe on (b): standardise, PCA to 64, `HistGradientBoostingClassifier(max_iter=300, learning_rate=0.05, max_leaf_nodes=15, l2_regularization=1.0, early_stopping=True, validation_fraction=0.1, class_weight="balanced", random_state=0)`.
- **(e)** `base` encoder with readout (a) and with the best of (b)-(d), "best" = highest primary metric for UBM-small on that run (this selection step is disclosed; it can only make (e) look better).

Secondary, descriptive only: (c') per-channel token means concatenated (time-mean, channels kept), original linear probe.

**PERM** gets every readout exactly as UBM does (seed 0 of the original permuted-weights control for (b)-(d); for (e), `base` with weights permuted the same way, seed 0). For (a) the original PERM seeds are kept. **HAND** stays the run's original HAND with its original probe (that is the bar that was set), and as a fairness check HAND also gets the nonlinear probe (d) (reported, not part of the flip test).

## Flip tests (each run's original bar, original statistic, original direction)

- **Chaos (W2 70): H3.** Chaotic family Δ = recording-mean logit(orig) − logit(IAAFT) > 0, one-sided Wilcoxon over recordings, probe trained on all ds003029 patients; **and** the shuffled-label null (labels permuted within patient, probe refit) p < 0.05; reported p is the larger of the two. Null reps: 200 for (a), (b), (e-a); 50 for (c), (d), (e-best) (compute). Secondary flip: **H1** held-out AUC(UBM readout) − AUC(HAND) > 0, 5-fold GroupKFold by patient, patient-cluster bootstrap 2,000, one-sided.
- **Orca (W2 4): H2.** Mean within-site pairwise AUC over the original 18 site x pair cells, leave-one-provider-out; UBM readout − HAND_best > 0, site bootstrap 2,000, one-sided. Also H1 (UBM readout > PERM same readout), same bootstrap.
- **Hypnosis (#89): P1 and P3.** Sleep probe trained on all 48 BOAS nights; per-window P(N1) on ds004572; trial means; fixed-effects OLS y ~ subject + true + label + position; within-subject permutation (keeping 2/2), one-sided. P1 = b_true > 0, P3 = b_label > 0. 10,000 permutations. Gate S1 (held-out-person N1 AUC, 5-fold GroupKFold) is reported for every readout.

**Holm family (primary):** chaos H3, orca H2, hypnosis P1, hypnosis P3, each for readouts (b), (c), (d), (e-a), (e-best): 20 tests, α = 0.05 family-wise. A **flip** = a test that failed originally passes after this Holm correction **and** the readout-matched PERM does not pass the same test at uncorrected p < 0.05 (the original runs judged wins over PERM; a readout that makes scrambled weights "pass" is measuring the readout, not UBM). Readout (a) is not in the family: it must reproduce the original numbers (within ±0.02 AUC / same sign and p-region); if it doesn't, the run is flagged and its flips are not trusted.

**Reproduction check** (per run, readout (a) vs the original's published numbers): chaos S1 UBM AUC 0.88 and H3 Δ ≈ +0.001; orca UBM 0.606, HAND 0.638, PERM7 0.552; hypnosis S1 macro 0.92 / N1 0.82, P1 p 0.31.

## Predictions (written now)

No flip. Specifically:
- Chaos H3: |Δ| < 0.15 logit for every readout; shuffled null p > 0.2 everywhere. (b) and (c) will raise S1 AUC by 0.00-0.03; HAND still within 0.02 (H1 fails).
- Orca H2: UBM − HAND = (b) −0.03, (c) −0.02, (d) −0.04, (e-a) −0.03, (e-best) −0.02; all p > 0.3. PERM gains about as much as UBM from (b)-(d).
- Hypnosis: S1 N1 AUC (a) 0.82, (b) 0.83, (c) 0.84, (d) 0.82, base 0.83; P1 p > 0.2 and P3 p > 0.05 everywhere.
- Base vs small: within ±0.02 on every primary metric.

## Rigor

Same subject/site/provider holdouts and seeds as the originals. Bootstrap CIs as the originals. Shuffled-label nulls as above. Holm as above. Every deviation goes in `docs/deviations.md` before results are looked at. Non-commercial research only (CC BY-NC weights). Public, consented, de-identified data only; no diagnosis claims; the hypnosis behavioural CSV is used only for condition/label columns (as in #89).

## Known costs / limits declared now

- Orca: DORI transfer (H4/H5) is not rebuilt (its pooled AUCs were shown to measure hydrophone identity; uninformative either way).
- Chaos: second centre ds004100 is not rebuilt; synthetic variants other than orig and IAAFT (ft, shuf, slopenoise, rev, Cz) are not rebuilt (not part of H3).
- Hypnosis: kill-test inputs (blinks, 4-channel variant, per-file scaling, ds006437) are not rebuilt; P2, P4-P6 are not re-tested.
