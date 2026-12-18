# #89 premortem, reviewer checklist and boring twins

Written 2026-12-16, before any hypnosis EEG was downloaded and before any probe was fit on real sleep data.

## 1. What two hostile readers would insist on (and where it lives in the design)

**A skeptical reviewer of foundation-model transfer claims** would insist on four things.
- Show the probe's "N1" actually means N1 on held-out people in the source domain. This is gate K7: N1-vs-rest AUC ≥ 0.70 and macro AUC ≥ 0.80 on people never trained on.
- Show that pretraining matters. That means the same probe on scrambled-weight PERM (3 seeds, compared against the best) and on handcrafted features (HAND13 plus a single theta/alpha ratio). P4 and P5 test whether UBM's effect is bigger, not just present.
- Show that the "N1" reading is not something any random 5-class probe would produce on out-of-distribution data. K5 trains 200 probes on stage labels shuffled within each night and applies them to the hypnosis data.
- Do everything within subject. Cross-dataset domain shift (Micromed versus BrainProducts versus BioSemi, different references) must not be able to make the effect. The design only compares conditions inside the same person and the same recording session, and all three datasets are re-referenced to the common average of the same 6 channels, which makes mastoid-, FCz- and average-referenced data equivalent.

**An artifact-hunting signal engineer** would insist on five things.
- Eye state: hypnosis is eyes-closed, and so is ds004572's rest. Count blinks per window from Fp1/Fp2 minus O1/O2 and rerun on blink-free windows (K2).
- Slow eye movements: these are a real N1 marker but would leak in through F3/F4. Rerun with a probe trained and applied on C3/C4/O1/O2 only (K6).
- Muscle and amplitude: relaxation lowers EMG, and the probe might read low EMG as sleep. Regress window P(N1) on relative 30–75 Hz power and log variance within subject (K4).
- Time-in-session drowsiness: trial order is randomized in ds004572. Include position as a covariate, check induction-only and experience-only, and report the rest drift between the pre and post baselines (K3).
- Scaling artifacts: the UBM processor robust-scales each recording. We concatenate each subject's 10 files into one recording (like a BOAS night) and rerun with per-file scaling (K10). The 4 s at every file junction are dropped to avoid filter edges.

## 2. Boring twins and exactly how each is ruled out

| Twin | What it predicts | How the design rules it out |
|---|---|---|
| **T1 Eyes closed.** Hypnosis is eyes-closed, and eyes-closed EEG reads drowsier | Any eyes-closed condition reads as "N1" | ds004572 has 5-min **eyes-closed rest** before and after the trials, in the same people, cap and session. P2 compares hypnosis with that rest. P1 compares true hypnosis with a **sham induction** given the same way, so both arms have the same eye state. K2 verifies eye state from blink counts and occipital alpha, and reruns on blink-free windows |
| **T2 Drowsiness over time.** People get sleepier the longer they lie there | Later = more "N1" | ds004572 randomizes trial order across 4 positions. P1/P3 include position as a covariate, and permutations keep each subject's positions fixed. P2 compares each trial with a rest **line interpolated** between the pre baseline (position 0) and post baseline (position 5) at that trial's position, so the rest comparator is matched on time-in-session. K3 reports the drift itself |
| **T3 Relaxation and muscle.** Any relaxing procedure lowers EMG and arousal | Sham and true both read "N1" relative to rest. True and sham do not differ | P1 (true vs sham) is the hypnosis-specific test. A P2-only effect is pre-declared as a **procedure effect, not a hypnosis effect** (verdict NULL for #89). K4 removes EMG and amplitude |
| **T4 Spectral shortcut.** "N1" = less alpha and more theta, which any band ratio sees | HAND / theta-alpha show the same effect | P4: UBM's standardized effect must beat max(HAND probe, theta/alpha), with a subject bootstrap |
| **T5 Expectation.** Being told "this is hypnosis" changes behaviour (e.g. stillness, eyes) | The label effect (P3) and not the procedure (P1) | P3 tests the label separately in the 2×2 balanced-placebo design |
| **T6 Domain shift.** The probe calls everything foreign "N1" | A large constant N1 share everywhere, no condition contrast | Within-subject contrasts only. K8 requires that rest is not mostly called N2/N3. K5's shuffled probes give the null |

The **second dataset** (ds006437, UCSD hypnotherapy, a different lab, device, country and reference) has **no sham and an eyes-open baseline**. That baseline was confirmed from the dataset's own BIDS conversion script: "5 minute baseline recording with eyes open". So T1 cannot be ruled out there against baseline, and T2 favours the hypothesis in a deep-vs-early comparison. That is pre-declared: P6 (deep phase vs the first 3 min of induction) **can falsify but cannot confirm**. The hypnotherapy-vs-eyes-open-baseline contrast is descriptive only. A cleaner second set exists: Mendeley Data 24bcvgy4h3, 16 high- and 16 low-hypnotizable people, with eyes-closed rest, induction, neutral hypnosis and post-rest. But data.mendeley.com is blocked from this environment (see the README's by-hand list).

## 3. Premortem: it's tomorrow morning and #89 failed. The five most likely reasons, ranked

1. **True and sham hypnosis are electrically the same.** The dataset's own authors report that most EEG features did not differ between conventional and unconventional inductions, and their white-noise sham produced hypnosis depth similar to the real thing. Then P1 is null by design, whatever UBM knows. *Kill test:* none can rescue it. It's the honest outcome. We pre-register P2 (vs time-matched rest) and H3 (within-subject self-rated depth vs P(N1)) so a null P1 is interpretable. A P2-only effect is declared a procedure effect.
2. **It's a band ratio.** Any "N1" effect is alpha drop-out, and HAND or theta/alpha matches UBM (round 1 died on a HAND tie). *Kill test:* P4 (UBM dz minus max(HAND, TA) dz, subject bootstrap, one-sided p < 0.05) and P5 against PERM.
3. **The sleep probe's N1 doesn't transfer.** N1 is the hardest stage (human scorers agree only about 60% of the time on N1). A probe trained on mastoid-referenced Micromed PSG might output garbage on 64-channel EasyCap data (everything "W", or everything "N2"). *Kill tests:* K7 gate on held-out BOAS people, K8 domain sanity on rest windows, K5 shuffled-stage probes, and common-average re-referencing.
4. **Eyes, muscle or headphones differ by condition.** One sham (white noise) may change blinking or jaw tension, and the experimenters' notes flag headphone noise in some sessions. *Kill tests:* K2 (blink counts, occipital alpha, blink-free rerun), K4 (30–75 Hz and variance regression), K9 (jackknife: no single subject carries it).
5. **Wrong mapping of files to conditions.** The condition order comes from a behavioural CSV linked by `bids_id`. If experienceK isn't trial K, everything is noise. *Kill test:* the alignment check. Our C3/C4 absolute alpha per segment must correlate within subject (mean Spearman ≥ 0.5) with the authors' own `CZ_alpha_<segment>` column. Also K10 (per-file scaling) and K6 (frontal channels removed).

Also considered and folded in: per-recording scaling (K10), filter edge effects at file junctions (4 s trimmed), and the BOAS stage key (undocumented 0–4 codes, checked spectrally: N3 has the most delta, then N2 above N1, and W has more beta than N3).
