# Pre-registration: idea #30, lithium cell voltage curves read as EEG

**Written 2026-12-16 (around 02:20 UTC), before any primary data was downloaded and before any model was run on battery data.**

Part of "UBM discovery round 2 parallel". Round 2's own pick (#38, mouse sleep) and its kill tests (#139, #82, #147, #83, #104, #96, #101) are not touched here.

## 0. What has been looked at so far (structure pilot)

To pick a window that exists in both labs, I opened exactly three files and read only field names, step names, currents and sampling intervals. I computed no model output and no metric.

- **HUST cell 1-1** (`our_data/1-1.pkl`, pulled with a single ranged read). I looked at the `rul`/`dq`/`data` keys, the step names and three cycles' step statistics. Because I saw its capacity values, **cell 1-1 is excluded from every analysis below.**
- **Aalborg Cell1 Round00 RPT.csv**, the first checkup. SOH is 1.0 by definition, so this carries no label information. It stays in.
- **Severson b1c0** (bsebench parquet). I read its schema and one cycle's steps. Severson is not used (see 1).

Facts used in the design:
- HUST: every cell has the same charge, a 5C constant-current step that stops at a fixed 858 mAh, then 1C CC-CV to 3.6 V. Discharge is a multi-stage protocol that differs per cell. Samples come every 5 s. `dq[cycle]` is the discharge capacity in mAh.
- Aalborg: each `CellN/RoundMM/RPT.csv` has columns Cell, Round, Time (s), Current (A), Voltage, Energy and Temperature, at 1 Hz. The checkup holds a C/4 discharge (45 A), a C/2 CC charge from empty (90 A), a C/2 discharge, a second C/4 charge and discharge, then pulses.

## 1. Datasets (checked against the Hugging Face listing, 2026-12-16)

| Role | Dataset | What it is | Used for |
|---|---|---|---|
| Primary | `bsebench-org/hust-lfp-health-2022-raw`, `raw/our_data.zip` (1,188,136,932 B, 77 pickles) | HUST (Ma, Yuan, Xu 2022), 77 LFP 18650 cells of 1.1 Ah, cycled to end of life, CC BY 4.0 | Training, plus within-lab held-out-cell test. 76 cells (1-1 excluded) |
| Second (other lab) | `bsebench-org/aalborg-forklift-lfp-vilsen-2023-raw`, `raw/yz4pttm73n-2.zip` (1,050,209,853 B) | Aalborg University (Vilsen and Stroe 2023), 3 large prismatic LFP cells aged on a forklift profile, about 54 checkups each, CC BY 4.0 | **Test only.** No fitting, no hyper-parameter choice and no threshold set on it |

Choices logged before download:
- **HNEI rejected as second dataset.** `hnei-relaxation-nmc-lfp-2023-raw` is a rest/temperature relaxation study, not an ageing study. Its 6 LFP cells hardly lose capacity, so there's no SOH range to predict. Aalborg is the one of the two named options with an SOH label.
- **Severson 2019 not used.** It's the same chemistry from a third lab, but its charge policy differs per cell, so no constant-current segment from empty matches HUST's. Its fixed 4C discharge has no counterpart in HUST, where discharge differs per cell. Left as a round-3 option.
- Aalborg has only 3 cells. That is thin, and it is said up front: cross-lab claims rest on about 160 checkups from 3 cells. Per-cell results are required to agree (see 7).

## 2. Labels

- **SOH = capacity / initial capacity** of the same cell.
  - HUST: capacity is `dq[c]`. Initial capacity `Q0` is the median of `dq` over the cell's first 10 cycles.
  - Aalborg: capacity is the charge (Ah, from integrating current) of the first C/4 constant-current discharge, the first contiguous run with current between -46 and -44 A lasting more than 5000 s. `Q0` comes from Round00.
- Cycles with SOH outside [0.5, 1.05] are dropped as glitches, with counts reported.
- The label comes from a **discharge**. The input window comes from a **charge**. They never share samples.

## 3. The signal ("as if EEG") and the window

- **Segment:** the first constant-current charge from the discharged state.
  - HUST: the step named `Constant current charge` (5C).
  - Aalborg: the first contiguous run with current between 88 and 92 A lasting more than 1000 s (C/2).
- **Axis:** voltage is re-indexed against normalised charge passed, q = Q_passed / Q0, so that a 5C and a C/2 charge are compared at the same state of charge rather than the same second.
- **Window (the duration control):** the fixed band **q ∈ [0.10, 0.60]**. Voltage is linearly interpolated at **64 points** evenly spaced in that band. That's close to HUST's native resolution (about 70 samples), and Aalborg's 1 Hz data is brought down to the same 64 points so the two labs share a resolution. If a charge segment never reaches q = 0.60, that cycle has no window and is dropped, with counts reported by SOH bin.
- **To EEG:** the 64 points are cubic-spline upsampled to 1,600 samples and declared as one 8-s window at 200 Hz on channel **Cz** (standard_1020). The window is mirror-padded by 16 s on each side, because the official processor's 0.1 Hz FIR high-pass needs at least 33 s. Each cycle is its own 40-s "recording", so robust scaling is per window and no cycle sees another. The window passed to the processor starts at 16 s and lasts 8 s.
- **Preprocessing** uses the official `universal_brain.load_processor("small", device="eeg")` (band-pass 0.1–75 Hz, notch, robust scaling, clip ±20). Nothing else.

Every window has the same length and the same charge span whatever the cell's capacity, so **file length and duration cannot reach UBM, PERM or LIN-RAW.**

## 4. Representations compared (all with the same probe)

1. **UBM**: frozen `universal_brain.load_encoder("small", device="eeg")`, mean over output tokens, giving 384 dimensions.
2. **PERM**: the same encoder with every parameter tensor's entries permuted, seeds 0, 1 and 2 (round 1's `permuted()`). UBM is compared with the **best** PERM seed on each metric, which is conservative.
3. **HAND**, which **includes the boring twin on purpose:**
   - (a) round 1's 9 `hand_features` on the preprocessed window
   - (b) 5 battery features on the raw 64-point curve in volts: mean voltage, end minus start voltage, standard deviation, and the maximum and position of max of |dV/dq|
   - (c) **DUR** = the length in seconds of the whole charge (CC plus any CV that follows, up to the next rest or discharge). That's the "file length" twin. It is raw seconds, not normalised, as a file length would be.
   - 15 features in all.
4. **LIN-RAW** (the obvious cheat, reported as a baseline): the same ridge probe on the 64 raw voltage values in volts, unscaled.
5. Reference baselines, reported but not tested: **DUR-only** (feature c alone), **LEVEL2** (mean voltage plus end-minus-start), and **CYC** (cycle index, within HUST only).

## 5. Probe and splits

- **Probe:** standardise, then RidgeCV regression on SOH with alpha in {1e-3, 1e-2, …, 1e4}, chosen by 5-fold GroupKFold over **training cells** only.
- **Within-lab (HUST):** 5-fold GroupKFold by cell (seed 0). Each window is predicted by a probe that never saw its cell.
- **Cross-lab:** fit on all 76 HUST cells, predict every Aalborg window. Nothing about Aalborg is used to fit or choose anything. Q0 normalisation is a unit conversion from the cell's own first checkup, not a fit.
- **HUST cycles used:** every cycle with `cycle % 10 == 0`, about 15,000 windows. This is for compute.

## 6. Metrics and tests

- **Primary metric: Spearman ρ** between predicted and true SOH over all test windows. It's rank-based, so it is immune to a constant calibration offset between labs. **Secondary**: MAE, R², AUC for SOH < 0.90 against ≥ 0.90 (when both classes exist), and ρ per cell.
- **Uncertainty:**
  - HUST: cluster bootstrap over cells, 2,000 resamples.
  - Aalborg: cluster bootstrap over blocks of 6 consecutive rounds within each cell, about 27 blocks, 2,000 resamples. Per-cell ρ is also reported.
- **Confirmatory family (Holm-corrected, α = 0.05, one-sided):**
  - **H1** within-HUST: ρ(UBM) > ρ(best PERM)
  - **H2** within-HUST: ρ(UBM) > ρ(HAND)
  - **H3** cross-lab, Aalborg: ρ(UBM) > ρ(best PERM)
  - **H4** cross-lab, Aalborg: ρ(UBM) > ρ(HAND)

  The p-value is the bootstrap fraction of differences ≤ 0.
- **Shuffled-label null (required, not in the Holm family):** 200 repeats. HUST training labels are permuted across windows, the UBM probe is refit (alpha re-selected), and Aalborg ρ (and held-out HUST ρ) are recomputed. p = (1 + #{null ≥ observed}) / 201. UBM must give p < 0.05 on Aalborg.

## 7. Decision rule (verdict)

- **Gate S1 (sanity):** within-HUST ρ(UBM) ≥ 0.60. If it fails, the battery-as-EEG representation is declared **uninterpretable**, not null.
- **STRONG** needs all of:
  - H3 and H4 significant after Holm
  - Aalborg ρ(UBM) ≥ 0.50
  - the null p < 0.05
  - ρ(UBM) > 0 in each of the 3 Aalborg cells
  - Aalborg ρ(UBM) ≥ ρ(LIN-RAW) as a point estimate
  - kill tests K2 and K3 passed
- **WEAK:** H3 significant (UBM beats scrambled weights across labs) and the null p < 0.05, but H4, LIN-RAW or a kill test fails. Also WEAK if only H1 or H2 holds (within-lab only).
- **NULL:** H3 not significant, or the Aalborg null p ≥ 0.05.
- **BLOCKED:** the data or model can't be run.

## 8. Kill tests (from the premortem, docs/premortem.md)

- **K1 (rate/protocol mismatch).** Repeat the cross-lab test using Aalborg's **C/4** charge (the second CC charge, 44–46 A), with everything else fixed. If UBM's Aalborg ρ changes sign between C/2 and C/4, the cross-lab result is protocol-fragile, and that is reported as a fail.
- **K2 (residual duration/knee leak).** Shift the band to q ∈ [0.05, 0.45], further from the top-of-charge knee where a lower-capacity cell's voltage rises sooner. UBM's cross-lab ρ must stay > 0 and above best PERM (point estimate). Also on HUST, the partial Spearman of UBM predictions with SOH, controlling for DUR and for cycle index, must be > 0.
- **K3 (just voltage level or IR).** UBM must beat LEVEL2 within-HUST (point estimate). UBM's input is robust-scaled, so it cannot see the absolute level. If LEVEL2 matches it, UBM adds nothing.
- **K4 (cycle-count confound).** Report CYC within HUST, and the within-cell partial correlation of UBM predictions with SOH given cycle index (the median over cells). This one is diagnostic, not a pass/fail on its own.
- **K5 (resolution fingerprint).** Rebuild with a 32-point grid instead of 64. UBM's Aalborg ρ must keep its sign. A sign flip means the result rides on interpolation detail.

## 9. Predicted numbers (written before seeing anything)

| | HUST within-lab ρ | Aalborg cross-lab ρ |
|---|---|---|
| UBM | 0.85 | 0.30 |
| best PERM | 0.80 | 0.20 |
| HAND (with DUR) | 0.95 | 0.60 |
| LIN-RAW | 0.95 | 0.30 |

**Predicted verdict: NULL.** UBM probably won't beat HAND across labs, since DUR and voltage level dominate, and the 10x rate gap probably breaks everyone's transfer. My best guess is that UBM edges PERM within HUST but not across labs.

## 10. Reported regardless of outcome

Every ρ, MAE, R², AUC, confidence interval, and raw and Holm p. Per-cell Aalborg results, all kill tests, null distributions and dropped-window counts. Nulls go in the headline if that's what happens. Deviations are logged in docs/deviations.md before the results are looked at.

## Rules

Public, de-identified battery data under CC BY 4.0. UBM weights are CC BY-NC, so this is non-commercial research. Encoder only, CPU only, $0 GPU.
