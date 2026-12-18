# 06 · Results

All numbers come from results/summary.json (one run of code/analysis.py at 04:21 UTC, after every person was embedded).
S is the probe's P(N2) + P(N3) for a 2-s window. D is a person's mean S after the pulse minus mean S before it.

## S1 human sleep probe (K5 gate passed)

| Features | Held-out N2 vs W AUC, P(N2) | N2+N3 vs W AUC, S | 5-class accuracy |
|---|---|---|---|
| UBM | 0.931 | 0.969 | 0.695 |
| PERM | 0.841 | 0.922 | 0.538 |
| HAND | 0.934 | 0.965 | 0.635 |

40 training people (19,400 windows), 10 held-out people (5,625 windows). The gate needed 0.80, so the probe works at 2-s
resolution. HAND matches UBM on N2 vs W, which already says a band-power probe can do this job.

## Primary set, ds002094 (19 of 20 people, 10,694 pulse pairs)

sub-786 was excluded by the pre-registered amplitude gate (97% of its post windows exceeded ±500 µV, a large
post-pulse decay artefact). Every pulse in this set passed the 4.1-s IPI rule.

| Test | UBM | PERM | HAND |
|---|---|---|---|
| median D (post − pre) | +0.0084 | +0.0638 | +0.0088 |
| people with D > 0 | 13/19 | 19/19 | 18/19 |
| Wilcoxon one-sided p | 0.009 | 2e-6 | 4e-5 |
| sign-flip null p (10,000) | 1e-4 | 1e-4 | 1e-4 |
| median D300 (+300..+2,300 ms) | −0.0022 | +0.0302 | +0.0074 |
| D300 Wilcoxon p | 0.70 | 1e-5 | 5e-4 |

- **P1a passes, barely.** p = 0.009 against a 0.01 threshold.
- **P1b fails.** Paired bootstrap of D_UBM − D_HAND gives 95% CI [−0.016, +0.0003], and D_UBM − D_PERM gives
  [−0.073, −0.034]. The scrambled-weight encoder moves about eight times more than the trained one.
- **Size.** Mean S before the pulse is 0.028 and after is 0.037 (medians across people). The probe calls almost every awake
  window Wake both before and after the pulse. A shift of 0.008 in probability is far from "reads as N2".
- **K3 triggered.** Dropping the first 300 ms removes the UBM effect entirely (median −0.002, p = 0.70).
- **Time course** (figures/timecourse_PN2.png). UBM P(N2) rises only in windows that contain the first second after the
  pulse, including windows that start before it, and drops slightly below the pre-pulse level for windows centred 1.5-3 s
  after. HAND shows the same rise with a smoother shape. PERM rises most and stays raised longest.
- **Twin 1, amplitude-matched.** Post windows vs rest windows of equal delta power (median 136 pairs per person):
  M_UBM median +0.019, p = 0.004, so K4 did not trigger here. M_HAND gives +0.010, p = 0.008, so the matched test does
  not separate UBM from the band-power probe either.
- **Twin 3, muscle gate at 80th percentile.** D_UBM median +0.010, p = 0.003. The result doesn't depend on the gate level.
- **Twin 4, rhythm.** D_UBM by previous-IPI tercile is +0.004, +0.010 and +0.005. Spearman of per-pulse post − pre vs
  previous IPI is ρ = −0.003 (p = 0.75). No sign of an expectation effect.

## Second set, ds008037 (39 of 40 people)

sub-014 was excluded by the amplitude gate (every post window over ±500 µV). Median 113 surviving pulses per condition.

| Test | UBM | PERM | HAND |
|---|---|---|---|
| median D2 premotor (post − rest) | −0.012 (p = 0.998) | −0.016 | −0.002 |
| median D2 control (post − rest) | −0.020 (p = 1.0) | −0.019 | −0.001 |
| median in-run post − pre, premotor (contaminated baseline) | −0.001 (p = 0.60) | +0.017 | +0.001 |
| median A = premotor post − control post | +0.0038 (p = 0.0008) | +0.020 (p = 0.006) | +0.003 (p = 0.04) |

- **P2 fails and K6 triggers.** Post-pulse windows read *less* sleep-like than the same person's resting EEG, for
  premotor and control alike. The in-run pre baseline shows no UBM change either.
- **P3 passes on its own terms** (A > 0, Wilcoxon p = 0.0008, label-permutation p = 1e-4), so K2 did not trigger. The
  premotor-minus-control difference is 0.004 in probability, and PERM shows a larger one (0.020). Cortical stimulation
  changes the window more than shoulder stimulation does, and a random encoder picks that up better than UBM.
- Amplitude-matched premotor vs rest: M_UBM median −0.006, p = 0.99. This would have been a K4 failure had K4 been tied to
  this set. The pre-registration ties K4 to ds002094 and reports ds008037 only, so it did not change the verdict.

## Not run

- ds006695 robustness. This release holds only a 3-electrode forehead patch (its README says the 33-channel cap data is
  not included), so the F3/F4/C3/C4/O1 probe can't be applied.

## Weird things, ranked by how much they could mislead

1. PERM beats UBM on every TMS contrast. Random-weight features plus a sleep probe respond more to a TMS pulse than trained
   features do. Any positive-looking UBM number here should be read against that.
2. ds008037 post windows are less N2-like than rest in both conditions. Rest and TMS runs are robust-scaled separately by
   the processor (D2 in docs/05), so a run-level scaling difference could drive this. P3 avoids the problem because both
   conditions are TMS runs.
3. The ds002094 P1a p-value (0.009) sits right at the threshold. A different seed for the probe or window sampling could
   push it either side.
4. The amplitude gate excluded one person per set, each with a large post-pulse artefact. Including them would add
   artefact-driven windows, so the gate did its job, but it is a selection step to keep in mind.
