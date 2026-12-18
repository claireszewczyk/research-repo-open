# W5 within-lab sleep meta-analysis

A parallel round-2 session of the UBM discovery project: "the within-lab sleep gain, nailed down". It is a confirmatory, pre-registered, random-effects meta-analysis across labs of whether frozen UBM-base adds to strong handcrafted sleep features, within each lab with people held out.

**Result: NULL** (see `verdict.md`).
- Pooled Δκ is +0.028, but the 95% HKSJ CI is −0.013 to +0.070, with I² 66%.
- The gain is real-looking in SURREY (+0.063) and HMC (+0.054). BOAS is +0.037, mostly two people. EESM19 is +0.003 and ZAN −0.013.
- Learned weights vs scrambled weights: +0.018 (CI includes 0).
- A tuned GBM on HAND+HANDz gains +0.064 by itself, and UBM adds +0.008 on top.
- EOG/EMG, time of night and single-lab kills do not fire, and the gain isn't N3.

**Another round?** No (see verdict.md).

## Design in one paragraph

Five labs passed a pre-registered inclusion rule. A lab is analysed on its own and never pooled at the data level:
- BOAS ds005555: 50 people
- ZAN ds007181: 50
- HMC on Hugging Face (CC BY 4.0): 50
- SURREY ds005207: 19
- EESM19 ds005185: 19

Each night has six label-free runs of 16 epochs, giving ≤72 anchors with ±2-epoch context, at natural stage proportions.

- **Baseline:** HAND (W4 edges `hand_sleep`, keeps raw µV) plus HANDz (z-scored per night on 150 evenly spaced epochs).
- **Arms:** + UBM-base / UBMz-base / PERM-base / PERMz-base and the same with small. PERM means weights permuted within each tensor, seed 7.
- **Probe:** fixed L2 logistic regression, C = 0.1, balanced classes, 5-fold person-grouped CV, the same folds for every arm.
- **Kill arms:** +EXG/EXGz, +time features, and a pre-registered tuned LightGBM.
- **Statistics:**
  - Per-lab paired subject bootstrap (2000).
  - DerSimonian–Laird random effects with a Hartung–Knapp CI as primary.
  - SESOI +0.015 with equivalence-style reporting.
  - Holm over 8 secondaries.
  - Six kill tests, leave-one-lab-out, leave-two-people-out.
  - A 200-rep shuffled-label null per lab, on a reduced pipeline (D9).

## Layout

- `verdict.md`: one paragraph, starting NULL. `dinner_version.md`: plain-language version.
- `docs/`
  - `preregistration.md`: written and hashed at 10:47 UTC, before any score. It was uploaded to Drive at 10:48 as `00_hashes_at_preregistration.txt` plus the prereg.
  - `00_hashes.txt`: hashes at pre-registration, plus the analysis code hashes appended before it read real data.
  - `premortem.md`: skeptic's demands, boring twins, premortem and kill tests.
  - `deviations.md`: D0–D10, all logged before results were seen. The main one is D9, the reduced shuffled-label null.
  - `results.md`: the full write-up.
- `results/`
  - `summary.json`: every statistic and the mechanical verdict.
  - `tables.md`: everything in readable tables.
  - `scores.csv`: kappa, balanced accuracy and per-stage F1 for every arm × lab.
  - `per_lab_contrasts.csv`: every contrast per lab, with bootstrap CI.
  - `per_person_kappa.csv`.
  - `forest_plot.png`.
  - `null/`: 200 reps × 5 labs.
  - `oof/`: every out-of-fold prediction (in the zip), plus the GBM tuning choices.
- `code/`
  - `rerun_all.sh`: the one rerun script, which is resumable.
  - `make_lists.py`: the seeded night order. `s3list.py`.
  - `build.py` + `lib.py`, run by `run_build.sh`: one fresh process per night, atomic, deletes downloads. `run_build_slice.sh` is an operational helper (D6).
  - `analyze.py`: LR/GBM arms, with a `--dry` synthetic check.
  - `null_fast.py` (D9).
  - `stats.py` + `meta.py`: bootstrap, meta-analysis, kills and the forest plot.
  - `make_tables.py`. `power.py`.
- `meta/`: S3 listings, seeded orders and failed lists.
- `W5_within_lab_sleep_meta.zip`: all of the above. Cached features (about 120 MB, `DATA_DIR/w5m/work/emb`) are left out because of the upload cap. `rerun_all.sh` rebuilds them in about 3 h on 4 CPUs, plus about 1.5 h of analysis.

## Caveats

- Five labs is few. HKSJ is deliberately conservative, and the DL-z CI also includes 0.
- In the G1 arm, UBM enters the GBM as 32 PCs per epoch, so S4 may understate what full embeddings add to a GBM.
- Kappa uses natural stage proportions, unlike earlier sessions' class-balanced samples. Values are therefore not directly comparable with home-turf or W4 numbers.
- HMC was low-passed at 35 Hz to remove its two-filter confound.
- UBMz statistics come from the night's 96 embedded epochs. These are label-free and spread over the night, but they are not the whole night.
- The shuffled-label null uses a reduced pipeline (D9) and is noisy.

## By-hand list (not used: blocked host, registration or licence decision)

1. **NSRR (sleepdata.org), registration plus DUA:** SHHS, MrOS, SOF, CFS, MESA. These are the way to get the ~15+ labs or cohorts needed to settle a lab-dependent +0.03.
2. **PhysioNet (blocked here):** Sleep-EDF Expanded, CAP Sleep Database. The HMC original is also there; the Hugging Face mirror was used instead.
3. **MASS (Montreal), registration.**
4. **Hugging Face mirrors with no licence:** `maia-grupo25/sleep-edfx-data` (Sleep-EDF) and `braindecode/isruc-sleep` (ISRUC). These are usable if you approve a licence decision.
5. **Same-lab extras not used under rule 6:** EESM17 (ds004348) and EESM23 (ds005178), both Aarhus.

## Rules followed

- Public, consented, de-identified data only: CC0 OpenNeuro via `s3.amazonaws.com`, plus HMC from its CC BY 4.0 Hugging Face mirror (approved in known_bad_v3 §C).
- No blocked host was used or worked around, and no form was filled in.
- CPU only, $0. UBM weights are CC BY-NC, so this is non-commercial method research.
- No medical claims. ds007181's patient/control labels and HMC's clinical context were never used.
- Stayed in my lane: no cross-lab transfer, no wake-vs-N1 onset, and no EOG/EMG-removed staging. EXG appears only as a kill-test baseline.
- Nothing was emailed, submitted or posted.
