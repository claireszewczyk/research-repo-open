# Premortem: W6 music-listening matching

Written before any label-dependent fit. Imagine the test failed or misled us. These are the five likeliest reasons, ranked by my judgement of probability, each with a kill test where one exists.

## What the two sceptics insist on (folded into the design)

**Sceptical reviewer of foundation-model claims.**
- The model must beat a fair, tuned, normalised baseline, not a strawman. So HAND gets per-subject z-scoring (HANDz), a tuned GBM as well as a linear probe, and a stimulus-informed envelope-tracking decoder (backward TRF), which is the field's standard tool for music and speech.
- Arm choice must not be made on the test data. The best UBM and HAND arms are chosen on subject half A and frozen, then confirmed on half B, and the reverse.
- PERM has to sit beside every UBM arm.
- The claim needs a shuffled-label null and a held-out-subject design, and must be reported with nulls.
- Pretraining contamination: was this dataset in UBM's corpus? I checked the release config. MUSIN-G isn't listed. ds002721 (Daly) probably is, without labels, so it is exploratory only.

**Artifact-hunting signal engineer.**
- Each song is its own file, so anything that differs by file (gain, drift, file length, filter edges) could carry the label.
- People move to music. Muscle (EMG) and eye activity rise with energetic songs, and loudness could leak electrically from the speakers.
- The song onset response is the same for every song, and the first windows carry it.
- Sampling rate differs by subject (250 vs 1000 Hz), which is harmless across held-out subjects but changes the >40 Hz content.
- So: recording-level nuisance classifiers, a drift-only classifier, an EMG/high-band classifier, a fronto-temporal channel drop and a loudness-only twin, all pre-registered with thresholds.

## Boring twins and how each is ruled out

| twin | why it could fake a UBM "song signal" | how it is ruled out |
|---|---|---|
| Loudness / energy envelope tracking | Songs differ in loudness profile, and EEG tracks the envelope (the auditory steady-state and onset responses). UBM might just be a good envelope tracker. | K2: a loudness-only brain arm (envelope-reconstruction correlations + broadband power). If it matches UBM within 0.01, KILLED. An audio-only loudness/tempo classifier is reported for context. |
| Muscle and eye movement (people move to music) | Energetic songs mean more jaw, neck and face EMG, which is song-specific across people. | K3: an EMG/high-band arm (30-45 and 55-95 Hz power); refit with the 14 frontal/temporal channels removed. |
| File identity (each song is its own file) | Per-file gain, drift and filter edges. Across subjects this only works if nuisance is song-locked. | K6: song from recording-level statistics (one vector per file). K4: song from DC drift and very-low-frequency power (time-in-session proxy). Subjects are always held out. |
| Order / time-in-session | Songs in a fixed order make time-in-session predict song. | The source event files show a different song order per participant (randomised), but 19/20 source files don't match the session files, so order can't be read per file. K4 uses the drift proxy instead. |
| Onset response | The first window of every song holds the same onset ERP, which is not song-specific. It adds noise, not signal. | Reported per window index; a sensitivity check that drops k = 0. |
| Genre-level arousal | Song ID may reduce to "fast vs slow" arousal (a 2-3 cluster problem) rather than song identity. | Confusion matrix and accuracy within tempo-matched pairs are reported (descriptive). |

## Ranked failure reasons

1. **(Most likely) Nothing beats chance much, for anyone.** Cross-subject single-trial song ID from 8 s of EEG is very hard. Most of the signal is subject-specific, and with 12 classes everything may sit at 0.09-0.13, so "UBM vs HAND" is noise. *Kill test / guard:* the shuffled-label null (200 reps) and per-subject balanced accuracy with a sign-flip test. A NULL is reported as NULL; the power estimate is pre-registered (results/power_sim.txt).
2. **UBM ≈ PERM.** As in many past tests, scrambled weights may do as well, because a random deep projection of 32 x 1600 samples carries spectral power. *Kill test:* K1 / P2 (UBM − PERM must exceed 0.01 and be significant).
3. **The "gain" is muscle or eye activity.** Energetic songs cause movement. *Kill test:* K3 (EMG arm; fronto-temporal channel drop).
4. **The gain is loudness tracking that the TRF baseline should already have.** If UBM wins only because the TRF decoder is under-trained on 8-s windows, the right reading is "a better envelope tracker", not "music understanding". *Kill test:* K2 loudness-only arm, plus T2 reported per audio target (onset envelope vs mel vs AST). If UBM's T2 advantage exists only for the onset envelope, it's an envelope-tracking story.
5. **File-level nuisance or a couple of subjects drive it.** *Kill tests:* K6 and K4 recording-level classifiers; K5 drop-one-subject jackknife and a concentration check.

Also possible: wrong onset alignment (song not at 10.0 s). *Guard:* every file's length minus its WAV duration is 10.03-10.06 s (pre-flight, all 240 files), and the grand-average onset ERP at 10.0 s is checked before fitting.
