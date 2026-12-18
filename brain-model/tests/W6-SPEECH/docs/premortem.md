# W6 heard-speech segment matching: skeptic, twins, premortem (written before any real fit)

## 1. What two hard reviewers would insist on

**Skeptical foundation-model reviewer**
- Strong linear baseline: the classic backward model (band-limited 1–8 Hz EEG plus 8–30 Hz envelope, lags 0–500 ms, ridge). It must also get a per-recording z-scored version (HANDz) and an all-channel version (HAND-full), so a 32-channel restriction can't handicap it.
- PERM (weights permuted within each tensor, seed 7) on every UBM readout, under identical preprocessing.
- **Pretraining contamination.** The installed `universal_brain` config lists *Broderick2018Electrophysiological* (= ds004408) among the "base" pretraining studies with stimuli. The released checkpoint has a `stim_time_positions` feature (20 Hz stimulus stream, audio = w2v-BERT 2.0), so the encoder may have been trained to predict audio features from these exact recordings. A UBM win on ds004408 is therefore not clean. The clean test is ds004718 block 3. ds004718 is NeuralBench's speech secondary (Momenian2024PetitEeg) with `test_split_query: block == 3`, and `neuralbench_holdout.py` removes NeuralBench test stimuli from pretraining. The verdict leans on dataset B.
- Hold out whole runs/blocks (never random windows). Select the arm on a validation split, never on test.
- Shuffled-alignment null with ≥200 circular shifts much larger than the auditory delay.

**Artifact-hunting signal engineer**
- Eye movements and blinks can follow sentence structure (pauses, prosody). ds004718 has VEO/HEO, so use them. ds004408 has no EOG, so use Fp1/Fp2/AF3/AF4 as a proxy.
- Temporal-muscle (T7/T8 8–30 Hz) bursts can track speech rhythm.
- Neighbouring 3-s segments share brain responses that spill over their boundaries. Re-test with 10-s gaps.
- Sentence onsets/offsets (silence vs speech) make retrieval easy for any envelope tracker. The mel/envelope twins quantify that.
- BioSemi names A1..D32 collide with ear labels, so map to standard names by nearest position before UBM sees them.
- Process each recording separately: one ds004408 run = one recording; one ds004718 subject = one recording.

## 2. Boring twins and how each is ruled out

| twin | how it could fake "UBM matches speech better" | how it is ruled out |
|---|---|---|
| Acoustic envelope / onsets | brain tracks loudness; easy retrieval of loud vs quiet segments | mel-spectrogram target and 2-d envelope+onset target (K2); UBM margin must be larger for the w2v2 target than for the mel target |
| Speech/silence timing (ds004718 sentence gaps) | segments differ in where pauses fall | same as above (envelope target); segments need ≥1.5 s of speech |
| Normalisation asymmetry | UBM processor robust-scales per recording, HAND doesn't | HANDz arm; best of HAND/HANDz is the comparator (chosen on validation) |
| Channel handicap | HAND on 32 channels only | HAND-full (all EEG channels) secondary arm; reported side by side |
| Width at fixed n | UBM-time has 5376 dims vs HAND 2240 | PERM with the same width; ridge alpha tuned on validation for every arm |
| Eye / muscle | EOG follows prosody | K5: EOG-only (or proxy) decoder, and residualising UBM features on EOG/muscle series |
| Neighbour spill-over | adjacent test segments are near-duplicates in brain space | K3: test segments spaced 13 s (10-s gaps) |
| Few subjects | 2–3 good subjects carry the mean | K4: drop top-3, require ≥60% positive |
| Pretraining memorisation (ds004408) | encoder learned audio prediction on these recordings | dataset B block 3 is held out; the verdict requires B |

## 3. Premortem, ranked (likeliest first)

1. **UBM ties or loses to HAND (most likely).** The CHECK-HOMETURF lesson is that UBM loses on timing-precise tasks (P300 −0.096 AUC), and 0.5-s tokens blur 1–8 Hz tracking. *Kill test:* none needed; this is the null.
2. **UBM wins only on ds004408 because of pretraining contamination.** *Kill test:* ds004718 block 3 must also pass; report A and B separately.
3. **The win is acoustic (envelope/silence), not speech-specific.** *Kill test:* K2 mel/envelope twin.
4. **PERM matches UBM (an architecture/width effect).** *Kill test:* K1 (best UBM − matching PERM < 0.01 on B → killed).
5. **Eye/muscle or few subjects drive it.** *Kill tests:* K5 and K4.

Null-side premortem ("it came out null and that was wrong because…"):
- 3-s segments plus 0.5-s tokens are too coarse. Disclosed; the per-time readout keeps 7 time steps.
- ds004718 has only about 13 min of training per subject. The cross-subject secondary pools 20 subjects.
- 32 channels. Disclosed; HAND gets the same set (and HAND-full is reported).
