# Premortem, skeptic's demands and boring twins (written before any result)

Test: **W4 sleep onset base**. Does frozen UBM-base add to expert sleep features (HANDz) for telling wake from N1, within one lab at a time, with people held out?

## What we already know (from Drive)
- CHECK readout: base raised N1-vs-rest AUC on BOAS (ds005555) from 0.818 (small) to 0.855. That is a base-vs-small comparison on one dataset, not UBM vs HAND. This test does not use ds005555.
- CHECK home-turf: UBM-small's only clear win was sleep staging (+0.037 kappa). UBM+HAND beat HAND by +0.013 to +0.041 on three tasks. Realistic gains are a few hundredths.
- W3 mouse sleep (KILLED): a huge cross-lab gain was HAND collapsing in one lab. Level-free HANDz beat UBM+HAND. Within a lab, UBM added +0.02 to +0.06.
- CHECK preprocessing: process each recording on its own, keep the notch, and give level and duration to HAND.

## Skeptic's demands
1. Beat a strong, level-free expert baseline (HANDz), not a straw man. HANDz includes alpha attenuation, theta, vertex-wave proxies, slow-eye-movement and rapid-eye-movement proxies from EOG, EMG power and relaxation, spectral edge, Hjorth, band powers, 1/f, coherence, all z-scored per recording.
2. Show it in **two independent labs, separately** (ds007181 China; HMC Netherlands). Both must pass.
3. People are held out. Never score a night with a model trained on that night.
4. Scrambled weights (PERM-base) must not do the same.
5. The gain must not just be eye movement or muscle tone, which drive N1 scoring and which UBM may read from frontal EEG.
6. The gain must not be alpha dropout alone, which is the textbook N1 marker.
7. The gain must not come from time of night (wake sits at the start and end of the night).
8. A shuffled-label null (200 reps) must sit below the observed gain.
9. The gain must not ride on a handful of nights.

## Boring twins (each one could produce a fake "UBM helps")
| twin | how it fakes a gain | control |
|---|---|---|
| T1 eye movements | Slow rolling eye movements at sleep onset leak into Fp/F channels; UBM reads them better than HAND's EOG proxies. | K2: rerun UBM-base without Fp1/Fp2 (ds007181) or F4 (HMC). K3: add a rich EOG/EMG block to HANDz and ask again. EOG-only and EMG-only models reported. |
| T2 muscle | Chin EMG drops at onset, and EMG bleeds into EEG above 20 Hz. | K3 (EMG part), EMG-only model. |
| T3 alpha | UBM is just a good alpha detector. | K4: add a fine-grained alpha block (0.5 Hz bins 7-14 Hz in every channel, alpha ratios, occipital-frontal gradient) to HANDz. Alpha-only model reported. |
| T4 time of night | Wake comes early and late in the night; slow electrode drift or temperature makes "early" visible. | K5: time-only model; time-matched W/N1 pairs within each night. |
| T5 level/recorder | Raw amplitude differences between nights. | Primary uses HANDz (per-recording z-scored). UBM's processor scales per recording. The within-night AUC metric ignores any per-night offset. |
| T6 lab | UBM features identify the lab. | Lab-ID balanced accuracy on shared channels (context only: nothing here crosses labs). |
| T7 capacity | 768 extra dimensions help any linear model a little. | PERM-base (same dimension, scrambled weights) gets the same pipeline (K1). |
| T8 one site / few nights | Gain from one lab or a few nights. | Both labs must pass separately; leave-top-5-nights-out check. |

## Premortem: "it is six weeks later and this result turned out to be wrong. Why?"
1. **HANDz is too weak**, so any extra 768 dimensions help. Guard: report HAND vs HANDz vs HANDz + rich peripheral (K3) + rich alpha (K4). If K3 or K4 eats the gain, the gain was a better-HAND gap, not UBM.
2. **UBM reads eye movements from frontal EEG.** Guard: K2 (drop the eye-adjacent channels from UBM's input).
3. **PERM matches base**, meaning it's dimensionality or the processor's spectral scaling, not learned features. Guard: K1.
4. **Within-night z-scoring leaks labels.** HANDz statistics come from *all* scored epochs in the night (all stages), not just the selected W/N1 epochs, so they don't depend on which epochs I picked. Still transductive (uses the whole night), and HAND without z-scoring is reported too.
5. **ds007181 is a clinical cohort** (neuralgia vs controls); HMC patients were referred for sleep disorders. N1 scoring in patients may be noisier. We make no group or clinical claims.
6. **HMC filter settings.** Only the 35 Hz low-pass recordings are used, so the setting is constant.
7. **The onset-timing secondary rewards a classifier that fires early because it false-alarms.** Guard: thresholds set at a matched 10% false-alarm rate on wake epochs outside transitions.
8. **N1 F1 depends on class mix.** The 5-stage set subsamples N2/N3/REM. F1 is computed with inverse-sampling weights so it estimates the full-night F1.
9. **Attention pooling overfits** with 60 nights. It is a secondary readout only; the primary uses token mean.
10. **Forking paths.** One primary contrast per dataset, Holm over the two, everything else labelled secondary or kill test, all fixed here before any result.

## Kill tests (applied only if the primary passes; any one fires -> KILLED)
- **K1 PERM:** in either dataset, the PERM-base+HANDz gain is at least half the base+HANDz gain, or base beats PERM by less than +0.005 AUC (paired sign-flip p >= 0.05).
- **K2 eye channels:** in either dataset, the gain with eye-adjacent channels removed from UBM's input is below half the full gain.
- **K3 peripheral twin:** in both datasets, base adds nothing on top of HANDz + rich EOG/EMG block (subject-bootstrap 95% CI of the gain includes 0).
- **K4 alpha twin:** in both datasets, base adds nothing on top of HANDz + rich alpha block (CI includes 0).
- **K5 time of night:** in either dataset, the gain on time-matched W/N1 pairs has a CI that includes 0 while the unmatched gain does not, or the time-only model reaches AUC >= 0.75 and the gain disappears after adding time features to HANDz.
- **K6 few nights:** in either dataset, dropping the 5 nights with the largest gains leaves a gain <= 0.
- **Lab identification** (context, no kill rule): balanced accuracy of telling ds007181 from HMC on shared channels, for UBM-base vs HANDz.
