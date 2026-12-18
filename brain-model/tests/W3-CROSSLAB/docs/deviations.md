# Deviations log

Each entry was written before the result it could affect had been seen. Design changes made *before* hashing (Sleep-Accel → ds007181, adding SURREY, one BOAS night per person, every-3rd-epoch sampling, readout choice) are in preregistration.md §0 (D0-D3) and aren't repeated here.

**D1 (21:03 UTC, before any real analysis).** code/analyze.py and code/run_build.py were finished and hashed about 7 minutes *after* the pre-registration hash (20:57). They were dry-run on synthetic data only, and their hashes were appended to docs/00_hashes.txt at 21:03:45, before any real cache file was read by an analysis. The build had started (feature caching only; no model, no comparison).

**D2 (21:03, before results). Implementation details that the pre-registration didn't pin down:**
- The shuffled-label null (K5) and its real-label LDA counterpart both use a fixed subsample of ≤100 epochs per night (seed 7), for compute. Both are computed identically, so p_null compares like with like. LDA gets standardised features (scaler fitted on training labs).
- Per-stage F1 differences: 95% CI and two-sided p from a 1,000-rep night-cluster bootstrap stratified by lab, Holm across the 5 stages.
- K1 also reports PERM's lab-ID accuracy (descriptive only).
- K4's HMC subgroup comparison uses independent bootstraps of the two subgroups for the CI of their difference.
- PERM's per-channel readout is cached but not analysed (the pre-registration names only UBM's per-channel readout as secondary).
- The analysis runs with 3 parallel worker processes (memory), not 4.
- The analysis applies the verdict rule mechanically (`verdict_by_rule` in summary.json). The written verdict follows it unless a danger item (results.md) says it can't be trusted, and any such override is stated.

**D3 (21:55 UTC, before any analysis). SURREY channel aliases.** Three SURREY nights (sub-015, sub-019, sub-024, and possibly later ones) name the same contralateral-mastoid derivations `F4:M1, C3:M2, C4:M1, O2:M1` with EOG `E1:M2, E2:M1`, instead of `F4:A1 ... EOG1:A2, EOG2:A1`. The loader now accepts either naming (same derivations, A = M = mastoid). Failed nights are rebuilt after the main pass. No other change. w3lib.py's hash changes, and the new hash is appended to 00_hashes.txt.

**D4 (23:50 UTC, before any analysis). ZAN sub-51 excluded.** Its EDF matches the S3 listing size, but it fails the pre-registered header-vs-payload check (header bytes + records × samples × 2 ≠ file size). That points to a file truncated or malformed at upload. Following the pre-flight checklist §3, the night is dropped rather than read. ZAN therefore has 58 nights.

**D5 (02:03 UTC 2026-12-17, before any primary result was seen: the primary analysis was still fitting and had printed only model-family choices). Exploratory additions requested by the project owner via the parent session.** These are labelled EXPLORATORY. They are reported in a separate section of results.md and the verdict, and do not change the hashed primary test or the pre-registered verdict rule.
- E-b. A level-free HANDz baseline: the 260 within-night robust-z features (z + zroll5; the 130 raw absolute-level features dropped). LOLO UBM+HANDz vs HANDz, the same tuned model procedure as the primary arms.
- E-c. Within-lab vs cross-lab: inside each lab, 5-fold CV grouped by night (subject-held-out), for HAND, UBM+HAND, HANDz and UBM+HANDz, with the same model family and hyper-parameters chosen for that arm in the LOLO fold where that lab was held out. Δ(within-lab) is compared with Δ(cross-lab, LOLO) per lab and pooled. This asks whether human sleep shows the mouse pattern (UBM helps within a lab only).
- E-a. The UBM "base" encoder (and PERM-base, seed 7), token mean, as an extra arm. Base runs at about 7 windows/s here, and the raw nights were deleted after caching, so base is run on a re-downloaded subset if time allows: one central 8-s window (onset+11 s) per epoch, ≤ 60 epochs per night (the same tuning subsample rule), 35 Hz low-pass as primary. The arms are Base, PERM-base, Base+HAND, HAND, all on that same subset, LOLO. Attention pooling only if time allows (it needs a trained pooling head).
- E-d. Lab identification from base features vs HAND (and small UBM) on the same subset, with the same probe as K1.

**D6 (02:58 UTC, before any primary result was seen). Out-of-memory restart.** The first analysis run was OOM-killed (cgroup limit) while fitting the derived arms. It had saved nothing, because predictions were only written at the end. analyze.py now checkpoints each (arm, held-out lab) fit to results/fits/ and runs the derived arms with 2 workers instead of 3. Models, seeds, data and statistics are unchanged, so the refits reproduce the same choices (identical model-family choices were logged in the first run's log, kept as results/analyze_log_run1_oom.txt). The new analyze.py hash is appended to 00_hashes.txt.
Addendum 05:20 UTC: a second OOM hit while fitting UBMpc+HAND (1,926 dims) with 2 workers. Derived arms now use 1 worker. 38/40 fits reused from checkpoints. Still before any result was seen.

**D7 (07:02 UTC).** To run the exploratory analyses alongside the base-encoder build within 16 GB, analyze_explore.py uses 2 workers and run_base.py builds one night at a time. These are compute settings only. The primary result was known by then (written at 07:00), but these settings don't change any estimate.

**D8 (08:55 UTC, before any exploratory result).** With tuning, E-b took about 2 h per fit under CPU contention with the base build (about 8 h in all). E-b now reuses the per-fold model choice of the parent primary arm (HANDz ← HAND, UBM+HANDz ← UBM+HAND), the same rule the pre-registered derived arms use. E-c uses 3-fold (not 5-fold) night-grouped CV within each lab. In the aborted tuned run the inner tuning had also picked GBM for HANDz (seen in the process state), consistent with the reused choices.
D8 addendum (09:22 UTC): the explore run is restarted with OMP_NUM_THREADS=1 per worker, because OpenMP oversubscription made fits about 30x slower. A compute setting only.
