# CHECK readout and model setup

**Question.** Every past UBM run used the `small` encoder, one mean over all tokens per window, and a linear probe. Did that setup throw away what UBM knows? This check reruns three past NULL/KILLED runs with richer readouts and the bigger encoder, and asks whether any of them now passes **its own pre-registered bar**.

**Answer: no past NULL becomes a pass by its original bar.** The setup wasn't the problem. One cell meets my pre-registered flip rule: chaos-vs-seizure H3 with the **base** encoder (Δ +0.167, p 0.0005, Holm 0.010; scrambled base weights p 0.074). But W2 70's own pre-registered kill test K1 fires for it: the seizure probe keeps 98% of its AUC on spectrum-only surrogates. HAND also shows the chaos effect about 18x more strongly, so on its original rules that run moves from NULL to **KILLED**, not to a pass. Orca and hypnosis: nothing passes. The base encoder did help in a few places (sleep N1 AUC 0.818 → 0.855; orca with attention 0.606 → 0.629, HAND 0.638). Details in `verdict.md` (one paragraph) and `docs/results.md` (every number).

## Which runs to redo with a better setup

None needs a full redo. If you want W2 70 closed formally under base, rerun its remaining kill tests and the second centre (ds004100) with base: K1 and H5 already point to KILLED. For **future** tests, use `base` as the default encoder, add the attention-pooling readout as a second arm, and keep PERM on every readout.

## What was tested

**Encoders that exist.** I checked this in the installed `universal_brain` 0.1.1 source, `model_sizes.yaml` and the four Hugging Face model cards: `xtiny`, `tiny`, `small` and `base` are released. `large` and `huge` are only training configs ("coming soon" on the card). The only bigger encoder is `base` (85M encoder params vs 21M), and it runs on 4 CPUs / 16 GB: I measured 6.9 sixteen-channel 8-s windows/s and 2.7 GB of memory, 3.3x slower than `small`. Full table: `docs/preregistration.md`.

**Runs** (rebuilt from each run's own code, same subjects, splits and seeds; readout (a) reproduces every original number):
1. **W2 70 chaos vs seizure.** ds003029 seizure probe, then chaos vs its IAAFT twin (H3), plus UBM vs HAND (H1).
2. **W2 4 orca dialects.** DCLDE ecotypes, within-site AUC with the provider held out, UBM vs HAND (H2).
3. **89 hypnosis reads as N1.** BOAS sleep probe (S1), then true vs sham hypnosis (P1) and hypnosis vs control label (P3) on ds004572.

**Readouts:** (a) token mean + linear probe (the original); (b) mean + std + max + linear; (c) all channel x time tokens kept, small attention-pooling head trained on CPU; (d) gradient boosting on (b); (e) `base` encoder with (a) and with the best of (b)-(d). PERM (scrambled weights) got every readout too. HAND kept its original probe, and also got (d) as a fairness check.

## Where to look

- `verdict.md`: the call, for a non-specialist.
- `docs/results.md`: every number, the Holm table, the post-hoc kill tests, and things that could be silently wrong.
- `docs/preregistration.md` and `docs/00_hashes.txt`: written and hashed before any new embedding. Includes the encoder inventory and predicted numbers.
- `docs/deviations.md`: D1-D18. Each is logged before the results it could affect, except D6, D9, D10, D13, D15, D17 and D18, which are marked as results-informed or post hoc.
- `results/`: `all_results.json` (everything), `flip_table.csv` (the Holm family), `readout_table.csv` (every run x encoder x readout), `cells_raw.json` (every per-cell JSON verbatim), `tables.md`, plus per-run folders (`chaos/`, `orca/`, `hyp/`).
- `code/run_check.sh`: one script that reruns everything. The other files in `code/` are what it calls.

## Not done, and why

- **Round 2 human sleep sanity check.** Its code was never uploaded to Drive, and its sleep probe already passed (UBM 0.847 vs HAND 0.782), so it has no NULL to flip. The hypnosis run's BOAS sleep probe (S1) stands in as the sleep-probe check.
- **R3-1 reef soundscapes.** That would mean re-streaming about 50 GB of audio. Its UBM already edged HAND (0.650 vs 0.637); what it lost to was scrambled weights (0.688), so the failing bar was PERM, not readout capacity.
- Second datasets and kill-test inputs of the three runs were not rebuilt (DORI, ds004100, ds006437, blinks/EOG): see the pre-registration's "known limits".
- Hypnosis base-encoder PERM was not run (D8, D18). Base-(b) P3 reached uncorrected p 0.041, which breaks the letter of D8, but its Holm-adjusted p is 0.65, so it couldn't be a flip. I skipped about 1.5 h of compute and say so in D18.
- **Big files left out of Drive.** Token caches (fp16 memmaps, about 15 GB) and the rebuilt windows are not uploaded (Drive connector cap about 7 MB). `code/run_check.sh` rebuilds them.


## Ground rules

Public, consented, de-identified data only (OpenNeuro ds003029, ds005555, ds004572; DCLDE 2027 cuts on Hugging Face). No re-identification, no diagnosis claims. The hypnosis behavioural CSV was used only for its condition and label columns, as in #89. UBM weights are CC BY-NC 4.0, so this is non-commercial research only. CPU only, $0 GPU.
