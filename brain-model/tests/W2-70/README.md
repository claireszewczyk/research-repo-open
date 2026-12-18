# W2 70 chaos vs seizure

Wave 2, idea scout #70. Does UBM think chaos is a seizure? Run on 16 Dec 2026, about 13:20 to 14:50 UTC, CPU only, $0 GPU.

**Headline result is NULL.** A UBM seizure probe works on real iEEG, but it doesn't treat Lorenz, Rössler or the logistic map as more seizure-like than their spectrum-matched surrogates. Where chaos does rank near seizures, scrambled weights and handcrafted features rank it the same way. Spectral features explain 85-89% of UBM's seizure score on the synthetic signals. The full paragraph is in `verdict.md`, and the plain-English version is in `dinner_version.md`.

## Headline numbers

| | ds003029 (primary, 28 patients) | ds004100 (HUP, 57 patients) |
|---|---|---|
| Held-out-patient seizure AUC, UBM / HAND / PERM (mean) | 0.884 / 0.890 / 0.855 | 0.931 / 0.863 / 0.871 |
| AUC kept when seizure windows are replaced by IAAFT surrogates (UBM) | 97.6% | 97.1% |
| Chaos − own surrogate, UBM logit (H3) | +0.001 (null p 0.38) | −0.047 (p 0.71) |
| Same for PERM 0/1/2 | +0.07 / +0.40 / +0.18 | −0.02 / +0.15 / −0.03 |
| Same for HAND | +2.91 | +3.27 |
| UBM rank order of synthetic signals (most seizure-like first) | logistic, prng, pi, rossler, pink, lorenz | rossler, logistic, lorenz, pi, prng, pink |

After Holm correction, only H2 passes in the primary family. H1 (UBM beats HAND) fails, **H2 (real seizures beat their own surrogates under UBM) passes**, and H3 (chaos beats its surrogate), H3b (UBM beats PERM) and H5 (UBM beyond HAND) all fail.

## Weird things, ranked by danger (the ones that could be silently wrong come first)

1. **H2 passed, and it's the result most likely to be over-read.** UBM scores real seizure windows above their own IAAFT surrogates (+0.56 and +1.09 logit; 86% and 95% of patients), and scrambled weights don't. But the separation is tiny (AUC 0.53-0.57), HAND shows the same thing (+0.28 and +0.84), and under UBM even i.i.d. digits score above their surrogates (+0.12 and +0.34). Part of H2 is probably a generic surrogate offset, such as per-window edge effects that UBM notices. Don't cite H2 as "UBM sees seizure dynamics."
2. **The synthetic rank order depends on which hospital trained the probe.** The ds003029 probe puts the logistic map first and Lorenz last. The HUP probe puts all three chaotic signals on top, which matches the hypothesis, but PERM and HAND agree with it. The two probes read different spectral directions (Spearman of logit with 1/f slope is 0.76 vs 0.10). Any one ranking on its own would have looked like a finding.
3. **UBM beat HAND clearly on HUP (0.931 vs 0.863, and 0.852 vs 0.804 zero-shot), but not on ds003029.** It wasn't pre-registered as confirmatory. HAND's chosen regularisation hit the edge of the grid (C = 100) on HUP, so HAND may be under-fit there. Ictal and interictal runs are also scaled separately by the processor on HUP, which UBM may pick up differently from HAND.
4. **ds003029's "non-seizure" class is pre-ictal baseline from the same run**, about 60 s before onset. A quarter of its runs have no offset marker, so seizure windows stop at onset + 30 s. Pre-ictal change could blur the labels. HUP uses separately recorded interictal runs and gave the higher AUCs.
5. **OpenNeuro's ds003029 UMF ictal files are truncated** (for example, 1.3 s of data where the markers sit at 87 s). Four UMF patients were dropped. This is worth reporting to the dataset owners, but I left that to you.
6. **Lorenz time scale.** It was set by rotation frequency instead of x's spectral maximum (deviation 1, logged before results). Lorenz's x spectrum is still red, so "level" means a different thing for Lorenz than for Rössler.
7. **Slope-matched Gaussian noise scores far more seizure-like than chaos under UBM** (−4.0 and −6.7 logit for chaos minus noise). The probe's "seizure" direction favours broadband, flatter spectra, and synthetic white-ish signals land at the 58th-88th percentile of real windows.

## What was done

- Pre-registration (`docs/preregistration.md`) and premortem were hashed into `docs/00_hashes.txt` at 13:27:45 UTC, before any iEEG signal file was downloaded. Labels and SOZ contacts were checked from sidecars first.
- Real data came from OpenNeuro S3. In ds003029, SOZ contacts were parsed from `sourcedata/clinical_data_summary.xlsx`, giving 33 matched patients and 28 usable. In ds004100, SOZ comes from `channels.tsv`, with up to 3 ictal and 2 interictal runs per patient. Every channel was embedded alone at the T7 position, with 8-s windows and up to 10 SOZ channels per run.
- Synthetic signals were Lorenz, Rössler, logistic (r = 3.9), pi digits, PCG64 digits and pink noise, at 4 speed levels × 20 seeds × 64 s, plus a periodic reference. IAAFT, FT, shuffle, slope-matched-noise and time-reversed controls were all made after the UBM processor, on the exact encoder input.
- Encoders were UBM-small (frozen) and PERM (round 1's scrambled weights, 3 seeds). HAND has 32 expert features: line length, Hjorth, autocorrelation decay, permutation entropy at 5 settings, band powers, 1/f slope, spectral edge and entropy, time-reversal asymmetry, skew, kurtosis and peakiness.
- The probe is logistic regression with nested grouped-by-patient CV. There's a 200-rep shuffled-label null, a patient-cluster bootstrap and Holm correction.
- Three deviations are in `docs/deviations.md`, all logged before the results they affect.

## Files

- `verdict.md`, `dinner_version.md`
- `docs/preregistration.md`, `docs/00_hashes.txt`, `docs/premortem.md`, `docs/deviations.md`, `docs/results.md` (every table)
- `results/summary.json` (all pre-registered numbers), `results/exploratory.json` (labelled exploratory), `results/*_synthetic_recording_logits.tsv` (every synthetic recording × model × variant), `results/*_window_scores.npz` (held-out real window scores), `results/null_ds003029.npy` (200 null reps), `results/label_survey.tsv`, S3 key lists and build, embed and analysis logs, and `results/dry/` (the synthetic-data dry run)
- `code/run_all.sh` is the single rerun script. The others are `lib.py`, `soz.py`, `survey.py`, `s3list.py`, `build_real.py`, `build_all.sh`, `synth.py`, `embed.py`, `embed_all.sh`, `analysis.py` and `exploratory.py`, plus `common_r1.py` (round 1's code, reused for PERM and the bootstrap).

## By-hand checklist

- No hosts were blocked and no registration forms were needed.
- Optional: tell the ds003029 maintainers that the UMF ictal .eeg files on S3 are truncated. I didn't contact anyone.

## Should this get another round?

No, not for #70. If anything follows, it's a separate methods check of the HUP-side UBM > HAND seizure-detection gap, with HAND's regularisation grid widened. That stays a probe of the model, not a clinical tool.
