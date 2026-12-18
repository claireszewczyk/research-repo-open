# W3 mouse sleep across labs, trained on mice

Wave 3 test in the UBM (Meta's Universal Brain Model, facebookresearch/universal-brain) discovery project. Question: trained on mice, does frozen UBM-small add to an expert handcrafted rodent sleep-scoring set (HAND) for 3-state mouse sleep (wake / NREM / REM) when whole labs are held out?

**Verdict: KILLED** (mechanical pre-registered rule: WEAK). See `verdict.md`; plain words in `dinner_version.md`.

## Files
| Path | What |
|---|---|
| `verdict.md` | One-paragraph verdict and the call on another round |
| `dinner_version.md` | Plain-language version |
| `docs/preregistration.md` + `docs/00_hashes.txt` | Plan, thresholds and predictions; SHA-256 `f422bcef2b0f…1100`, hashed before any model was scored on labels |
| `docs/01_preflight.md` | Pre-flight checklist answers (dataset identity, labels, file integrity, licence) |
| `docs/premortem.md` | Reviewer panel, boring twins, ranked premortem |
| `docs/deviations.md` | 8 logged deviations (5 and 7 are post-results exploratory additions) |
| `docs/results.md` | Full results, ranked danger list, prediction scorecard |
| `docs/by_hand.md` | Things only you can do (all optional) |
| `results/` | `results.json` (all pre-registered numbers), `results_per_mouse.json`, `summary.md` (auto-generated incl. mechanical verdict), `exploratory.json`, `exploratory_eeg_only.json`, pre-flight tables, `rat_info/` |
| `code/run_all.sh` | One rerun script (idempotent). The other scripts are what it calls |
| `logs/` | Build, embedding and analysis logs |

## Data
- ds006366 MSSV (92 mice, 5 labs, CC0) and ds006269 Syngap1 rats (24, CC0), both from the official OpenNeuro S3 bucket.
- UBM-small weights are CC BY-NC 4.0: non-commercial research only. CPU only, $0 GPU.
- Embeddings and arrays (about 1.6 GB) are not uploaded (Drive cap of about 7 MB); `code/run_all.sh` rebuilds them in about 3 hours.

## Things that could be silently wrong (ranked by danger)
1. **The "+0.26" headline.** It is a cross-lab calibration artefact of raw-amplitude HAND features, not UBM information. Anyone quoting P1 alone would report a false discovery. Always pair it with HANDz and GBM-HAND.
2. **UBM features encode the lab** (0.81 balanced accuracy vs 0.40 scrambled). Any UBM probe trained on pooled labs can look good in-lab and fail on a new lab.
3. **Position swing of 0.15** in the cross-lab gain (0.59-0.75 kappa). This is larger than every real effect here.
4. **The MSSV stage key is still decoded from labels only** (80.3% vs an 80% bar). It affects both arms equally, so it can't create a gain, but it sets what "REM" means.
5. **Rat labels are a movement proxy** (no expert stages are reachable here; api.dandiarchive.org is blocked), so P3 is weak evidence either way.
6. **Resume and restart:** the analysis was resumed twice after worker/machine restarts (deviations 6 and 8). Per-mouse metrics and lab decoding reproduced exactly on resume. Pooled all-window kappa is NaN in results.json because of this; it was never a decision quantity.
