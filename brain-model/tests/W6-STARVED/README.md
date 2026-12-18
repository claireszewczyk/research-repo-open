# W6 label-starved sleep with UBMz

Wave 6, new direction 1 (label starvation). Question: with very few labelled nights (N = 1, 3, 5, 10 people),
does label-free per-recording z-scoring of frozen UBM embeddings (UBMz) let UBM beat strong handcrafted
features (HANDz)?

**Verdict: WEAK by rule, close to a null in practice** (see verdict.md). Only HMC (the anchor) passed, and only with
LightGBM. Both new labs (ds003768, ds003574) were null or uninformative.
**Another round: no.**

## Layout
- verdict.md, dinner_version.md
- docs/preregistration.md (+ 00_hashes.txt, hashed 2026-12-17 22:44 UTC, before any build or fit), premortem.md,
  deviations.md (D1 LightGBM grid cut for compute; D2 UTF-16 file; D3 primary probe = LGBM; D4 three build
  failures fixed; E1 post-hoc check), results.md (all numbers, ranked weirdness, caveats)
- results/: summary.json (every contrast, CI, p, kills, both probes), tables.md (kappa per arm x N),
  curves_long.csv (kappa, macro-F1, per-class F1 and recall per arm x N x probe), null_reps.json,
  probe_decision.json, E1_ds003768_zperson.json, meta/ (test people, class counts, draws), preflight/
  (OpenNeuro sleep survey, ds003574 alignment check)
- code/: lib.py (W4/W5 machinery, unchanged), build.py (loaders, scanner artefact subtraction, features),
  analyze.py (curves, null, probe decision), stats.py, explore_zperson.py (E1), rerun.sh (one-shot rerun)

## Labs
- HMC (anchor; HF mirror dronefreak/HMC-Sleep-Staging, CC BY 4.0): 30 nights, 35 Hz-filtered stratum.
- ds003768 (Penn State EEG-fMRI sleep, CC0): 33 people, 254 runs, raw EEG at 5 kHz, gradient + BCG artefact subtracted here.
- ds003574 (Geneva EEG-fMRI sleep, CC0): 14 of 18 people (pre-registered stage-alignment rule).
Rejected candidates are listed in the preregistration.

## Not uploaded
Embeddings/feature caches (~190 MB of .npz), learning-curve confusion arrays (*_curves_*.npz) and raw data:
too big for the Drive connector (text only, ~7 MB cap). They can be rebuilt with code/rerun.sh.

## Next 3 tests
None recommended in this direction. If anyone wants to close the HMC thread, the cheapest check is the W5 result
already in hand: on tuned GBM-HAND, UBM adds +0.008. That suggests the HMC LightGBM gain here mostly reflects
an untuned tree on HANDz, not UBM.
