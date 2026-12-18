# CHECK preprocessing: is UBM's processor wrecking non-brain signals?

A "check ourselves" session of the UBM discovery project (16 Dec 2026, one cloud session, 4 CPUs, 16 GB, CPU only, $0 GPU). Non-commercial research only (UBM weights CC BY-NC 4.0; DCLDE CC BY 4.0; HUST and Aalborg battery data CC BY 4.0). Nothing was emailed, submitted or posted. No blocked hosts were needed.

**Verdict: the setup was fine. No preprocessing choice changes any past conclusion.** One correction to the brief: the processor robust-scales the *recording*, not each window. Two real effects: the isolated-window harness erases absolute amplitude/level, and the mixed-chunk concatenation harness lets recorder gain and offset through. The recommended recipe is at the end of this file.

## Where to start
1. `verdict.md`: one paragraph.
2. `docs/results.md`: every table (processor spec, synthetic damage, orca and battery A/B, leak checks, predicted vs actual).
3. `docs/preregistration.md` + `docs/00_hashes.txt` (SHA-256 `fdb85aec76e1…7d82`, written before any result), then `docs/deviations.md` (D1–D3).

## What was done
- **Processor spec** from source (`universal_brain/processor.py`, `neuralset/extractors/neuro.py`, universal-brain 0.1.1). Config dump: `logs/proc_config.txt`. A switchable copy (`code/proc_lib.py`) was checked against the official one (`results/verify_equivalence.json`).
- **Variants**, one change at a time: V1 no notch, V2 no 0.1 Hz high-pass, V3 per-window scaling, V4 fixed dataset-level scaling, V5 no clamp, V6 all four off, plus a harness swap (isolated vs concatenated).
- **Part A, synthetic damage audit:** 17 signal families on 5 routes (native 200 Hz, band envelopes, ×100/×200 slow-down, time-warp ×1/3 to ×3, battery-style curves), 400 signals each. The known parameter is decoded from input, processed window, UBM and PERM.
- **Part B, real A/B** with the original code, splits and metrics: orca W2 #4 (DCLDE, 9,128 clips, LOPO site-stratified AUC; reproduces UBM 0.6056) and battery #30 (HUST 76 cells → Aalborg 3 cells; reproduces within ρ 0.956/0.957, and the official-processor rerun reproduces cross −0.475 exactly).
- **Part C, leaks:** orca site decoding within transients and sample-rate residue under every variant, and synthetic recorders differing in gain, DC, mains hum, noise floor and drift.
- **Statistics:** cluster bootstraps (sites, cells, checkup blocks, day-groups), Holm over 18 A/B tests and over 12 leak tests, size thresholds fixed in advance.
- **Not done:** reef R3-1 wasn't rerun. Its audio is ~30 multi-GB shards and its harness is the same as orca's, so orca stands in for it. No shuffled-label null refits: the pre-registered trigger for them never fired.

## Recommended input recipe for future non-brain tests
1. **One real recording = one processor call.** Don't concatenate windows from different files, sites or recorders: one shared scaler lets their gain and offset through (synthetic gain AUC 1.00 mixed vs 0.46 separate). Short isolated pieces: mirror-pad to ≥ 33 s (the high-pass FIR length, or it raises).
2. **If loudness, level or offset is part of the hypothesis, UBM won't see it under default processing** (isolated gain ρ −0.06, curve level 0.07). Give it to HAND explicitly. Optionally pre-register V6 (no high-pass + fixed scaling) as a sensitivity arm, **with PERM under the same variant** (battery V4: UBM's cross-lab jump was matched by PERM).
3. **When sites or recorders are confounded with labels,** pre-register per-window scaling (V3) as a leak-sensitivity arm. On orca it cut UBM's site decoding by 0.15 and sample-rate decoding by 0.20, at a cost of 0.02 AUC.
4. **Keep the notch** on real field recordings: it deletes mains-hum fingerprints (UBM recorder AUC 0.72 → 0.47). On slow-down routes, choose the factor so the target band avoids 50/60 Hz and stays under 75 Hz. For 5–6 kHz use ×200, not ×100. After any time-warp, keep the content between 0.1 and 75 Hz.
5. The clamp never fired on any real data. Ignore it.
6. **Treat any cross-lab metric on a handful of units as noise** unless it holds across at least two processing variants. Rounding-level differences moved battery PERM0 by 0.38.

## Files
| Path | What |
|---|---|
| `code/rerun_all.sh` | single rerun script (~3.5 h). Expects the three past-run zips unpacked under DATA_DIR/past |
| `code/proc_lib.py` | switchable processor copy, harnesses, encoder and PERM |
| `code/verify_equiv.py`, `code/dump_proc.py` | equivalence check, config dump |
| `code/synth_audit.py`, `code/synth_generic.py` | Part A + C3 |
| `code/orca_ab.py`, `code/run_orca.sh`, `code/build_orca.sh` | B1 + C1/C2 (reuses W2 #4's `orca_common.py`, `build_features.py`, `analysis.py`) |
| `code/battery_ab.py`, `code/run_battery_embeds.sh`, `code/build_battery.sh` | B2 (reuses #30's `build_windows.py`, `embed.py`, `analysis.py`) |
| `code/make_results.py` | Holm families, thresholds → `results/summary.json` |
| `results/summary.json` | damage flags, Holm families B and C, threshold hits |
| `results/synthetic/synth_damage.csv`, `synth_leak.csv`, `notch_hole_*.csv` | Part A and C3, every number with CIs |
| `results/orca_ab.json`, `orca_primary_per_cell.csv` | B1, C1, C2 |
| `results/battery_ab.json`, `battery_predictions.npz` | B2 (every ρ, bootstrap, comparisons per variant) |
| `results/verify_equivalence.json` | copy vs official processor |
| `results/dryrun/` | synthetic dry run |
| `logs/` | run logs, processor config |

Data itself (orca audio, battery curves, embeddings) isn't included. It's large and re-downloadable from Hugging Face by the scripts.
