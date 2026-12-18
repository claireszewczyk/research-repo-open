# W6 heard-speech segment matching: results

**Verdict: NULL** (pre-registered rule: H1 and H2 must survive Holm in both datasets, or pass on the clean dataset B). Every number below is in `results/summary.json`, per subject in `results/per_subject_arms.csv`, and per subject per arm with all 200 null reps in `results/stage1_all_subjects.json`.

## Setup actually run
- A = ds004408 (19 subjects, 20 runs each; train runs 1–14, validation run 15, refit 1–15, **test runs 16–20**). B = ds004718 (first 20 valid subjects; train blocks 0–1, validation block 2, refit 0–2, **test block 3**, the NeuralBench test split held out of UBM pretraining). All 555/555 triggers were found in every B subject checked.
- 32 standard channels for every arm. HAND = 1–8 Hz signal plus 8–30 Hz log-envelope at 10 Hz, 0–0.5 s lags (2240-d). UBM small/base per-time tokens (7 × D) or token mean, raw or per-recording z-scored. PERM (seed 7) for each.
- Target: wav2vec2-base layer 8 over 6 × 0.5-s bins, then PCA 64 (whitened). Validation-tuned ridge. Retrieval among 50 candidates from the same subject's held-out pool. Score = top-10 accuracy (chance 0.20).
- Selection on validation only. A: best UBM = `ubm_base_time_z`, best HAND = `hand_z`. B: best UBM = `ubm_base_time_raw`, best HAND = `hand_raw`. In B, raw and z are numerically identical (one recording per subject; see D4).

## Primary (within-subject, w2v2 target, top-10@50)
| | A ds004408 (in pretraining) | B ds004718 block 3 (held out) |
|---|---|---|
| best UBM | **0.277** | 0.211 |
| best HAND | 0.217 | 0.201 |
| matching PERM | 0.242 | 0.203 |
| UBM − HAND [95% CI] | **+0.060 [+0.036, +0.084]**, 17/19 subjects positive | +0.010 [−0.015, +0.036], 12/20 |
| H1 (UBM − HAND > 0.03): raw p / Holm | 0.013 / **0.039** | 0.92 / 0.92 |
| H2 (UBM > PERM): raw p / Holm | 0.0018 / **0.007** | 0.24 / 0.48 |
| Wilcoxon H1 / H2 | 0.016 / 0.003 | 0.91 / 0.30 |
| shuffled-label (sign-flip, 200) UBM−HAND / UBM−PERM | 0.005 / 0.005 | 0.22 / 0.24 |
| shifted-alignment null p (200 circular shifts ≥ 20 s), UBM / HAND | 0.005 / 0.005 | 0.10 / 0.53 |
| full-pool top-10 (A ~300, B ~90 candidates) UBM / HAND | 0.060 / 0.040 | 0.119 / 0.102 |

Predictions: A UBM − HAND ≈ +0.01 (observed +0.060, **wrong**); A UBM − PERM ≈ +0.05 (observed +0.035); B HAND ≈ 0.30 (observed 0.20, **wrong**: B is at floor); predicted verdict NULL (right, for a different reason than predicted).

All 18 arms per dataset: `results/all_arms_table.md`. In A every UBM arm beats both HAND arms, base > small, per-time > mean, and z ≥ raw. Every PERM arm sits between HAND and UBM.

## Kill tests (pre-registered)
| kill | A | B |
|---|---|---|
| K1 PERM (fires on B if UBM − PERM < 0.01) | +0.035, no | +0.008, **fires** (B at floor) |
| K2 mel twin | margin w2v2 +0.060 vs mel +0.025; UBM mel 0.240 < UBM w2v2 0.277, **no** | margin w2v2 +0.010 vs mel +0.021, no (second condition fails) |
| K2 env target (reported) | UBM 0.298 vs HAND 0.240 | UBM 0.235 vs HAND 0.212 |
| K3 10-s gaps (top-20% of spaced pool) | diff +0.066 ≥ 50% of main, **no** | +0.007, no |
| K4 drop top-3 subjects / % positive | +0.042 / 89%, **no** | −0.006 / 60%, **fires** |
| K5a artifact-proxy-only decoder | 0.216 (≈ chance), **no** | 0.220 vs UBM 0.211, **fires** (everything at chance) |
| K5b UBM residualised on proxy: gain left | +0.048 of +0.060, **no** | +0.006 |

**A survives every kill.** B's kills fire only because nothing in B rises above chance; they don't apply to a non-passing result.

## Secondary
- UBM + HAND (concatenated): A 0.277 (= UBM alone; +0.060 over HAND, p = 4e-5), B 0.217. HAND adds nothing to UBM.
- HAND-full (all EEG channels, 128 in A / 64 in B): A 0.229 (UBM still +0.047), B 0.210. The 32-channel restriction didn't create the gap.
- Cross-subject (5 folds of held-out subjects): A UBM 0.284 vs HAND 0.225 vs PERM 0.240 (UBM − HAND +0.059, p < 1e-6); B UBM 0.211 vs HAND 0.200 vs PERM 0.213 (n.s.).
- **Post hoc (D4, not part of the verdict)**, unwhitened target: A UBM 0.320, HAND 0.238, PERM 0.234 (+0.082, 17/19). B UBM 0.225, HAND 0.204, PERM 0.204; UBM > PERM p = 0.018 and UBM > HAND p = 0.07 (both uncorrected), 14/20 positive. This is a faint, uncorrected, post-hoc hint on the clean data that the whitened target may have been flattening.

## Weird things, ranked by danger (most likely to be silently wrong first)
1. **A's win may be memorisation, not skill.** `universal_brain/configs/eeg.yaml` lists Broderick2018Electrophysiological among "base" pretraining studies with stimuli, and the released checkpoint carries a 20-Hz `stim_time_positions` stream (audio = w2v-BERT 2.0). Broderick has no NeuralBench task, so none of it was held out. The encoder may have been trained to predict audio features from these exact recordings and audio. Nothing in this test can separate that from genuine speech-tracking skill. The clean dataset couldn't adjudicate because it is at floor.
2. **The HAND baseline is barely above chance** (0.217 in A, 0.201 in B). I checked it isn't a bug: a textbook 128-ch 64-Hz backward model from raw files gives envelope r = 0.11 on sub-007, and my features reproduce that exactly. But 3-s retrieval of a 64-PC speech embedding from a linear EEG model is genuinely hard, so "UBM beats a weak baseline" is only half a claim. The post-hoc unwhitened target raised HAND to 0.238 and UBM to 0.320, and the gap stayed.
3. **B is at floor for every method.** Older (65+) Cantonese listeners, about 13 min of training per subject, sentence-by-sentence presentation. A null on B says nothing about UBM.
4. **The cross-subject A result depends on the training stride.** The first (OOM-killed) run at a 2-s stride chose alpha = 1e7 and gave best-UBM fold means of 0.226–0.240. The rerun at a 3-s stride chose alpha = 1e3 and gave 0.261–0.313. The validation-based alpha choice is unstable at this signal level. Within-subject numbers don't share this issue to the same degree, but treat cross-subject as indicative only.
5. **ds004408 raw floats are scaled about 1e8 too large** (units issue; the spectrum is normal). It overflowed float16 storage of the secondary HAND-full series for the first three subjects; this was fixed and recomputed (D3). UBM's processor robust-scales per recording, so its inputs are unit-free. That was verified only indirectly (UBM decodes above chance).
6. **One ds005345 marker file embeds what looks like a participant's name** in its internal data-file field. I didn't use or copy it; the dataset owners may want to know.
7. Lower danger: B raw ≡ z (explained); val > test for all arms (selection optimism from taking the max over 9 alphas on about 60–100 validation segments, the same for every arm).

## Call
**Worth one more round, narrowly:** the A effect is large, robust to every artifact kill and seen in 17/19 subjects, but it can't be separated from pretraining contamination. Settle that before anything else.

## If pursued, the next 3 tests
1. **Clean replication where the linear baseline works.** The Brennan & Hale Alice EEG test files 10–12 (NeuralBench's held-out split) need deepblue.lib.umich.edu allowed. Alternatively, Xiao2026 PKU EEG day-1 (NeuralBench's held-out split) if a public copy exists. Same pipeline and prereg, verdict on held-out stimuli only.
2. **Contamination probe on ds004408.** Compare UBM vs PERM vs HAND on the same Broderick recordings for (a) the audio segments the subjects heard and (b) time-reversed or other-run audio as targets. Also check whether UBM's advantage grows specifically for w2v-BERT-like targets (what pretraining predicted) compared with mel targets. A memorisation signature would be a gain concentrated on pretraining-target features.
3. **The B floor, fixed.** Cross-subject pooling plus the unwhitened target (the post-hoc hint) pre-registered on the remaining 25 ds004718 subjects (HK022 onward), which this test never used. That gives a fresh, clean confirmatory set at no download risk.
