# W2 77 macaque hand: a human motor probe on frozen UBM, applied zero-shot to macaque ECoG

**Verdict: NULL.** See `verdict.md`, with numbers in `docs/results.md`.

**Call:** not worth another round for #77 as posed. It's only worth revisiting if a human motor-mapping ECoG set with within-run rest becomes reachable.

## What was tested

- A logistic probe on frozen Universal Brain Model features (`small`, `device="eeg"`, 2-s windows, 8 channels) was trained on human intracranial movement-vs-rest.
- It was applied unchanged to wireless macaque ECoG (OpenNeuro ds006890, 2 monkeys, 29 pre-registered day×task units, reaching and pressing vs rest runs).
- **Comparators:**
  - PERM: the same architecture with scrambled weights, 3 seeds
  - HAND: 28 expert motor-ECoG features, including high-gamma to 175 Hz and beta desynchronisation
  - BETA-only and HG-only
  - UBM+HAND
- **Kill tests:** within-run, EMG gate, EMG matching, per-day drift, 20 montage remaps and a 200-rep shuffled-label null.

## Files

| Path | What |
|---|---|
| `verdict.md` | One-paragraph verdict |
| `dinner_version.md` | Plain-language version |
| `docs/preregistration.md` | Pre-registration (SHA-256 in `docs/00_hashes.txt`, hashed 13:35 UTC before bulk download) |
| `docs/macaque_days.json` | The pre-registered macaque day list (also hashed) |
| `docs/premortem.md` | Five ranked failure modes with kill tests |
| `docs/deviations.md` | Every deviation, logged before results unless marked |
| `docs/results.md` | All results, kill tests, post-hoc diagnostics, weird things ranked by danger, prediction check |
| `results/results.json` | Every pre-registered number (human per-subject AUCs, the null summary, bootstrap CIs, per-day AUCs, all 20 remaps) |
| `results/posthoc.json` | Post-hoc diagnostics (task and monkey splits, null spread) |
| `results/scores.npz` | Per-window zero-shot scores for every feature set, plus the 200 null AUCs |
| `results/analysis_log.txt`, `results/dryrun/` | Run log, and the synthetic-noise dry run (all AUCs about 0.5) |
| `code/run_all.sh` | **One rerun script** (download → windows → embeddings → dry run → analysis → post-hoc) |
| `code/w2lib.py`, `build.py`, `embed.py`, `analysis.py`, `posthoc.py`, `fetch.sh`, `build_all.sh`, `s3ls.py` | Pipeline |
| `code/common_r1.py` | Round 1's `common.py`, reused for the PERM scrambling, Holm and the cluster bootstrap |

## Data (all public, de-identified, from OpenNeuro's S3)

- **ds006890** (CC BY 4.0): Osaka wireless macaque ECoG. The test set; no labels used for training.
- **ds004473** (CC0): OHSU sEEG forced two-choice keypresses, 8 adults (Rockhill et al. 2022).
- **ds004770** (CC0): Wayne State ECoG, 10 children; finger taps in a working-memory game, plus baseline rest.

UBM weights are CC BY-NC 4.0, so this is non-commercial research only. No diagnosis, re-identification or mind-reading claims are made. CPU only, $0 GPU.

## Environment notes for the next session

- The UBM processor band-passes 0.1-75 Hz. Its FIR filter needs recordings of at least 33 s.
- Encoder throughput is about 8 windows/s with 4 threads, but about 150 windows/s across 4 single-thread processes. Use one thread per process.
- The ds004473 channels.tsv and EDF write names as "LTP 1", while electrodes.tsv writes "LTP1".
- The ds004770 EDF annotation times are rounded to 1 s.
- ds006890 has no accelerometer (EXT01 is flat). About 17% of 2-s windows contain wireless interpolation.
- eegdash.org is blocked; GitHub search (`gh`) works for finding OpenNeuro mirrors.

## By-hand checklist for you (nothing here was done for you)

1. **(Optional) A human motor ECoG set.** Kai Miller's "motor basic" / fingerflex library (Stanford Digital Repository) and Utrecht's grasp-imagery iEEG (listed on EEGDash as NM000369) are the right training sets, but neither is on OpenNeuro's S3. If you want #77 retried, download one through a browser into Drive and check its licence first.
2. **(Optional) Ask the ds006890 maintainer** (contact in the dataset README) whether an accelerometer or video of the monkey's arm exists, and when rewards were delivered. Reward timing would let the chewing artefact be cut out exactly.
3. **(Optional) A free Hugging Face token.** HF printed an anonymous-quota warning when the UBM weights were loaded.
4. **No blocked host is needed for this result.** I hit eegdash.org (blocked) only while searching for datasets, and worked around it with GitHub search.
