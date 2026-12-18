# Results: W2 #48, heartbeat-locked UBM embeddings vs meditation depth

**Headline: NULL.** In 34 Vipassana meditators (ds008836), heartbeat-locked UBM embeddings decode the meditator's own deep vs shallow ratings only weakly (within-person AUC 0.530, Holm p = 0.08, below the 0.55 bar). A domain-expert handcrafted set does clearly better (0.591). Adding UBM to it doesn't help (−0.014). Locking windows to the R-peak is no better than random timing (−0.006). The only pre-registered test that passed is P4: real weights beat scrambled weights (+0.028, Holm p = 0.033), and scrambled weights sit at chance (0.502). The second dataset (ds001787) is underpowered (9 people usable) and shows the same pattern.

All numbers are in `results/primary_ds008836.json`, `results/second_ds001787.json`, `results/exploratory_*.json` and `results/summary_tables.md`. The pre-registration hash is in `docs/00_hashes.txt` (`4ec4c613…`, 13:26 UTC, before the bulk download).

## 1. Data actually analysed

| | ds008836 (primary) | ds001787 (second) |
|---|---|---|
| Sessions built | 78 (all); 77 with ≥1 segment | 40; 33 with ≥1 segment |
| Sessions lost | sub-011 ses-2: every segment failed the RR gate (unusable ECG) | 4 failed the ECG gate (sub-004 and sub-011, both sessions), 2 failed the log/EEG alignment gate (sub-013, sub-014 ses-01) |
| Rating segments kept (gates passed) | 1,633 (58 dropped for implausible RR) | 753 (8 dropped for implausible RR) |
| Labelled segments (after the median split within person × block type; ties dropped) | 401 deep / 455 shallow | 92 / 88 |
| People with ≥4 deep and ≥4 shallow | **34 of 39** | **9 of 20** (below the 10 the premortem set for a real test) |
| Windows (R-locked; same number random) | 17,117 | 3,600 |
| Depth distribution | 1:117, 2:393, 3:545, 4:446, 5:132 | 0:73, 1:278, 2:290, 3:112 |

## 2. Primary dataset ds008836: pre-registered tests

Mean within-person AUC (held-out people, GroupKFold(5)); null = 200 segment-label shuffles within person × block type.

| Feature set | Within-person AUC | Segment-level | Pooled | Null mean / 95th pct | Null p |
|---|---|---|---|---|---|
| UBM R-locked | 0.530 | 0.546 | 0.523 | 0.504 / 0.524 | 0.020 |
| UBM random timing | 0.536 | 0.552 | 0.531 | – | – |
| **PERM** R-locked (scrambled weights) | **0.502** | 0.500 | 0.500 | 0.501 / 0.512 | 0.403 |
| UBM R-locked, ECG regressed out (K2) | 0.530 | 0.545 | 0.528 | 0.504 / … | 0.035 |
| **HAND** (62 features) | **0.591** | 0.589 | 0.573 | 0.509 / 0.561 | 0.010 |
| UBM + HAND | 0.577 | 0.598 | 0.566 | 0.508 / 0.537 | 0.005 |
| UBM(ECG-regressed) + HAND | 0.574 | 0.594 | 0.567 | – | – |
| HAND: cardiac only (HR, SDNN, RMSSD, LF/HF, RR) | 0.527 | 0.526 | 0.514 | – | – |
| HAND: HEP only | 0.519 | 0.520 | 0.511 | – | – |
| HAND: spectral only | 0.574 | 0.573 | 0.573 | – | – |
| HAND: movement, eyes, respiration, GSR, time | 0.613 | 0.619 | 0.598 | – | – |

| Test (Holm family of 5) | Effect | p raw | p Holm | Pass? |
|---|---|---|---|---|
| P1 UBM decodes depth (AUC ≥ 0.55 and p < 0.05) | AUC 0.530 | 0.020 | 0.080 | **No** |
| P2 UBM > HAND | −0.061 [−0.107, −0.016] | 0.997 | 1.000 | **No** (HAND significantly better) |
| P2b UBM+HAND > HAND (core claim) | −0.014 [−0.064, +0.037] | 0.702 | 1.000 | **No** |
| P3 R-locked > random timing | −0.006 [−0.017, +0.005] | 0.850 | 1.000 | **No** |
| P4 UBM > PERM | +0.028 [+0.005, +0.051] | 0.007 | 0.033 | **Yes** |

Verdict rule (§4): P1 fails and P2b fails → **NULL**.

### Kill tests (ds008836)

- **K1 random timing:** random windows score 0.536, R-locked 0.530. Whatever UBM picks up isn't tied to the heartbeat.
- **K2 ECG regression:** UBM 0.530 → 0.530 (paired diff +0.000 [−0.015, +0.014]); UBM+HAND 0.577 → 0.574. The cardiac field artefact isn't driving anything, but there was nothing for it to drive.
- **K3 PERM:** at chance (0.502, null p = 0.40). Pretraining adds a small, real amount over a random network.
- **K4 block type:** SAPO (tones every second): UBM 0.562, HAND 0.601, UBM+HAND 0.608, PERM 0.516, random 0.568. SILENT: UBM 0.490, HAND 0.523, UBM+HAND 0.497, PERM 0.515, random 0.493. Almost all decodability, for every feature set, sits in the SAPO blocks (see danger item 2).
- **K5 what HAND carries:** heart rate/HRV 0.527 and HEP 0.519 are near chance. The useful HAND parts are movement/eyes/respiration/GSR/time (0.613) and spectral (0.574). So "depth beyond heart rate" was never the hard bar here: heart rate itself barely tracks depth.
- **K6 confidence ≥ 3:** UBM 0.524, HAND 0.589, UBM+HAND 0.577. Same picture.
- **K7 segment level:** UBM 0.546, random 0.552, HAND 0.589, UBM+HAND 0.598, PERM 0.500. Averaging windows helps UBM a little, but it still trails HAND. The +0.009 for UBM+HAND over HAND at segment level is descriptive and untested.

## 3. Second dataset ds001787 (underpowered: 9 people)

| Feature set | Within-person AUC | Null p |
|---|---|---|
| UBM R-locked | 0.571 | 0.020 |
| UBM random | 0.575 | – |
| PERM R-locked | 0.543 | 0.010 |
| UBM ECG-regressed | 0.602 | 0.010 |
| HAND (no EMG in this set) | 0.610 | 0.080 |
| UBM + HAND | 0.588 | 0.020 |
| UBM(ECG-regressed) + HAND | 0.618 | – |

| Test (Holm family of 5) | Effect | p raw | p Holm | Pass? |
|---|---|---|---|---|
| S1 UBM decodes depth | 0.571 | 0.020 | 0.100 | No |
| S2 UBM > HAND | −0.039 [−0.110, +0.029] | 0.868 | 1.000 | No |
| S2b UBM+HAND > HAND | −0.022 [−0.089, +0.036] | 0.755 | 1.000 | No |
| S3 R-locked > random | −0.005 [−0.024, +0.017] | 0.691 | 1.000 | No |
| S4 UBM > PERM | +0.028 [−0.027, +0.080] | 0.166 | 0.664 | No |

(The pre-registration named this family {S1, S2b, S3, S4}. The code applied Holm across five tests, including S2, which is slightly more conservative. Nothing is near passing either way.)

The direction matches the primary set everywhere: HAND ≥ UBM+HAND ≥ UBM, random ≈ R-locked, PERM lowest. With 9 people it can't confirm or refute anything.

## 4. Exploratory (post hoc, not pre-registered)

- **E1 Which single features track depth within person (ds008836, 34 people, t-test of per-person AUC vs 0.5).** Higher GSR level (AUC 0.60, p = 0.001). Smaller respiration amplitude (0.42, p = 0.002). More relative theta, central 0.57 and posterior 0.57. Less frontal 0.5-2 Hz power (fewer slow eye movements; 0.42 and 0.47). Later in the block (0.55, p = 0.02). Less posterior alpha and beta. Heart rate, HRV and HEP aren't in the top 12.
- **E2 Without time in block**, HAND still scores 0.592 and UBM+HAND 0.576. So HAND's lead isn't a time-in-block artefact. Time alone scores 0.553.
- **E3 What UBM embeddings track** (person-held-out ridge, r between prediction and feature): posterior alpha r = 0.46, time in block 0.18, HR 0.16, GSR 0.15, EMG 0.06. Random-timed windows give the same values (alpha 0.47, HR 0.15). The embeddings carry alpha state, not anything heartbeat-specific.
- In ds001787: frontal relative theta is up with depth (0.66), respiration amplitude is down (0.30). Same direction as ds008836, but with only 9 people.

## 5. Weird things, ranked by danger (could it be silently wrong?)

1. **The depth label is partly an arousal, breathing and time-on-task label (highest danger for anyone reusing this data).** The strongest single correlate of "deeper" is a *higher* skin-conductance level. Deep meditation should lower arousal, so this runs backwards, which suggests GSR drift over the session (electrode settling) or a time-on-task trend. A naive "UBM decodes meditation depth" claim on this data could be decoding electrodermal drift or block position. HAND includes both, so this run isn't fooled. But any future analysis must include time in block and GSR as covariates.
2. **Nearly all decodability is in SAPO blocks (tones every 1 s), none in SILENT** (HAND 0.601 vs 0.523; UBM 0.562 vs 0.490). Either depth changes the auditory response to the tones (an interesting but different claim from the heartbeat one) or depth ratings mean something different in the two blocks. This is descriptive only. If someone later finds "UBM decodes depth", it must be checked within SILENT blocks.
3. **In ds001787, regressing out the ECG *raised* UBM's AUC (0.571 → 0.602; paired CI −0.081 to +0.019, n = 9).** Least-squares regression per segment can inject segment-specific ECG information into the EEG. With 9 people this is most likely noise, but "cleaned" EEG shouldn't get easier to decode. Treat ECG-regressed features with suspicion. In ds008836 it made no difference.
4. **P4 passes while P1 fails.** Real weights beat scrambled weights by 0.028, but that sits on top of a scrambled-weight score at exactly chance. It shows UBM encodes a little posterior-alpha state (E3), not that it says anything about heartbeat processing.
5. **ds001787 keeps only 9 of 20 people.** Most people answered 1 or 2 nearly every time, so the within-person median split leaves too few segments. The second-dataset test was underpowered by design of the source data, not because of a pipeline bug (6 sessions were excluded by the pre-registered ECG and alignment gates).
6. **Identical Wilcoxon p-values (0.7871) for three different paired tests in ds001787.** With n = 9 the exact signed-rank distribution is coarse. The same sign pattern gives the same p, so this is benign. The bootstrap p-values differ as they should.
7. **The rating anchor sits 5 s before the first press**, but the README says the first press can come up to about 8 s before the rating row. I anchored on `report_window_begin` (the first press), not the rating row, so this is covered.

## 6. Predictions vs outcome

| Quantity | Predicted | Observed (ds008836) |
|---|---|---|
| HAND | 0.60 | 0.591 |
| UBM R-locked | 0.57 | 0.530 |
| UBM random | 0.57 | 0.536 |
| PERM | 0.55 | 0.502 |
| UBM+HAND − HAND | +0.005 | −0.014 |
| R − random | 0.00 | −0.006 |
| Verdict | NULL | **NULL** |

UBM did worse than I predicted. PERM did worse too, which is the one piece of good news for the model.
