# W3 drowsy driving: skeptic's demands, boring twins, premortem

Written before any embedding was compared with any label. Driver-fatigue research on public,
de-identified, consented data (OpenNeuro CC0). Not a medical or safety claim about anyone.

## The claim under test

Frozen UBM features of the EEG in the 30 s before a lane departure add information about whether a
departure is coming, beyond what a fatigue expert's handcrafted set (HAND) already gives, when every
driver is held out whole.

## What a skeptic would demand

1. **Hold out whole drivers.** Drivers differ in EEG level, cap fit and driving style. Train on some drivers and score others.
2. **Compare against a strong, level-free expert set.** The W3 mouse run died because raw-amplitude HAND collapsed at one site. So the primary comparison is UBM+HANDz vs HANDz, where every HAND feature is z-scored within its own recording using label-free reference tiles. Raw HAND is reported too.
3. **Match on time-on-task.** Departures cluster late in long drives, and EEG drifts with time and with electrode drying. Each control window comes from the same driver within ±5 min of its departure, and a time-on-task-only model must sit near chance.
4. **Show it's not the car.** The 30 s before a departure contain the drift itself, so lane position and steering will predict it almost perfectly. UBM sees only EEG, but steering movements leave EMG and motion artefacts in EEG. So HAND includes the steering and lane features, and steering variability alone is reported as a kill test.
5. **Show it's not the eyes.** Drowsiness shows up first in blinks and slow eye movements, which also leak into frontal EEG. HAND includes the EOG features. The kill tests regress EOG out of the EEG and re-embed (K1a), and restrict to low-EOG-activity pairs (K1b).
6. **Scrambled weights on every encoder (PERM).** A gain that a PERM encoder also gives is a generic-feature gain, not UBM knowledge.
7. **No single driver, session or site.** Two sites (T1 Aberdeen 64-ch, T3 Louisville 256-ch). Per-site effects, a drop-one-driver jackknife and the top driver's share are all reported.
8. **No flat files.** Some files in this consortium have all-zero EEG (ds004120 sub-04). Every file is screened, and the primary is rerun without any file that has even one flat cap channel.
9. **A shuffled-label null.** At least 200 refits with labels swapped at random within each departure/control pair.
10. **A second dataset.** Same consortium is the only option that has lane-departure markers. That caveat is logged, and the second set uses people not in the primary sample.

## Boring twins (what would produce a "UBM helps" result without UBM knowing anything about drowsiness)

| twin | how it would fake a gain | how it's ruled out |
|---|---|---|
| T1 vehicle drift | the car is already drifting; steering EMG/motion in EEG | HAND has lane SD, |lane|, steering SD and steering velocity; K3 steering alone; `small+STEER vs STEER` |
| T2 eye artefacts | blinks / slow eye movements in frontal EEG | HAND eye block; K1a EOG-regressed re-embedding; K1b EOG-gated pairs |
| T3 time-on-task drift | electrode drying, slow amplitude drift late in the drive | time-on-task matching (±5 min); TOT-only model (K2); per-recording z-scoring |
| T4 site/montage | 64-ch vs 256-ch caps, different labs | LODO across both sites; per-site Δ (K6); site decodability (K7) |
| T5 generic network | any random deep net extracts useful nonlinear spectra | PERM-small and PERM-base on every comparison (K4) |
| T6 perturbation response | a lateral perturbation pushes the car out of lane; evoked EEG/EMG to the push | HAND has perturbation count and time since last perturbation in the window |
| T7 recording level | absolute amplitude differences between drivers | HANDz and UBMz z-scored per recording; raw HAND / raw UBM reported separately |
| T8 flat files | an all-zero file gives degenerate features | flat screen + replacement; K5 rerun without any file with a flat cap channel |

## Premortem: it's two weeks later and the result was wrong. Why?

Ranked by how likely I think each is.

1. **Ceiling.** HAND with lane/steering features scores ~0.85-0.95 because the window runs right up to the departure, leaving no room. Any UBM gain is a few thousandths. Response: pre-registered secondary `small+EYEEEGz vs EYEEEGz` asks the EEG-only question; K3 reports steering alone. This does not rescue the primary.
2. **Steering artefact.** UBM picks up steering EMG at temporal sites (T7/T8) right before the departure. HAND's steering SD captures most but not all of it. Response: `small+STEER vs STEER` and EOG/K1 tests; a UBM gain that is largest in the last 8-s window would point here (reported as exploratory).
3. **One driver carries it.** A few T3 drivers have 30-40 pairs. Response: per-driver Δ is the unit; K6 jackknife and top-driver share.
4. **Departures are perturbation-driven, not drowsiness-driven.** The departure is often a failed correction of a lateral push. Then there's no drowsiness signal for UBM to find. Response: HAND carries perturbation features; the result is reported as-is.
5. **Matching leaks.** Controls are chosen where there's no departure within 10 s after the window, so control windows are by construction "calm" periods. Any calmness marker (steering, EMG) separates them. This favours HAND and any EEG muscle feature equally. Logged as a design limit.
6. **Wrong channel mapping on the 256-ch cap.** Nearest-electrode mapping to 10-20 positions could be off. Response: mapping uses MNE's biosemi256 and standard_1020 directions; picked electrodes are saved per file.
7. **Processor scaling.** UBM's processor scales each recording robustly. Large artefacts could dominate. Response: UBMz uses reference tiles; raw UBM reported.
8. **Small second dataset.** Calibration drives are 15 min with 6-11 pairs each, so the replication has little power and almost no fatigue. Response: replication is judged on sign, with the caveat written up.

## Kill tests (pre-registered; full rules in 02_preregistration.md)

- K1a EOG-regressed EEG re-embedded (small): the gain must keep ≥50% and its CI must exclude 0.
- K1b EOG-gated: only pairs where both windows are below the recording's 75th percentile of EOG activity.
- K2 time-on-task-only model: must be < 0.60 mean per-driver AUC, or the matching failed.
- K3 steering/lane variability alone: reported; `small+STEER vs STEER` reported.
- K4 PERM on every encoder: the real encoder's gain must exceed its PERM twin's (CI of the difference excludes 0).
- K5 flat-channel files excluded: rerun the primary on files with zero flat cap channels.
- K6 single driver / session / site: drop-one-driver jackknife, top driver's share of positive gain, per-site Δ, and Δ with the top driver dropped (CI).
- K7 site decodability of UBMz vs HANDz features (W3 lesson), reported.
