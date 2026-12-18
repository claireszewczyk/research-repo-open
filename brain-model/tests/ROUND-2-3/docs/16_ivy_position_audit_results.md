# Results: round 1 ivy claims under a position sweep

**Headline: both pre-registered claims SURVIVE.** Round 1's ivy results don't depend on the made-up electrode position. My prediction that the rain claim would fail was wrong.

- **Pre-registration.** `docs/15_preregistration_ivy_position_audit.md`, SHA-256 `a45840f8…`, commit `94fab00`, before any ivy window was built.
- **Raw numbers.** `results/ivy_position_audit.json`.
- **Data.** 13,683 windows, 4 plants.
- **Compute.** CPU only, $0 GPU.

**Reproduction check: passed.** At round 1's C3/C4, rain comes out at UBM 0.9479 and HAND 0.9188, against round 1's 0.948 and 0.919.

| Task | UBM, lowest to highest across 8 pairs (range) | HAND | UBM − HAND, lowest to highest | CI above 0 | Call | UBM − scrambled (PERM0) | Call |
|---|---|---|---|---|---|---|---|
| Rain (T2) | 0.9435 (Fp1/Fp2) to 0.9479 (C3/C4, F3/F4); R = 0.004 | 0.919 | +0.025 to +0.029, lowest CI bound +0.012 | 8/8 | **SURVIVES** | about +0.15 to +0.16 | **SURVIVES** (8/8) |
| Humidity (T3) | 0.827 (P3/P4) to 0.840 (F3/F4); R = 0.014 | 0.770 | +0.057 to +0.070, lowest CI bound +0.036 | 8/8 | **SURVIVES** | about +0.07 | **SURVIVES** (8/8) |

Scrambled-weight AUCs barely move either (rain 0.786–0.792).

## What this does and doesn't change

- **Position is not round 1's problem.** With two channels trained and tested at the same site, the made-up coordinates move rain by under half a point. That's far less than the mice in round 3 (up to 0.04). The danger found in rounds 2 and 3 is mainly a zero-shot, cross-species problem.
- **Round 1's verdict stands for its own reasons.** This audit used all days, as round 1's primary test did. Round 1's kill tests still say:
  - The lead over handcrafted features disappears once recorder-gap days are dropped (+0.004, null).
  - About 77% of the lead over scrambled weights is explained by electrode-pop counts.
  - The probe scores 0.49 at the second (vineyard) site.
  - The dataset authors' own best single rain feature measures jumps in the signal (`docs/14_ivy_files_received.md`).

  So rain at this site still reads as a wet-electrode effect, now one that is robust to position.
