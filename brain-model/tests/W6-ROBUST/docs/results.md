# Results: W6 robustness under signal damage

**Headline.** NULL in both labs, as pre-registered and predicted. When the test recordings are damaged, UBM doesn't hold up better than handcrafted features, either on its own (D2) or added to them (D1). Where UBM does hold up better (missing electrodes), a copy of UBM with its weights shuffled holds up better still. So that gain comes from the model's input pipeline and architecture, not from anything it learned. In absolute terms, UBM's damaged-night kappa is lower than the handcrafted baseline in both labs.

Every number below comes from `results/` (per-lab `results.json`, `arm_summary.csv`, `kappa_by_condition.csv`, plus `verdict_mechanical.json` and `tables.md`).

## Data actually used

| | HMC (HF mirror, CC BY 4.0) | ds007181 (OpenNeuro, CC0) |
|---|---|---|
| Nights (one per person) | 24 | 20 |
| Epochs per night | 48, evenly spaced, label-free | 48 |
| Damage conditions built | 27 primary (clean + 26) | 27 primary |
| Primary probe (picked on clean HANDz) | LightGBM (0.619 vs LR 0.504) | LightGBM (0.658 vs LR 0.569) |

The secondary conditions (white noise, median-filter and re-referencing tricks) weren't complete for all nights when the analysis ran, so they're not in these results. See deviations.md.

## Primary contrasts (LightGBM, primary)

Retention R = mean over the 7 damage types of (mean kappa over that type's levels) / clean kappa. D = R(arm) − R(HANDz). Pass needed D > +0.02 in both labs (bootstrap over nights, Holm over D1 and D2) and UBM > PERM.

| | D (95% CI) | P(D ≤ 0.02) | arm-swap null p | UBM − PERM retention | Absolute damaged kappa, arm − HANDz |
|---|---|---|---|---|---|
| D1 UBM+HANDz vs HANDz, HMC | −0.049 (−0.079, −0.016) | 1.000 | 0.975 | −0.066 | −0.022 (−0.049, +0.008) |
| D1 UBM+HANDz vs HANDz, ds007181 | −0.007 (−0.041, +0.027) | 0.942 | 0.665 | −0.015 | −0.010 (−0.033, +0.014) |
| D2 UBMz vs HANDz, HMC | +0.013 (−0.012, +0.041) | 0.696 | 0.147 | −0.003 | −0.036 (−0.060, −0.011) |
| D2 UBMz vs HANDz, ds007181 | −0.005 (−0.030, +0.020) | 0.974 | 0.642 | +0.001 | −0.057 (−0.090, −0.024) |

Intersection-union p is 1.000 for D1 and 0.974 for D2. Neither passes Holm. The mechanical verdict (`verdict.py`) is NULL for both. The kill tests only apply to a pass, so they didn't decide anything. For the record, K1 (PERM) would have fired for every contrast, because UBM never beats its own shuffled-weights twin.

With the linear probe (LR), both contrasts are more negative: D1 is −0.115 (HMC) and −0.128 (ds007181), and D2 is −0.035 and −0.037. The probes don't flip the sign. They disagree only on how badly UBM loses.

**What the NULL rules out.** The 95% upper bounds are +0.027 or below for D1 and +0.041 or below for D2, in both labs. A large robustness advantage (around +0.05 retention or more) is ruled out. A small one isn't. The observed bootstrap SE of D was about 0.015, smaller than the planning assumption, so the test had more power than the pre-registered table implied.

## Per damage type (LightGBM, D = arm − HANDz retention)

| Type | D1 HMC | D1 ds007181 | D2 HMC | D2 ds007181 |
|---|---|---|---|---|
| Pink noise | −0.131 | −0.068 | −0.116 | −0.167 |
| Channel dropout | −0.142 | +0.085 | **+0.276** | **+0.183** |
| Electrode swap | −0.014 | +0.015 | +0.011 | +0.015 |
| Cheap hardware (downsample, 8-bit) | +0.009 | −0.004 | −0.006 | −0.009 |
| Line noise | +0.004 | −0.001 | 0.000 | −0.004 |
| Real artefacts | +0.050 | +0.016 | +0.039 | +0.042 |
| Baseline wander | −0.118 | −0.092 | −0.110 | −0.092 |

Reading this:
- UBM is clearly more fragile to broadband pink noise and to 0.5–2 Hz baseline wander, in both labs and with both probes.
- UBM alone holds up better when electrodes go missing. But PERMz (shuffled weights) keeps even more on dropout, 0.857 and 0.827 against UBMz's 0.687 and 0.712. So it's the processor (per-recording robust scaling of a flat channel) plus the channel-token architecture, not learned knowledge.
- UBM alone is slightly more tolerant of injected eye and muscle artefacts. With LightGBM, D2 on the artefact type is +0.039 (95% CI +0.004 to +0.078) on HMC and +0.042 (+0.004 to +0.078) on ds007181. Unlike dropout, this edge survives the shuffled-weights twin: UBMz keeps 0.852 and 0.843 against PERMz's 0.806 and 0.783. But it doesn't replicate with LR (+0.034 with a CI crossing zero, and −0.003). It's one of seven types, uncorrected and exploratory. See weird result 2.
- Line noise and cheap hardware hurt nobody. Every arm keeps about 98–100%, which is what the 35 Hz low-pass and the notch filters predict.

## Clean performance, for scale (LightGBM kappa)

| Arm | HMC | ds007181 |
|---|---|---|
| HANDz | 0.619 | 0.658 |
| UBM+HANDz | 0.628 | 0.655 |
| UBMz | 0.574 | 0.601 |
| PERMz | 0.410 | 0.395 |
| HANDrob (robust HAND, K2 arm) | 0.626 | 0.647 |

HMC clean kappa came in below my prediction (0.619 vs 0.68 for HANDz; ds007181 matched, 0.658 vs 0.65). That's most likely because each night has only 48 scored epochs, with one window per epoch. As in earlier waves, adding UBM to HANDz on clean data is worth about +0.01 kappa or nothing.

## Boring twins and nulls

- **Shuffled-label null** (200 reps, LR, clean). The null kappa means were −0.002 and −0.002 (HMC), −0.008 and −0.001 (ds007181). The 95th percentiles were 0.032–0.039, and the real clean kappas were 0.50–0.59. So p = 0.005 (the minimum possible) for HANDz and UBM+HANDz in both labs, and there's no label leak.
- **Robust HAND (K2).** HANDrob keeps 0.844 (HMC) and 0.874 (ds007181), as well as or better than any UBM arm. Cheap robust statistics match UBM.
- **Processor clamping (K4).** The clamp fraction stayed at 0.34% or below in every condition (ds007181 below 0.1%). Dropping the line type and any condition clamped above 1% left D essentially unchanged (D1 −0.058 and −0.008, D2 +0.016 and −0.005). Clamping isn't hiding damage.
- **Leave one type out (K3).** No single type is propping up a hidden effect. The lowest 90% lower bound across left-out types was −0.05 to −0.09.

## Secondary: trained on corrupted data

Training the probe on clean plus all damaged versions of the training nights (LightGBM) lifts every arm's retention to 0.87–0.96 and mostly removes the differences. D1 is −0.028 (−0.054, −0.002) on HMC and +0.010 (−0.012, +0.035) on ds007181. D2 is −0.045 (−0.080, −0.008) and +0.002 (−0.025, +0.028). If you expect damage, training on it does more than switching to the foundation model, and UBM still doesn't come out ahead.

## Weird results, ranked by how dangerous they are to the conclusion

1. **Dropout is the one large UBM advantage, and PERM shares it.** If someone reports "UBM is robust to missing channels" without the shuffled-weights control, they'll be reporting the processor's scaling and the token layout. This is the result most likely to be misread, so it goes first. It doesn't threaten the NULL. It threatens anyone's future positive claim.
2. **A small artefact-tolerance edge that does beat the shuffled twin, with LightGBM only.** About +0.04 retention over HANDz and +0.05 over PERMz in both labs. It's the only per-type result that looks like learned robustness, which also makes it the most tempting thing to cherry-pick from a NULL test. It's one of seven types, has no multiple-comparison correction and doesn't replicate with LR. Treat it as a lead for a separate pre-registered test, not a finding.
3. **UBM is worse on pink noise and baseline wander.** That's the opposite of the robustness story, and it's consistent across labs and probes. A plausible reason is that 0.5–2 Hz wander sits right in the delta band that defines N3, and the processor's 0.1 Hz high-pass lets it through, while HAND's band features are z-scored per recording. I haven't tested that mechanism.
4. **The LR probe makes UBM look much worse than LightGBM does** (D1 around −0.12). A linear read-out of a high-dimensional embedding extrapolates badly once the input shifts. The primary probe was fixed in advance on HANDz, so this didn't change the verdict. But anyone who only ran a linear probe would report a much stronger negative.
5. **HMC clean kappa is 0.06 below prediction** (0.619 vs 0.68; ds007181 matched at 0.658 vs 0.65). That lowers the starting point there. Retention is a ratio, so it's partly protected, but it means these are short, sparse nights rather than full-night staging.
6. **Three operational stalls** (two container restarts, out-of-memory kills, thread contention). All are logged in deviations.md before the affected results were read. None changed the data, conditions or statistics.
