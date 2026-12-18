# W2 #76: reviewers, boring twins, dataset check

Written 2026-12-16, before any EEG sample was downloaded. Idea: round 2 #76 / idea-scout #40, "does a brain model hear the difference between making it up and playing it from memory?"

## 0. Dataset check, done first (the lesson from wave 1)

| Dataset | What I checked | Finding |
|---|---|---|
| ds003570 "EEG: Improvisation and Musical Structures" (Columbia, Goldman/Sajda; CC0; 38.8 GB) | README, participants.tsv, dataset_description.json, channels.tsv, eeg.json, one events.tsv (sub-005), S3 file sizes | **No improvised and composed conditions.** The only task is `AuditoryOddballChords`: people *listen* to three-chord progressions (ii-IV-I and similar) and spot deviant middle chords. Nobody plays. "Improvisation" is the *group* column: `Imp` = 24 improvising musicians, `Cl` = 16 classically trained musicians. Events are chords, standard/deviant codes and response feedback ("Correct - Function!"). |
| ds008427 Balinese gamelan MoBI (Contreras-Vidal lab; CC0) | Bucket listing, then GET/HEAD on README, participants, events, .vhdr/.eeg, with and without a versionId | **Unreachable.** Every file except `dataset_description.json`, `CHANGES` and some derivative figures returns HTTP 403 AccessDenied on `s3.amazonaws.com/openneuro.org` (the objects are listed but not public). The labels can't be checked. Even if reachable, its tasks are `rehearsal`, `performance` and `calibration` of composed gamelan repertoire, so improvised vs composed probably isn't marked. |

**Search for a replacement** (the instruction was to swap in the closest public improvisation EEG):
- I read every OpenNeuro dataset's `dataset_description.json` and README on S3 (2,584 datasets) and grepped them for improvis / jazz / piano / guitar / musician / instrument. Only ds003570 mentions improvisation. The other music hits are fMRI, or EEG without playing: ds004152 Drum Trainer (no improvisation), ds008322 Duorhythm (tapping), ds002873 musical syntax.
- Hugging Face dataset search for improvisation / music EEG / piano / guitar / jazz turned up nothing relevant.
- The literature has the right within-performer contrast, but not as reachable data:
  - Sasaki, Iversen & Callan 2019, *Front Hum Neurosci* 13:435, PMC6915035: guitarists alternate improvisation and prepared playing. Data "available from the authors on request".
  - IEEE DataPort "Mobile EEG recordings of musical (jazz) improvisation": needs an IEEE login, which is registration, so I didn't use it. It has no composed condition anyway.
- **Conclusion: the question as posed (within-performer improvised vs composed) is BLOCKED on public reachable data.**

**What I run instead (logged swap, see the preregistration):** the closest public improvisation EEG is ds003570. The question it *can* answer is a trait question, not a state question: "Can frozen UBM features tell an improvising musician from a classically trained musician, from their EEG while both listen to identical chord progressions, holding out whole people, better than PERM and better than a music-cognition HAND set?" It isn't the requested idea, and it will be labelled SUBSTITUTE everywhere. No second dataset exists for it, so the second-dataset test is BLOCKED and declared as such in advance.

## 1. What two hostile reviewers would insist on

**Skeptical reviewer of foundation-model transfer claims**
- The unit is the *person*. With 40 people (fewer after exclusions), any window-level AUC is pseudo-replication. Report person-level AUC with a person-resampling CI, and hold out whole people.
- Hold the frozen-feature claim to strong baselines: UBM must beat HAND (an expert's band-power set) and PERM (same architecture, scrambled weights). If PERM does as well, the "pretrained knowledge" story is dead.
- With 384-dim features and about 40 people, overfitting and lucky splits dominate. Use a fixed, pre-registered probe (the round 1 logistic-regression grid with nested CV), repeat the outer splits (10 repeats x 5 folds), and use a 200-rep shuffled-label null run through the whole pipeline.
- Demographic confounds: group is badly entangled with sex (Imp 20 M / 4 F, Cl 4 M / 12 F, from participants.tsv). Sex differences in EEG amplitude and spectrum are well documented, so a "group decoder" may just be a sex decoder. That has to be the first kill test, not a footnote.

**Artefact-hunting signal engineer**
- The recordings aren't uniform. S3 sizes range from 14 MB to 1.33 GB, so some files are short, decimated or broken. Screen every file (duration, sample rate, flat or railed channels) *before* labels touch anything, with a fixed rule.
- Possible recording-session confounds: the two groups may have been recorded in different periods, with different caps, impedances or reference handling. Within one public dataset these can't be fully separated. Report HAND "nuisance" features (line-noise residual at 60 Hz, broadband variance, flat-channel count), and require that UBM's advantage survives adding them.
- Muscle (EMG band 30-75 Hz after UBM's 200 Hz resampling and low-pass), eye blinks (frontal delta) and drowsiness (time in session) must sit in HAND and be gated.
- Stimuli are identical across people (the same trial orders within block types, shuffled block order), so auditory evoked activity is matched by design. But people *respond* (accuracy feedback events), and improvisers categorise better (Goldman 2020), so motor responses and behaviour differ by group. Include a behaviour-only model.

## 2. Boring twins and how each is ruled out

| Twin | Why it could fake a result | How it's ruled out (pre-registered) |
|---|---|---|
| T1 Sex | Group ≈ sex here (AUC of sex for group ≈ 0.79 by count) | K1: sex-only model AUC; UBM AUC computed *within sex* (average of within-M and within-F person AUCs); features z-scored within sex in training folds and re-fit. Kill if UBM within-sex AUC < 0.60, or UBM ≤ the sex-only model |
| T2 Age / handedness | Imp is slightly younger with more left/ambidextrous people | K2: age+handedness-only model; must sit below UBM |
| T3 Muscle (EMG band) | Tension or jaw clenching while listening differs by group | HAND has 30-75 Hz relative power per region. K3: rerun dropping windows above the pooled 80th percentile of EMG-band power |
| T4 Eyes / blinks | Eyes open vs closed, blink rate | HAND has frontal (Fp1/Fp2) delta and the Fp/O alpha ratio. K4: rerun after dropping windows whose frontal 0.5-3 Hz power is above the pooled 80th percentile |
| T5 Time in session / drowsiness | Groups may tire differently | K5: train and test on first-half windows only, then on second-half only. The effect must appear in both (AUC ≥ 0.60) |
| T6 Behaviour / motor responses | Improvisers are more accurate, so response-related activity differs | K6: behaviour-only model (correct-response counts per category from events.tsv) |
| T7 Recording quality / batch | File size and format differ, maybe by recording period | K7: nuisance-only model (60 Hz residual, total variance, flat-channel count, original sample rate, duration); UBM must beat it and UBM+nuisance must beat nuisance |
| T8 Tempo / loudness / auditory evoked | Identical stimuli for everyone | Matched by design; no extra test |
| T9 Movement (accelerometer) | Nobody plays in ds003570, and there's no accelerometer | Not applicable. The movement-matched design of the original idea can't be built (BLOCKED with the idea) |
