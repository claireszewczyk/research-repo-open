# Pre-registration: W4 sleep at the edges of life

Written 2026-12-17, before any model was fitted or scored on real labels. Its SHA-256 goes in docs/00_hashes.txt before analysis starts. The only things done on real data before this file was written are listed here.
- Participants.tsv ages were read to define the groups.
- Events files were checked for the presence of a stage column.
- Features and embeddings were extracted from the recordings by `code/build.py`, which does no fitting and no scoring.
- One timing pilot (ds005555 sub-12) checked array shapes and finiteness.
- A synthetic-data dry run of `analyze.py` checked timing.

## Question

Does frozen UBM add to expert handcrafted sleep features for sleep staging in (a) infants/children and (b) older adults (65+)? Each dataset is analysed separately, with subjects (persons) held out, never across labs. The secondary question is whether the gain is bigger at the age edge than in younger adults of the same lab.

## Data (pre-flight result)

- **(a) Infants/children: BLOCKED.** No reachable, licensed sleep EEG with expert stage labels exists on OpenNeuro S3 or HF; see premortem.md and README.md for the by-hand list. Kill test K5 (infant movement) is therefore not applicable.
- **(b) Older adults, two datasets, analysed separately:**
  - **OLD-Z:** OpenNeuro ds007181 (CC0). PSG, 3-scorer majority AASM stages (W, N1, N2, N3, REM). Everyone aged ≥ 65 with PSG: 22 people aged 65-70 (12 controls, 10 zoster-neuralgia patients), one night each. 5 outer folds.
  - **OLD-B:** OpenNeuro ds005555 BOAS (CC0). acq-psg, `stage_hum` (3-scorer majority, codes 0-4 = W, N1, N2, N3, R). Everyone aged ≥ 65: 12 people (pids), 27 nights. Grouped by pid. 6 outer folds.
- **Same-lab references:**
  - **YOUNG-B:** ds005555, 32 people aged 18-35 drawn at random (seed 7) from the 64 young pids, one night each (their lowest-numbered night). 5 folds.
  - **MID-Z:** ds007181, all 37 people aged 44-64 with PSG. 5 folds.
  - These references are the "young-adult reference within ds005555" the brief asks for. The ds007181 mid-age group is the closest same-lab contrast there, since that lab has nobody under 44.
- **Channels:** F3, F4, C3, C4, O1, O2 for both datasets. ds007181 is mastoid-referenced, renamed from "F3-M2" and similar. EOG and chin EMG are used only for EXG arms and are never given to UBM.

## Epochs and features (code/build.py)

- **Epoch sampling.** Every 30-s scored epoch is classified as W-before-sleep-onset, W-after-sleep-onset (WASO: W between the first and last sleep epoch), N1, N2, N3 or R. Up to 30 epochs per class are drawn per recording, seeded by recording name.
- **HAND** is computed on the µV signal (0.3 Hz high-pass, 50/60 Hz notch, 200 Hz), full 30-s epoch, 6 channels. Its blocks are:
  - the CHECK home-turf per-channel block: log and relative band powers delta to gamma plus sigma, 1/f slope and offset, Hjorth, line length, spectral entropy, SEF90, PAF, skew, kurtosis
  - a sleep-expert block per channel: fraction of 1-s segments with 0.5-2 Hz peak-to-peak above 75 µV, median and max SO peak-to-peak, spindle-band envelope max/median and time above 2× median, delta/beta, theta/alpha, power below 1 Hz
  - coherence: mean over all pairs plus homologous pairs, 5 bands
  - In total 206 features. Absolute level is included, per CHECK preprocessing. Duration is constant at 30 s.
- **HANDz** is HAND z-scored per recording, using the mean and SD over all scored epochs of that night (label-free).
- **EXG / EXGz** are EOG and EMG features: band powers, log variance, line length and burstiness, plus EOG cross-correlation in ds007181. EXGz is z-scored the same way as HANDz.
- **T (time-of-night)** is hours since recording start and hours since sleep onset.
- **UBM-small and UBM-base:**
  - `load_encoder(size, device="eeg")` with `load_processor(size, device="eeg")`, applied per recording.
  - Two 8-s windows at epoch onset +7 s and +15 s, token-mean pooled, then averaged.
  - PERM versions have each weight tensor's entries permuted within the tensor (seed 7).

## Arms

HAND, HANDz, S, B, S-PERM, B-PERM, S+HANDz, B+HANDz, S-PERM+HANDz, B-PERM+HANDz, B+HAND, EXGz, HANDz+EXGz, B+HANDz+EXGz, HANDz+T, B+HANDz+T.
- References (YOUNG-B, MID-Z) run HAND, HANDz, S, B, S+HANDz, B+HANDz, S-PERM+HANDz and B-PERM+HANDz on stage5 only.
- Every arm uses the same readout: StandardScaler, then multinomial or binary logistic regression with class_weight="balanced". C is chosen from {1e-3, 1e-2, 1e-1, 1} by inner 3-fold person-grouped CV inside each outer training fold.

## Tasks

1. **stage5:** 5-class W/N1/N2/N3/R. Metric is Cohen's kappa on pooled out-of-fold predictions.
2. **n1:** N1 vs all other epochs (older groups only). Metric is AUC.
3. **waso:** among epochs between sleep onset and the last sleep epoch, W vs sleep (older groups only). Metric is AUC.

## Primary test (one per older dataset; Holm over the 2 datasets)

- Δ = κ(B+HANDz) − κ(HANDz), stage5, persons held out.
- **p-value:** a one-sided permutation test. The null shuffles UBM-base rows within each person, which breaks the UBM-label link while keeping HANDz and the UBM marginal distribution. The model is refitted at the per-fold C chosen in the real run, with 200 reps. p = (1 + #{Δnull ≥ Δobs}) / 201.
- **Holm** is applied over OLD-Z and OLD-B at α = 0.05.
- **Also reported:**
  - person-cluster bootstrap 95% CI of Δ (2000 reps, fixed OOF predictions)
  - a 200-rep shuffled-label null (labels permuted within person, fixed C) for κ(B+HANDz)

## Power (honest)

- CHECK home-turf gave Δκ CI +0.011 to +0.067 with 40 people, so SE ≈ 0.014. Scaling by 1/√n gives SE ≈ 0.019 for n = 22 and ≈ 0.026 for n = 12.
- For a true Δ = +0.02 at one-sided α = 0.025, power is about 18% (OLD-Z) and about 12% (OLD-B).
- For Δ = +0.037 (the home-turf size), power is about 48% and about 29%.
- The 80%-power minimum detectable effect is about +0.054 (OLD-Z) and about +0.073 (OLD-B).
- **The design cannot power +0.02, because no larger older-adult sleep set with stages is reachable.** A null here means "no large gain (> ~0.05)", not "no gain".
- The age-edge contrast (old minus young Δ) is even less powered, with SE ≈ 0.03-0.035.

## Thresholds and verdict rules

- **STRONG:** In at least one older dataset, all of the following hold, and the other dataset's Δ is not negative beyond its CI.
  - Holm p < 0.05
  - Δ ≥ +0.02
  - bootstrap CI lower bound > 0
  - no kill test (K1-K4, K6) fires
  - S1 shows Δ_old − Δ_ref > 0 with a CI excluding 0
- **WEAK:** Holm p < 0.05 and Δ > 0 in at least one dataset, but some STRONG condition fails short of a kill. For example: Δ < 0.02, no age-edge excess, or the other dataset disagrees.
- **NULL:** neither dataset passes Holm.
- **KILLED:** a dataset passes Holm but a kill test fires decisively.
- **BLOCKED** applies to the infant arm.

## Kill tests (on the primary contrast, each older dataset)

- **K1 PERM.** Δ_PERM = κ(B-PERM+HANDz) − κ(HANDz). Fires if Δ_PERM ≥ Δ − 0.01.
- **K2 amplitude.** Δ_raw = κ(B+HAND) − κ(HAND) is reported next to Δ, along with whether HANDz beats HAND. Fires if Δ_raw ≥ 0.02 while Δ < 0.01, meaning the apparent gain over raw HAND is closed by z-scoring. It also fires if B+HANDz does not beat max(κHAND, κHANDz) by at least 0.01 when Δ is otherwise significant.
- **K3 EOG/EMG.** Δ_EXG = κ(B+HANDz+EXGz) − κ(HANDz+EXGz). Fires if Δ_EXG < Δ/2. The EXGz-only κ is also reported.
- **K4 concentration.** Per-person Δκ is computed on fixed OOF predictions. Fires if dropping the 2 people with the largest per-person Δ makes pooled Δ ≤ 0, or if fewer than half the people have per-person Δ > 0.
- **K5 infant movement.** N/A (infant arm BLOCKED).
- **K6 time-of-night twin.** Δ_T = κ(B+HANDz+T) − κ(HANDz+T). Fires if Δ_T < Δ/2.

## Secondary (all labelled exploratory-secondary; Holm within each family)

- **S1 age edge:**
  - Δ_old − Δ_young within ds005555 (OLD-B vs YOUNG-B), using an independent person-cluster bootstrap of each group's Δ (2000 reps) and the CI of the difference.
  - The same for ds007181 (OLD-Z vs MID-Z).
  - A size-matched check: Δ in YOUNG-B on 20 random 12-person subsamples, refitted, against OLD-B's Δ.
- **S2 UBM-small vs base:** κ(S+HANDz) vs κ(B+HANDz) and κ(S) vs κ(B), with bootstrap CIs, in every group.
- **S3 N1 and WASO:** ΔAUC (B+HANDz vs HANDz) for n1 and waso in OLD-Z and OLD-B. Person-cluster bootstrap CI and bootstrap p (fraction ≤ 0), with Holm over these 4.
- **S4 robustness in OLD-Z:** Δ within controls only and within patients only. Reported, with no group claims.

## Predictions (made before seeing any result)

| Quantity | OLD-Z | OLD-B | YOUNG-B | MID-Z |
|---|---|---|---|---|
| κ HAND | 0.60 | 0.62 | 0.68 | 0.62 |
| κ HANDz | 0.62 | 0.63 | 0.69 | 0.63 |
| κ B+HANDz | 0.64 | 0.65 | 0.72 | 0.65 |
| Δ primary | +0.02 (−0.01 to +0.05) | +0.02 (−0.02 to +0.06) | +0.03 | +0.02 |
| Δ PERM | +0.005 | +0.005 | | |
| N1 AUC HANDz → B+HANDz | 0.80 → 0.82 | 0.80 → 0.82 | | |
| WASO AUC HANDz → B+HANDz | 0.90 → 0.91 | 0.90 → 0.91 | | |

- Age-edge excess (Δ_old − Δ_ref): about 0, with CI spanning 0.
- Base vs small: base better by about +0.01 κ.
- Most likely verdict: NULL (about 60%), then WEAK (25%), KILLED (10%), STRONG (5%).

## Ethics and scope

- Public, consented, de-identified CC0 data only, all read from s3.amazonaws.com.
- No re-identification and no medical or developmental claims about anyone. ds007181's patient/control labels are never used as a target.
- UBM weights are CC BY-NC, so this is non-commercial method research on CPU only.
