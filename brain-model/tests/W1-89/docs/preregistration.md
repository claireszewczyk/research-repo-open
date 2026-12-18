# Pre-registration: #89. Does hypnosis read as "N1" to a human sleep probe on frozen UBM embeddings?

**Written 2026-12-16, before any hypnosis EEG (ds004572 or ds006437) was downloaded.**

State at the time of writing:
- Downloaded: the sleep training set (BOAS, ds005555, 48 nights), the ds004572 behavioural/condition CSV (`sourcedata/PLB_HYP_data_MASTER.csv`, used only for the condition order and ratings, never free text), dataset READMEs, BIDS sidecars and S3 file listings.
- Run: the pipeline end to end on synthetic data, the UBM encoder on random tensors for speed, and the BOAS embedding builder. No probe has been fit on real BOAS features, and no S1 number exists yet.

The SHA-256 of this file is in `docs/preregistration.sha256`. Deviations go in `docs/deviations.md`, each logged before the result it could affect is looked at.

Lane: round 2 idea **#89** only. Nothing here touches #38 or its mouse kill tests (#139, #82, #147, #83, #104, #96, #101).

## Data (verified against the OpenNeuro S3 listing on 2026-12-16)

| Role | Dataset | What's used |
|---|---|---|
| Sleep probe training | **ds005555 BOAS** (Bitbrain, Zaragoza; CC-BY, consented). **Swapped in for ds006695** (forehead patch, 3 ch) because it is scalp PSG with 3-scorer consensus AASM stages including N1 | 48 nights, one per person (first night per `pid`). PSG F3, F4, C3, C4, O1, O2 (M1-referenced, 256 Hz). `stage_hum` 0=W, 1=N1, 2=N2, 3=N3, 4=R (8 dropped). The key is undocumented and is checked spectrally before use. Per night: all N1 epochs, up to 120 W, 100 N2, 100 N3, 100 R (seeded). One 8-s window centred in each 30-s epoch |
| Primary | **ds004572** (Kekecs lab, ELTE Budapest; CC0). 52 EEG subjects, BrainProducts 64 ch, 1000 Hz | Per subject: baseline1 (5 min eyes-closed rest), 4 trials (induction k + experience k, k = presentation order 1–4), baseline2 (5 min eyes-closed rest). 2×2 balanced placebo: `trial_type_k` ∈ {TRUE (conventional induction), sham (unconventional)}, `description_type_k` ∈ {hypnosis, control}, `hypnosis_depth_k` 0–10. Linked through the CSV's `bids_id` → `sub-XX` |
| Second | **ds006437** (UCSD LIGHT hypnotherapy; CC0). 9 subjects, BioSemi 64 ch, average reference | Visits ses-1/4/8: 5-min **eyes-open** baseline, then a ~30-min guided-imagery hypnotherapy with hypnotherapist key presses (I induction, D descend, P, S, C, L, R, N, B, A ascend, F finish) |

**Swap/limitation log (before primary download):** ds006695 → ds005555 for training (better: scalp, N1 labelled). The ds006437 baseline is eyes-open (from its `code/g_bids_script.m`). The better second set (Mendeley 24bcvgy4h3, with eyes-closed rest) is on a blocked host.

## Shared methods

- **Channels and reference.** The 6 channels F3, F4, C3, C4, O1, O2 are shared by all three sets. Each is re-referenced to the **common average of those 6**, which makes M1-, FCz- and average-referenced recordings identical up to noise. Resampled to 200 Hz with MNE.
- **One recording per subject-session.** BOAS: the night. ds004572: all 10 files concatenated in protocol order. ds006437: each visit's baseline + hypnotherapy. Non-overlapping 8-s windows, skipping 4 s at each file junction. Then the official `universal_brain.load_processor("small", device="eeg")` (0.1–75 Hz band-pass, notch, robust scaling per recording, clip ±20, MNI positions).
- **Model.** UBM small, EEG input, frozen. Mean over output tokens gives 384-d.
- **Feature sets.** **UBM**. **PERM** seeds 0/1/2 (every parameter tensor permuted; round 1 code). **HAND13** (round 1's 9 features plus log theta/alpha, log (δ+θ)/(α+β), occipital relative alpha, sigma 11–16 Hz). **TA**: the single log theta/alpha ratio, used raw with no probe (higher = drowsier). **UBM4/HAND4**: the same on C3, C4, O1, O2 only.
- **Sleep probe.** StandardScaler + multinomial LogisticRegression (L2, class_weight balanced), 5 classes W/N1/N2/N3/R. C from {1e-3, 1e-2, 1e-1, 1, 10} by grouped (person) 3-fold inner CV. The final probe is fit on all 48 BOAS people and applied **zero-shot** (no refit, no recalibration) to every hypnosis window. Score = **P(N1)**.
- **Holdouts.** BOAS S1 is evaluated with 5-fold GroupKFold by person. Hypnosis tests are all within subject, with subject as the unit of inference.

## Hypotheses and tests (Holm–Bonferroni over P1–P6, α = 0.05 family-wise)

Unit: per subject, per trial, the mean P(N1) over its induction + experience windows (UBM probe unless stated).

- **P1 (primary, hypnosis vs sham).** Fixed-effects OLS on trial means: y ~ subject + true + label + position. H1: b_true > 0. Null: within-subject permutation of the true/sham assignment over that subject's 4 trials, keeping 2/2 (10,000 reps). One-sided. Effect size: dz of position- and label-adjusted per-subject true−sham differences. Also reported: raw paired difference with Wilcoxon.
- **P2 (vs time-matched eyes-closed rest).** Per subject: mean over the 4 trials of (trial mean − rest value interpolated between baseline1 at position 0 and baseline2 at position 5). One-sided sign-flip test (10,000).
- **P3 (expectation: "hypnosis" vs "control" label).** As P1 with label as the tested factor. One-sided.
- **P4 (beats handcrafted).** dz_P1(UBM) − max(dz_P1(HAND13 probe), dz_P1(TA)) > 0, with a subject bootstrap (2,000), one-sided p = share ≤ 0.
- **P5 (beats scrambled weights).** dz_P1(UBM) − max over PERM seeds of dz_P1 > 0, same bootstrap.
- **P6 (second dataset).** ds006437: per subject (averaged over visits), mean P(N1) in the deep phase (from D_pressed + 60 s, after the counting, through B, before A_pressed) − mean P(N1) in the first 180 s after I_pressed. One-sided sign-flip (all 512 sign patterns available with 9 subjects; 10,000 random draws). **Pre-declared limitation:** time-in-session favours this contrast, so P6 can falsify the hypothesis but cannot confirm it. Descriptive only: deep phase vs the same visit's eyes-open baseline.
- **H3 (secondary, not in the Holm family).** Within-subject Spearman between self-rated hypnosis depth and trial P(N1), averaged over subjects. One-sided sign-flip.

## Kill tests

| Id | Premortem reason | Test | Passes if |
|---|---|---|---|
| K7 | Probe N1 is meaningless | BOAS held-out people: UBM N1-vs-rest AUC and macro AUC | N1 ≥ 0.70 and macro ≥ 0.80. Fail → verdict at most WEAK, and BLOCKED if N1 < 0.60 |
| K5 | Any probe says "N1" on foreign data | 200 probes trained on stages shuffled within night (fixed C = UBM's). Each gives (a) a held-out N1 AUC on an 80/20 person split, the **shuffled-label null** for S1, and (b) P1 b and P2 effects on ds004572 | Real S1 AUC > all-but-5% of the null, and the real P1 (and P2) effect > 95th percentile of the shuffled probes |
| K2 | Eye state | Blinks per window and occipital relative alpha, true vs sham (two-sided Wilcoxon). P1/P2 rerun on blink-free windows | Effect keeps sign and one-sided p < 0.05 |
| K3 | Time-in-session | P1 on induction-only and experience-only; P1 without the position covariate; rest drift baseline2 − baseline1; P(N1) by position | Induction and experience both keep the P1 sign |
| K4 | EMG / amplitude | Window P(N1) residualised on relative 30–75 Hz power and log variance (within subject), then P1/P2 | Keeps sign and p < 0.05 |
| K6 | Frontal slow eye movements | UBM4 probe (C3/C4/O1/O2) for P1/P2 | Keeps sign and p < 0.10 |
| K8 | Domain shift | Share of ds004572 rest windows with argmax N2 or N3 | < 0.30 |
| K9 | One subject carries it | Leave-one-subject-out b_true | ≥ 90% same sign |
| K10 | Per-recording scaling | Per-file robust scaling (UBM) for P1/P2 | Keeps sign |
| Align | Wrong file↔condition map | Our C3/C4 absolute alpha per segment vs the authors' `CZ_alpha_<segment>`, within-subject Spearman | Mean ≥ 0.5. Fail → BLOCKED until resolved |
| Key | Wrong BOAS stage key | Relative delta N3 > N2 > N1, and relative beta W > N3 | Holds |

## Verdict rules (fixed now)

- **STRONG:** P1 passes Holm, P4 and P5 pass Holm, K2/K4/K5/K6 survive, K7 passes, and P6 is in the positive direction.
- **WEAK:** P1 or P3 passes Holm but some STRONG condition fails (most likely P4, a HAND tie), or K7 fails while P1 passes.
- **NULL:** P1 and P3 both fail. This includes the case where **P2 alone passes**, which is reported as "the procedure (lying still with headphones, real or sham) reads drowsier than rest, but hypnosis per se does not".
- **BLOCKED:** data unobtainable, the alignment check fails, or K7 N1 AUC < 0.60.

## Predicted numbers (written before seeing any)

- S1 on BOAS held-out people: UBM macro AUC 0.88 and N1-vs-rest 0.78. HAND macro 0.85 and N1 0.74. Best PERM macro 0.82 and N1 0.72. K7 passes.
- P1 true − sham: b ≈ +0.005 P(N1), dz ≈ 0.10, p ≈ 0.25 (**null expected**: the dataset's own authors found few EEG differences between conventional and sham inductions).
- P2 vs time-matched rest: +0.03, dz ≈ 0.35, p ≈ 0.01. HAND/TA similar. It probably passes, and per the rules that is a procedure effect.
- P3 label: dz ≈ 0.05, null.
- P4 and P5: fail (they hinge on P1).
- P6: ds006437 deep − early induction +0.04, p ≈ 0.1 with 9 subjects.
- H3 depth: mean ρ ≈ 0.05, null.
- K2: no blink difference between true and sham. K3: rest drift +0.02 (drowsier at the end).
- **Predicted verdict: NULL** (a procedure effect at most).

## Compute

CPU only, 4 cores, $0 GPU. About 55k windows × (UBM + 3 PERM + UBM4 + per-file UBM). A fresh Python process per subject, raw files deleted after each subject's build, and atomic writes.
