# Results: W3 #62 Pigeons asleep in the scanner

**Headline: BLOCKED at the pre-registered power gate.**
- There isn't enough eyes-open wake in ds004465 to detect a UBM+HAND gain of +0.02 AUC.
- Simulated power was **0.12** (within-pigeon t-test) and **0.27** (pooled LOPO bootstrap), against a pre-registered bar of 0.80 on either test.
- That was the predicted range (0.10-0.40).
- **No BOLD was compared with any label.** So there is no UBM, HAND or PERM number for NREM vs wake, and none is implied.

## 1. Danger-ranked oddities (things that could make a future run silently wrong)

1. **Eyes-open wake is partly "a loud sound just played".**
   - The protocol woke the birds with 8 s of ~90 dB sound every 60 s.
   - BEO onsets are phase-locked to a 60-s cycle in 3 of the 14 sessions that have ≥5 BEO bouts (Rayleigh R = 0.83, 0.99, 0.96; p < 1e-5). NREM onsets are locked in 0 of 30.
   - Any wake-vs-NREM BOLD contrast here is at risk of being an auditory-evoked BOLD contrast, which no window or gating rule fully removes.
   - Sound timing is only released for the awake ses-03 runs (`events-stimulus.txt`), not for the sleep sessions.
2. **Copied labels.** `sub-52 ses-01` NREM and REM files are byte-identical to `sub-712 ses-03` (md5 d358dec1…). One of those two scans carries the other bird's hypnogram, or both do. Anyone pooling all sessions would train on wrong labels without noticing.
3. **The scarce class is wake, not NREM.**
   - The scout's note said NREM bouts are too short. That's true only for some birds: NREM gives 13,813 four-second windows overall, with bouts up to 605 s.
   - The real limit is BEO: median bout 2-10 s, and **5 of 15 pigeons have essentially no BEO bout of 4 s or more**.
4. **The pooled-bootstrap test is anti-conservative with 4 clusters.** At true Δ = 0 it fired 5.5-11.5% of the time (nominal 5%). Any "significant" pigeon result from 4 birds would be weaker than it looks.
5. **Minor label hygiene:**
   - `sub-38 ses-01` REM has NaN durations.
   - `sub-38 ses-02` has an unnamed state file (8 short bouts).
   - Two file names break BIDS patterns (`ses_01`, `task-autiroy`).
   - The respiration sampling rate isn't documented.

## 2. Label census (results/label_census.json)

Windows wholly inside a bout, after a +4 s haemodynamic lag. "Eligible" means a pigeon has ≥5 wake and ≥5 NREM windows.

| scan span | wake definition | wake windows | wake bouts | eligible pigeons |
|---|---|---|---|---|
| 8 s | BEO | 159 | 67 | 4 |
| **12 s (primary)** | **BEO** | **79** | **31** | **4 (sub-29, 34, 35, 38)** |
| 16 s | BEO | 50 | 19 | 3 |
| 20 s | BEO | 37 | 13 | 2 |
| 8 s | BEO+LEO+REO | 394 | 255 | 9 |
| 12 s | BEO+LEO+REO | 158 | 95 | 8 |

The pre-flight checklist requires ≥20 independent held-out units. The best case here is 4 (or 9 if one-eye-open is counted as wake, which in birds it often isn't).

## 3. Power gate G1 (results/power_gate.json, results/power_gate_table.csv)

Setup: 200 simulations per cell; HAND AUC 0.85; model correlation 0.8; within-bout ICC 0.5; between-pigeon SD of Δ 0.02.

| design | true Δ | pigeons | power, within-pigeon t | power, pooled bootstrap |
|---|---|---|---|---|
| **12 s, BEO (primary)** | 0 | 4 | 0.035 | 0.055 |
| **12 s, BEO (primary)** | **+0.02** | 4 | **0.12** | **0.27** |
| 12 s, BEO | +0.04 | 4 | 0.33 | 0.62 |
| 12 s, BEO | +0.08 | 4 | 0.73 | 0.97 |
| 8 s, BEO | +0.02 | 4 | 0.17 | 0.40 |
| 12 s, BEO+LEO+REO | +0.02 | 8 | 0.28 | 0.43 |
| 8 s, BEO+LEO+REO | +0.02 | 9 | 0.50 | 0.70 |
| 8 s, BEO+LEO+REO, idealised (no bout clustering, no bird heterogeneity) | +0.02 | 9 | 0.69 | 0.87 |

Reading it:
- At the primary design, an 80%-power detectable gain is about **+0.05 to +0.08 AUC** (pooled vs within-pigeon). That is 2-4× the realistic UBM+HAND gain measured on UBM's home turf (+0.013 to +0.041, CHECK home-turf scorecard).
- No honest reframing reaches the bar. Only an idealised model with an off-question wake definition gets one of the two tests above 0.80.

## 4. Technical feasibility (results/dryrun_sub-29_ses-01_S6.json; labels not used)

- The pre-registered route ran end to end on one session: PCA-8 of in-brain voxels, speed-up 6, 2-s windows (12 s of scan), whole session as one processor call.
- Output: x = (332, 8, 400) and embeddings (332, 384), all finite.
- Between-window SD was 0.138 for UBM and 0.111 for PERM. The 8 PCs explained 16.9% of voxel variance.
- The test is blocked by labels, not by plumbing.

## 5. Second dataset (ds003768)

- Reachable (CC0).
- Stage files exist for all 33 subjects: W 3,343, N1 2,148, N2 1,325, N3 42 epochs, plus uncertain/unscorable codes.
- Not used: the zero-shot test would be scored on the same 79 pigeon wake windows, so it inherits the block.

## 6. Predicted vs actual

| quantity | predicted | actual |
|---|---|---|
| G1 power at +0.02 | 0.10-0.40 → BLOCKED | 0.12 / 0.27 → BLOCKED |
| primary ΔAUC | 0.00 ± 0.03 | not run (blocked) |

## 7. Not done, and why

- Not run, per the gate (D3): the primary BOLD analysis, PERM comparison, shuffled-label null, Holm family, ds003768 zero-shot probe, and kill tests K1-K5.
- None of those could have changed the verdict. Running them on 4 birds would produce numbers with no inferential value, and the brief explicitly says not to force it.
