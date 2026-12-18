# Results, round 2: a human-only brain model does not recognise mouse sleep

**Headline: NULL.** By the pre-registered rule, the frozen Universal Brain Model, probed on human sleep, does **not** tell mouse NREM sleep from wake zero-shot. It scores **0.42, below chance**, while nine handcrafted features score 0.78 and one delta-power feature 0.70.

It does rank mouse REM above NREM (0.86). But one delta-power feature does that as well (0.88), and the result doesn't survive Holm correction.

The most dangerous finding is a made-up number. Changing the *declared* position of the mouse electrode from Fp1 to Oz turns 0.42 into 0.86, a result that would have looked like a discovery.

- **Pre-registration:** `docs/04_preregistration.md`, SHA-256 `60298884d289…`, committed in `45dc57f` before any primary data was downloaded.
- **Deviations:** `docs/06a_deviations.md`. All were engineering fixes (memory, sharding, file names) made before any metric was computed.
- **Raw numbers:** `results/s1_human_sanity.json`, `primary_family_A.json`, `kill_family_B.json`, `descriptive.json`, `verdict.json`, plus the exploratory `exploratory_position_sweep.json`.
- **Compute:** CPU only, 4 cores, **$0 GPU**.
- **Data actually used:**
  - 19 humans (16,277 windows)
  - 92 mice from 5 labs (51,274 windows: 18,006 wake, 18,245 NREM, 15,023 REM)
  - 6 of 12 rats (1,179 windows; the other 6 had no qualifying immobility bouts under the pre-registered rule)
  - a phantom head (240 windows over 6 conditions)

## The sanity check passed (S1)

On held-out humans (5-fold, split by person), the probe works and UBM is clearly best. That matters, because it means the human side of the bridge holds.

| Features | Macro AUC, held-out humans |
|---|---|
| **UBM-small** | **0.847** |
| Handcrafted (9) | 0.782 |
| Scrambled weights (best of 3) | 0.672 |
| Delta power only | 0.535 |

## Family A: confirmatory tests (Holm over 6)

Metric: mean per-mouse (or per-rat) AUC, zero-shot. p for "> chance" comes from 200 shuffled-human-label refits (smallest possible p = 1/201). p for "> control" comes from a paired bootstrap over animals (2,000 resamples).

| Test | Question | UBM | Control | p (raw) | p (Holm) | Result | I predicted |
|---|---|---|---|---|---|---|---|
| P1 | Mouse NREM vs wake | **0.421** | null mean 0.482 | 0.59 | 1.00 | **null (below chance)** | 0.85 |
| P2 | P1, UBM > scrambled | 0.421 | 0.454 | 0.98 | 1.00 | null | UBM wins |
| P3 | P1, UBM > handcrafted | 0.421 | **0.784** | 1.00 | 1.00 | null (handcrafted wins by 0.36) | tie |
| P4 | Mouse REM vs NREM | **0.864** | null mean 0.480 | 0.025 | 0.12 | not significant after Holm | 0.78 |
| P5 | P4, UBM > handcrafted | 0.864 | 0.501 | 0.001 | **0.003** | **significant**, but see the danger list | HAND wins |
| P6 | Rat: long-still vs short-still windows | 0.561 | null mean 0.500 | 0.040 | 0.16 | not significant after Holm (6 rats) | 0.60 |

## Family B: kill tests (Holm over 7)

| Test | Question | UBM | Comparison | p (Holm) | Result |
|---|---|---|---|---|---|
| K1 | P1, UBM > delta-only | 0.421 | 0.696 | 1.00 | null. One feature beats the brain model |
| K2a | NREM vs **quiet** (lowest-EMG) wake, > 0.5 | 0.401 | 0.5 | 1.00 | null (below chance) |
| K2b | K2, UBM > handcrafted | 0.401 | 0.778 | 1.00 | null |
| K3a | P1, real > phase-randomised | 0.421 | surrogate 0.489 | 1.00 | null. Surrogates score *higher* |
| K3b | P4, real > phase-randomised | 0.864 | surrogate 0.920 | 1.00 | null. Surrogates score *higher* |
| K8 | Rat, UBM > handcrafted | 0.561 | 0.566 | 1.00 | null (tie) |
| K9 | Mouse REM scored more wake-like than NREM | **0.615** | 0.5 | **0.004** | **significant, as predicted** |

## Descriptive checks (no p-values)

| Check | What happened |
|---|---|
| K4, time reversal | No change (P1 0.421 → 0.420; P4 0.864 → 0.864). The model ignores time direction here. |
| **K5, position Fp1 → Oz** | **P1 0.421 → 0.862; P4 0.864 → 0.922.** The fictional electrode coordinate matters more than anything else in the study. |
| K6, each lab | UBM P1 is below 0.5 in 4 of 5 labs (0.31–0.41); lab_3 is 0.56. Handcrafted beats UBM in every lab. **0 of 5** labs pass. UBM P4 sits at 0.70–0.89 in every lab, and delta-only at 0.81–0.98. |
| K10, phantom head | Every condition is called **wake** (93–99%), including brain-only (P(NREM)+P(REM) = 0.07). **No danger flag.** But the probe also calls 97% of real mouse windows wake (49,514 of 51,274), so "wake" is its default for anything that isn't human. |
| K11, playback speed | UBM P1 gets worse as playback speeds up (0.42 at ×1, 0.29 at ×2, 0.21 at ×3; 0.36 at ×0.5). UBM P4 peaks at ×3 (0.93), and handcrafted P4 also rises there (0.83). No speed rescues NREM vs wake. |
| UBM-tiny | P1 0.358, P4 0.652. Same direction, weaker. |
| Rat, all features | UBM 0.561, handcrafted 0.566, delta 0.580, scrambled 0.516–0.563. Nothing separates. |

![Zero-shot results](../figures/fig1_zero_shot_mouse.png)

![Per lab](../figures/fig2_per_lab.png)

![Kill tests](../figures/fig3_kill_tests.png)

## Exploratory, post hoc: is the electrode-position effect a fluke? (not pre-registered)

Written and run **after** the pre-registered results were known. Script: `code/exploratory_positions.py`. Output: `results/exploratory_position_sweep.json`. Same 51,274 mouse windows, same human probe (trained with the human channel at Fp1). Only the declared mouse position changes.

| Declared position | NREM vs wake | REM vs NREM | Share of windows called wake |
|---|---|---|---|
| **Fp1 (pre-registered, matches the human training position)** | 0.42 | 0.86 | 97% |
| Fz | 0.38 | 0.30 | 41% |
| Cz | 0.36 | 0.28 | 1% |
| Pz | 0.17 | 0.11 | 1% |
| **Oz** | **0.86** | **0.92** | 0.4% |
| C3 | 0.44 | 0.54 | 0% |
| T7 | 0.72 | 0.53 | 0% |
| O1 | 0.60 | 0.68 | 3% |
| *Handcrafted / delta-only (no position)* | *0.78* | *0.88* | n/a |

The same signal gives NREM-vs-wake AUCs from **0.17 to 0.86**, and REM-vs-NREM from **0.11 to 0.92**, depending only on a coordinate a human typed in. The share of windows called wake goes from 97% to 0%. Only **1 of 8** positions (Oz) beats both position-free controls. A researcher who tried positions until one worked would have found Oz and reported a discovery. Even the matched position (Fp1, where the human training channel sat) fails NREM vs wake.

![Position sweep](../figures/fig4_position_sweep_exploratory.png)

**Reading.** When the input has no true scalp position, UBM's position embedding acts like an arbitrary offset in its feature space. A linear probe trained at one position reads that offset as part of the class signal. So zero-shot transfer from a position-aware brain model to a signal with no real position is close to meaningless unless it's checked across positions, with the spread reported as the answer.

## Weird findings, ranked by danger (a result that could be silently wrong comes first)

1. **The declared electrode position decides the answer (K5 and the sweep).** UBM needs a 3-D coordinate for every channel. A mouse skull screw has no human coordinate, so one has to be invented. That invention moves NREM vs wake from below chance to 0.86, which beats handcrafted features. Had I happened to pre-register Oz, this round would read as a discovery. **Any brain-model transfer to animals or non-brain signals that doesn't report a position sweep should be treated as unverified.** This applies to round 1's ivy and volcano results too, which used C3/C4 and Cz.
2. **P5 is significant and misleading.** "UBM beats handcrafted features at REM vs NREM" is true (0.86 vs 0.50). But a single delta-power feature gets 0.88. The nine-feature probe fails because its human-trained weights don't transfer. The brain model doesn't know anything the delta feature misses. Read alone, P5 looks like a win.
3. **The probe is a ranking, not a scorer.** It calls 97% of mouse windows wake. The AUCs come from small shifts in score *within* each mouse. If a lab applied this probe directly, it would score almost every mouse as awake all the time.
4. **Two near-misses didn't survive Holm.** P4 (raw 0.025) and P6 (raw 0.040). Both are equalled by simple features, so even if they had survived, they wouldn't support the brain-model claim.
5. **The stage key passed its label-only check by 0.3 points.** The results argue the key is right. Delta power ranks NREM above REM at 0.88 and handcrafted features separate NREM from wake at 0.78, exactly as 1 = wake, 2 = NREM, 3 = REM predicts. But it's still an inference, not documentation (`docs/09_by_hand.md` item 3).
6. **Half the rats yielded nothing.** The pre-registered immobility rule (below each rat's 20th percentile of accelerometer variability) breaks stillness into thousands of tiny bouts for 6 rats. The rat test rests on 6 animals.
7. **Loudly null and safe.** The phantom head isn't mistaken for sleep. Phase-randomised surrogates score as well as or better than real data, so the model reads spectra here, not waveforms.

## Prediction scorecard

| Quantity | Predicted | Actual | |
|---|---|---|---|
| S1 UBM | 0.90 | 0.847 | close |
| P1 UBM | 0.85 | 0.421 | **badly wrong** |
| P1 handcrafted | 0.87 | 0.784 | close |
| P1 delta-only | 0.84 | 0.696 | too high |
| P4 UBM | 0.78 | 0.864 | too low |
| P4 handcrafted | 0.80 | 0.501 | **wrong** |
| K2 UBM | 0.80 | 0.401 | **badly wrong** |
| K3 drop on surrogates | < 0.02 | surrogates *higher* (−0.06/−0.07) | right that it reads spectra, wrong direction |
| K5 position change | < 0.03 | +0.44 | **badly wrong** |
| K9 REM looks like wake | yes, 0.80 | yes, 0.615 | right direction |
| P6 rat | 0.60 | 0.561 | close |
| Phantom danger flag | coin flip | no flag | (no prediction) |
| Verdict | WEAK | **NULL** | one level worse |

## Where this leaves the claim

The three-part claim fails at the first step. The model has a usable map of human sleep (S1 passes), but that map doesn't carry over to mice at the default settings.

What does carry over, REM being unlike NREM, is carried just as well by one delta-power number. And the outcome swings on an arbitrary coordinate that the user has to invent.

The useful thing this round produced isn't a finding about mice. It's a **failure mode of brain foundation models**. When there's no real electrode position, the made-up one can manufacture or erase a result. The structural reason is plain. The model learns from where channels sit on a human head, and a mouse has no such place.
