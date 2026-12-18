# Premortem, reviewers and boring twins: W2 #48 "deep meditation changes how the brain answers each heartbeat"

Written before any primary-data outcome was computed (16 Dec 2026). The only primary data I opened beforehand was one recording's header, channel list and events table (sub-001 ses-1), to confirm that an ECG channel and depth ratings exist. No signal statistics were computed on it.

## 1. What two hostile reviewers would insist on

**A skeptic of foundation-model transfer claims** would say:
- "UBM beats chance" is worthless. It has to beat the features a heartbeat-evoked-potential (HEP) researcher would actually use: heart rate, HRV, HEP amplitude, alpha and theta, EMG, respiration, and time in block. And it has to add something on top of them (UBM+HAND > HAND), not just tie.
- Scrambled weights (PERM) go next to every number. If PERM does as well, the pretrained weights aren't the point.
- Hold out whole people. Within-person labels can leak person identity if people are mixed across train and test.
- Pre-register one probe with no tuning on the test data. Use a shuffled-label null that respects segment structure (windows from one rating segment share a label, so shuffle segment labels, not windows).
- Replicate in a second lab before believing anything.

**An artifact-hunting signal engineer** would say:
- The heartbeat is visible in the EEG itself (the cardiac field artefact, CFA). "Heartbeat-locked embeddings differ" can just mean "the ECG is bigger or faster". So regress the ECG out of the EEG and rerun.
- R-locking only matters if R-locked windows beat randomly timed windows from the same segments. If random timing does as well, the effect is about state, not about the heartbeat.
- Rating presses move the hand and arm. Leave a gap before each report, and use the experimenters' own timing (the first press comes up to about 8 s before the rating row).
- SAPO blocks play a tone every second. Auditory ERPs are in every window. Define labels within block type and report SAPO and SILENT separately.
- Deeper ratings may come later in a block (drowsiness, time on task), so time in block goes into HAND.
- Eyes are closed throughout, but slow eye movements and drowsiness show up as frontal slow power and theta. Those go into HAND too.

All of these are folded into the pre-registration.

## 2. Boring twins and exactly how each is ruled out

| Twin | Why it would fake the result | How it is ruled out (pre-registered) |
|---|---|---|
| T1 Slower heart rate | Deep states slow the heart. The RR interval changes the R-locked window contents (where the next R-peak lands). | HAND includes segment HR, SDNN, RMSSD, LF/HF (Lomb), and the window's own preceding and following RR intervals. The claim needs UBM+HAND > HAND (P2b). |
| T2 Less movement or muscle | Deep states are stiller. EMG shows up in the EEG. | HAND includes RMS of the 4 neck EMG channels (window and segment) and scalp 30-45 Hz power at temporal sites. Windows within 5 s of a rating press are excluded. |
| T3 Eye closure, drowsiness | "Deep" can mean drowsy: more theta, slower alpha, slow eye movements. | HAND includes theta, alpha, theta/alpha, alpha peak frequency and frontal 0.5-2 Hz power, plus time in block. Labels are defined within person and block type. |
| T4 Cardiac field artefact | The ECG's electrical field reaches the scalp. A bigger or differently shaped QRS gives different embeddings. | K2: regress ECG (and lags ±20 ms, plus its derivative) out of every EEG channel per segment, re-embed and rerun P1/P2b. If the gain over HAND falls by more than half, the result is called artefact. |
| T5 Breathing | Breathing slows in deep meditation and modulates HR (RSA). | HAND includes respiration rate and amplitude from the RESP channel (ds008836) or the belt (ds001787). |
| T6 Arousal | Skin conductance falls with depth. | HAND includes the GSR level and slope. |
| T7 Not about the heartbeat | Any state difference changes embeddings whatever the timing. | P3: R-locked vs randomly timed windows from the same segments, same count, same model. |
| T8 Pretrained weights not needed | A random network with the same architecture separates the states. | P4: UBM vs PERM, reported everywhere. |

## 3. Premortem: it's tomorrow and this failed. Five most likely reasons, ranked

1. **HAND wins again (most likely, about 55%).** Depth ratings track alpha/theta, HR and drowsiness, and UBM adds nothing beyond them. This is how every wave 1 test died.
   *Kill test:* P2b (UBM+HAND vs HAND, person-wise cluster bootstrap). If it fails, the verdict is NULL however good UBM alone looks.
2. **The ratings carry too little within-person signal to decode at all (about 20%).** Ratings are coarse (1-5, mostly 2-4), the median split drops ties, and Reggente et al. decoded depth with modest accuracy. Every model is then at chance.
   *Kill test:* the shuffled-label null for HAND as well as UBM. If HAND is also at chance, the verdict is NULL for lack of signal, not because UBM failed. This is reported separately.
3. **Random timing does as well as R-locking (about 15%, given 1 passes).** The embeddings carry the state, not the heartbeat response.
   *Kill test:* P3. If R-locked minus random is under 0.02 AUC or not significant, the heartbeat claim is dead even if UBM beats HAND.
4. **The cardiac field artefact carries it (about 10%).** UBM reads the ECG's footprint, whose shape changes with HR and posture.
   *Kill test:* K2 (ECG regressed out).
5. **The second dataset can't replicate for structural reasons.** ds001787 rates depth 0-3, mixes experts with novices, has 256 Hz BioSemi data, and the ECG electrode has to be found among unlabelled EXG channels.
   *Kill test:* an automatic ECG-channel rule with a pre-registered quality gate (kurtosis and plausible HR). People who fail the gate are excluded before labels are joined. If fewer than 10 people pass, the second-dataset test is reported as underpowered, not as a replication or failure.

Others considered: the SAPO tones dominate the embeddings (report SAPO and SILENT separately), and person-level leakage (person-wise CV and features z-scored within person × session, without labels).
