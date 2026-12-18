# Results: #89, does hypnosis read as "N1" to a human sleep probe on frozen UBM embeddings?

All numbers come from `results/*.json`, produced by `code/analysis.py` exactly as frozen in the pre-registration commit (SHA-256 `88e5e0b5…`). `git diff` shows no change to `analysis.py` between the pre-registration commit and the run. Post-hoc checks are in a separate section and labelled as such.

## Headline

**NULL.** True hypnosis does not read as more "N1" than a sham induction in the same people (P1: b = +0.005 P(N1), dz = 0.07, permutation p = 0.31, 51 subjects). Being told "this is hypnosis" doesn't move it either after Holm correction (P3: dz = 0.22, p = 0.062, Holm p = 0.19).

What did move is the procedure itself. Lying with eyes closed while a recorded induction plays reads as more N1-like than the same people's eyes-closed rest, matched for time in session (P2: +0.038, dz = 0.73, p < 0.001). Sham inductions do this as much as real ones. Scrambled-weight PERM (dz 0.86–0.88), HAND (dz 1.09) and a single theta/alpha ratio (dz 1.25) all show it more strongly than UBM. Per the pre-registered rules, that's a procedure effect read off band power, and it says nothing specific about hypnosis or about what UBM learned.

## The sleep probe works (gate K7 passed)

Five-fold cross-validation, grouped by person, on 48 BOAS people (17,912 windows; W 4,801, N1 1,682, N2 4,800, N3 2,197, R 4,432).

| Features | 5-stage macro AUC | N1 vs rest AUC |
|---|---|---|
| **UBM** | **0.921** | **0.818** |
| UBM, C3/C4/O1/O2 only | 0.892 | 0.779 |
| HAND13 | 0.867 | 0.735 |
| HAND, C/O only | 0.845 | 0.710 |
| PERM seed 0 / 1 / 2 | 0.845 / 0.841 / 0.844 | 0.728 / 0.717 / 0.726 |

On real sleep, UBM beats handcrafted features by 0.083 N1 AUC (subject-bootstrap 95% CI 0.052 to 0.113) and beats the best scrambled seed by 0.090 (CI 0.065 to 0.115). The shuffled-label null (200 probes trained on stages shuffled within each night) gives a held-out N1 AUC of 0.568 on average, with a 95th percentile of 0.621. The real probe scores 0.827 on the same split (p = 0.005, the minimum possible with 200 reps). These came in a little above my predictions (0.88 and 0.78). The stage-key check passed: relative delta runs N3 > N2 > N1, and W has more beta than N3.

So the probe knows N1 on held-out sleepers. The null on hypnosis isn't a broken probe.

## Primary dataset, ds004572 (52 subjects; 51 with all 4 trials)

The alignment check passed. Our own C3/C4 alpha per segment correlates with the authors' published `CZ_alpha_<segment>` at a mean within-subject Spearman of 0.71, so the file-to-condition mapping is right.

| Test | UBM | HAND13 | theta/alpha | PERM (s0/s1/s2) |
|---|---|---|---|---|
| **P1** true − sham, position- and label-adjusted dz (perm p) | **0.07 (0.31)** | −0.16 (0.91) | **−0.45** (0.999) | 0.12 / 0.15 / 0.16 (0.15 / 0.12 / 0.10) |
| **P3** "hypnosis" − "control" label, dz (p) | 0.22 (0.062) | 0.16 (0.14) | −0.09 (0.75) | 0.20 / 0.13 / 0.22 |
| **P2** trials − time-matched rest, dz (p) | 0.73 (<0.001) | 1.09 (<0.001) | 1.25 (<0.001) | 0.88 / 0.86 / 0.88 |
| Mean P(N1) by segment: rest / induction / experience | 0.082 / 0.101 / 0.135 | 0.189 / 0.217 / 0.234 | | 0.235 / 0.261 / 0.285 (s0) |

- **P4** (UBM's P1 effect beats max(HAND, TA)): observed +0.23, subject-bootstrap CI −0.02 to 0.53, p = 0.035, Holm p = 0.14. This difference comes from HAND and theta/alpha pointing the *other* way. UBM itself has no effect. See danger item 2.
- **P5** (UBM beats PERM): −0.09, p = 0.81. Scrambled weights show a slightly larger (still null) P1 than UBM.

### Holm family (α = 0.05)

| | P1 | P2 | P3 | P4 | P5 | P6 |
|---|---|---|---|---|---|---|
| raw p | 0.307 | 0.0001 | 0.062 | 0.035 | 0.806 | 0.005 |
| Holm p | 0.614 | 0.0006 | 0.187 | 0.140 | 0.806 | 0.025 |
| pass | no | **yes** | no | no | no | **yes** (pre-declared as able to falsify only) |

### Kill tests

| Id | Result | Reading |
|---|---|---|
| K7 probe gate | 0.921 / 0.818 | pass |
| K5 shuffled-stage probes (200) | P1 real b 0.0048 vs null 95th pct 0.0075 (p = 0.20). P2 real 0.038 vs null 95th pct 0.004 (p = 0.005) | P1 sits inside what a meaningless probe gives. P2 needs a real sleep probe, though any real one does it, including PERM and HAND |
| K2 eyes | **True hypnosis has fewer blinks than sham (−0.34 per 8-s window, p = 0.0002) and more occipital alpha (p = 0.001).** P1 on blink-free windows: b = −0.003, p = 0.63. P2 on blink-free windows: +0.052, p < 0.001 | The true and sham arms are not eye-matched (danger item 1). P2 survives |
| K3 time | P1 induction-only b = −0.006 (p = 0.72), experience-only b = +0.015 (p = 0.09), no position covariate b = +0.005 (p = 0.30). Rest drift baseline2 − baseline1 = **−0.021** (people read *less* drowsy at the end). P(N1) by trial position is flat: 0.122 / 0.118 / 0.119 / 0.121 | No time-in-session drowsiness to explain away. P1's sign isn't stable across segments |
| K4 EMG / amplitude | P1 b = 0.004 (p = 0.34). P2 +0.039 (p < 0.001) | P2 is not muscle |
| K6 no frontal channels | P1 dz = −0.16 (p = 0.90). P2 dz = 0.75 (p < 0.001) | P2 is not frontal eye movement |
| K8 domain | 97.5% of rest windows are argmax W, 0% N2/N3 | Sane. P(N1) stays small (around 0.1) |
| K9 jackknife | 100% same sign, b from 0.001 to 0.010 | Nobody carries the (null) P1 |
| K10 per-file scaling | P1 dz = 0.005 (p = 0.49). P2 dz = 0.69 (p < 0.001) | Same picture |

### H3 (secondary, pre-registered, outside the Holm family): self-rated depth

Within subject, trials people rated as deeper hypnosis read as more N1. UBM mean Spearman ρ = **0.37** (p < 0.001, n = 50). HAND gives 0.19 (p = 0.014), PERM seed 0 gives 0.23 (p = 0.004) and theta/alpha gives 0.005 (p = 0.49). I predicted about 0.05, so this was the surprise of the night. The post-hoc checks below show it isn't UBM-specific once eye state is accounted for.

## Second dataset, ds006437 (UCSD hypnotherapy, 9 subjects, 3 visits each)

- **P6** (deep phase − first 3 min of induction): UBM +0.020, dz = 0.89, p = 0.005 (Holm p = 0.025). theta/alpha dz = 1.54 (p = 0.004), HAND dz = 0.64 (p = 0.051), PERM seeds dz 0.16 / 0.79 / 0.41, UBM C/O-only dz = 1.00. As pre-declared, time in session favours this contrast, and band power shows it at least as strongly. It is consistent with the hypothesis but cannot confirm it.
- Descriptive (eye-confounded): deep phase − eyes-open baseline for UBM is +0.0005 (p = 0.47). Blinks per window are 1.00 in the baseline, 0.007 early in induction and 0.016 in the deep phase. The probe reads eyes-open rest about as N1-like as deep hypnotherapy, likely because eyes-open EEG also lacks alpha.

## Post-hoc checks (not pre-registered; `code/exploratory.py`, `results/exploratory_posthoc.json`)

I ran these after seeing the results above, to find out whether the H3 surprise and the P4 near-miss mean anything.

- **E1.** UBM's raw depth link beats HAND (ρ difference CI 0.01 to 0.35, p = 0.021) and theta/alpha, but not the best PERM seed (p = 0.14).
- **E2.** Partialling out true/sham, label, position, blink rate and occipital alpha within subject flips the ranking. Partial r with depth is UBM 0.25, HAND 0.29, theta/alpha 0.33 and PERM 0.23, all p < 0.001 (approximate). Once eye state is held fixed, every feature set sees "deeper trials look drowsier", and the simple band ratio sees it best. UBM's raw edge was the eye-state imbalance pushing HAND and theta/alpha the other way.
- **E3.** Adding trial-level blinks and occipital alpha to P1 turns UBM's b negative (−0.008). There's no hidden true-vs-sham effect.
- **E4.** People rated true inductions 1.0 point deeper than sham and "hypnosis"-labelled trials 2.7 points deeper than "control" (0–10 scale), so the manipulation worked on experience even though it doesn't show up as N1.

## Weird things, ranked by danger (silent-wrong first)

1. **The true and sham arms of ds004572 are not eye-matched.** True hypnosis trials have fewer blink-like deflections and more occipital alpha than sham. Anyone comparing true and sham EEG in this dataset is partly comparing eye states. That includes the theta/alpha "true hypnosis looks *less* drowsy" result here (dz −0.45, two-sided p of about 0.003, which would look like a finding). Caveat: the blink counter is a Fp-minus-O peak detector, not a validated EOG blink detector, and it may also count saccades or eyelid flutter.
2. **P4 looks like a win and isn't.** "UBM beats HAND on hypnosis vs sham" has raw p = 0.035, but it comes entirely from HAND and theta/alpha going negative, which is the eye-state effect, while UBM sits at zero. A careless reader of the JSON would report it.
3. **H3 looks UBM-specific and isn't.** Raw ρ is 0.37 against 0.19. After eye-state control, theta/alpha wins.
4. **The P2 procedure effect has its own boring twin, one this design can't remove.** Trials play a recorded voice through headphones and rest is silent. Listening to speech suppresses alpha, and alpha drop-out is exactly how AASM defines N1, so "the probe reads induction as N1" may just be "listening desynchronises alpha". Sham and real inductions both have a voice, which is consistent with this.
5. **Drowsiness went the wrong way over the session.** The post-session rest reads less N1-like than the pre-session rest (−0.021). That's harmless for the design (it makes the time-matched comparator stricter), but it contradicts the "people get sleepier over time" twin I worried about most.
6. **The probe's absolute P(N1) is small on this domain** (about 0.08 to 0.14, with 97% argmax W). Effects are differences in a low-probability tail. Within-subject contrasts handle this, but avoid quoting absolute "N1 percentages".

## Predictions vs outcome

| | Predicted | Observed |
|---|---|---|
| S1 UBM macro / N1 | 0.88 / 0.78 | 0.921 / 0.818 |
| S1 HAND macro / N1 | 0.85 / 0.74 | 0.867 / 0.735 |
| P1 dz, p | 0.10, 0.25 | 0.07, 0.31 |
| P2 dz | 0.35 | 0.73 |
| P3 dz | 0.05 | 0.22 (p = 0.06) |
| H3 ρ | 0.05 | 0.37 (not UBM-specific after eye control) |
| P6 | +0.04, p ≈ 0.1 | +0.020, p = 0.005 |
| Verdict | NULL | NULL |
