# Results: trying to kill the rain finding

- **Pre-registration addendum.** `docs/10_preregistration_addendum.md`, SHA-256 `c663ab29…`, committed in `dfbb122` before any analysis below.
- **Deviation.** `docs/14_addendum_deviations.md` (Deviation 7), committed in `4534143` before the maintenance result was computed.
- **Raw numbers.** `results/kills_part1.json`, `kills_K7_synthpop.json`, `site2_vitis.json`, `kills_tests.json`.
- **Compute.** CPU only, **$0 GPU spend**.

## The 12 new tests (Holm-corrected)

| Test | Question | UBM AUC | Difference | p (Holm) | Result |
|---|---|---|---|---|---|
| K1 | Timing. The rain probe flags the window that ends just before the first gauge tip (no rain recorded yet), vs humid dry windows | 0.832 | | 0.006 | significant |
| K2 | Timing. The window holding the first 10 min of recorded rain, vs humid dry | 0.886 | | 0.006 | significant |
| K3 | Dew. The rain probe flags likely dew mornings, vs RH-matched humid nights | 0.443 | | 1.00 | **null** |
| K4 | Pops. Pop count separates rain from dry | 0.819 | | 0.006 | significant |
| K5 | Pops. UBM still beats scrambled weights + pop features | 0.940 | +0.035 | 0.006 | significant |
| K6 | Pops. UBM beats scrambled weights in windows with no pops | 0.770 | +0.063 | 0.53 | **null** |
| K7 | Pops. A human-EEG pop probe (synthetic pops), UBM vs scrambled, zero-shot on ivy | 0.805 | +0.013 | 1.00 | **null** |
| K8 | Maintenance (Dev. 7). UBM beats scrambled after dropping gap and scale-jump days | 0.918 | +0.123 | 0.006 | significant |
| K9 | Maintenance (Dev. 7). UBM beats handcrafted after dropping those days | 0.918 | +0.004 | 1.00 | **null** |
| K10 | Second site (vineyard). The ivy probe, unchanged, AUC > 0.5 | 0.490 | | 1.00 | **null** |
| K11 | Second site. UBM beats scrambled | 0.490 | −0.027 | 1.00 | **null** |
| K12 | Second site. UBM beats handcrafted | 0.490 | −0.031 | 1.00 | **null** |

Bootstrap p-values of 0 are floored at 1/2000 before Holm, so 0.006 is the smallest Holm value possible here.

**The pre-registered verdict rule gives WEAKER.** K8 holds, but K9 and K10 both fail.

## What each check found

**Maintenance (K8, K9).** The pre-registered visit detector flagged every one of the 96 recording days, so the rule as written couldn't be applied. That's logged as Deviation 7. Using only the direct signs of someone handling the hardware (recording gaps and scale jumps between files) leaves 8,180 dry and 434 rain windows from 26 rain days. On those days the brain model still beats scrambled weights by a wide margin (0.918 vs 0.795). But its lead over the nine handcrafted features is gone (0.918 vs 0.914, p = 0.33). Gap days are also enriched for rain (odds ratio 1.9, Fisher p = 0.008). So part of the original edge over handcrafted features came from days when the logger dropped data, and those were disproportionately rainy days.

Three sensitivity runs used other detector parts, outside the Holm family:
- **Correlation flips alone, plant-days only.** 353 rain windows remain. UBM 0.931, scrambled 0.814, handcrafted 0.917 (vs handcrafted p = 0.10).
- **Correlation flips with the site-day rule.** UBM 0.895, handcrafted 0.913.
- **Shifts alone, plant-days only.** UBM 0.872, scrambled 0.719, handcrafted 0.833 (vs handcrafted p = 0.02).

The shift-only run with the site-day rule leaves 63 rain windows from 8 days, and there the brain model loses to handcrafted features (0.63 vs 0.81). Across these cuts the pattern holds. The scrambled-weight gap survives every cut that leaves enough data, while the lead over handcrafted features comes and goes.

**Electrode pops (K4–K7).** The label-blind step-and-recovery detector finds at least one pop in 94% of rain windows and 50% of dry windows (10.0 vs 3.2 per window on average). Adding three pop counts to the scrambled network lifts it from 0.788 to 0.905, which closes **77% (95% CI 68–84%)** of its gap to the brain model. The brain model still keeps a small, significant lead (K5).

In the 49 rain windows with no detected pops at all, the brain model's lead over scrambled weights is +0.063 but not significant (K6). A pop detector trained only on human EEG with synthetic pops flags rainy ivy windows without ever seeing a plant (AUC 0.81, permutation p = 0.0005). Scrambled networks trained the same way do about as well (0.79), and handcrafted features do better (0.86). So rainy ivy windows look like electrode pops to *any* detector, not specifically to one pretrained on brains (K7 null).

The synthetic pops were designed after I'd seen step-and-recovery shapes in the ivy data. Expert-labelled human pops from TUAR would be a cleaner test (steps in `docs/13_tuar_access_steps.md`).

**Timing (K1, K2).** 99 onset-plant pairs from 31 rain onsets. The probe score rises slowly over the two hours before the first gauge tip (AUC vs humid dry windows goes 0.51, 0.55, 0.58, 0.67, 0.71 from −120 to −20 min). It then jumps to 0.83 in the window ending at the start of the 10-minute bin with the first tip, and to 0.89 once that bin is inside the window. Air humidity rises over the same two hours (88% to 91%).

K1 is significant, but I don't read it as forecasting. The big jump comes in the last window before the gauge records anything, and that's exactly where rain too light for the 0.1 mm gauge would show up first. The slower rise before that is shared by scrambled and handcrafted features. Detection effectively starts with the first drops, and the gauge sees them later.

**Dew (K3).** 2,020 windows from 63 nights met the dew-likely definition. The rain probe scores them *lower* than equally humid, windier nights (AUC 0.44). The rain signal in this data isn't a general leaf-wetness signal.

**Second site (K10–K12).** The vineyard (Italy, 2023) gives 9,312 dry and 2,256 rain windows from 46 rain days, across four channel pairs. The ivy probe, unchanged, scores **0.49**. Scrambled and handcrafted probes score 0.49–0.52, every channel pair sits between 0.45 and 0.64, and the measured leaf-wetness test is 0.43.

A probe *trained on the vineyard itself* (leave one channel pair out) also stays at chance (0.48–0.54). So there's no rain signal for any method to find in these vineyard recordings with this pipeline.

An exploratory check (post hoc, `results/site2_diagnostic_exploratory.json`) shows the pipeline and the station alignment do work there:
- the same within-site setup separates clock day from night (UBM 0.82, scrambled 0.64, handcrafted 0.70)
- it separates warm from cool hours (0.77, 0.63, 0.62)

The vineyard null is therefore a real "rain leaves no mark here", not a broken pipeline. Because I don't know which vineyard channels are on dead stumps, I can't yet say more.

**Conifer (descriptive).** On the single wild conifer, the ivy probe calls 97.5% of windows "rain", including long stretches with no rain noted. It isn't calibrated off its home site, and the run says nothing either way.

## What this means

The original claim has three parts.

1. *A probe on frozen brain-model features detects rain from ivy.* **True at this site, and it held up.** It survives holding out plants and months, removing gap days, and humid-only and night-only checks.
2. *The brain model knows something useful that scrambled weights and simple features don't.* **Partly true.** It beats scrambled weights everywhere at this site. But most of that gap (about 77%) is explained by counting electrode-pop-like steps. Its edge over handcrafted features disappears on days without logger gaps.
3. *This is a property of plants, or of brain models applied to plants in general.* **Not supported.** It doesn't transfer to the only other public outdoor dataset with a rain gauge, where nothing detects rain. It doesn't extend to dew.

The most likely reading is a site-specific sensor effect. At this installation, rain makes the electrodes produce step-and-recovery transients (and sometimes data gaps), any reasonable detector picks them up, and the brain model is a somewhat better generic transient detector than a scrambled copy of itself.
