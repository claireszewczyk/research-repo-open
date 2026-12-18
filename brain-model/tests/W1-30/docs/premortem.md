# Idea #30: what reviewers would demand, the boring twins and the premortem

Written before any primary data download, alongside docs/preregistration.md.

## 1. What two hostile reviewers would insist on

**A skeptic of foundation-model transfer claims:**
- "Any big random network gives decent features for a smooth 1-D curve." So UBM must beat the same architecture with scrambled weights (PERM, best of 3 seeds), not just a chance level.
- "Within-lab SOH prediction is easy because capacity fades monotonically with cycle count." So the headline is the **cross-lab** test (train HUST, test Aalborg, no tuning on Aalborg), plus a cycle-index twin (CYC) inside HUST.
- "Beat the obvious engineer's baseline, not a straw man." So HAND gets the duration feature on purpose, and the linear model on the raw curve (LIN-RAW) is reported.
- "Holdouts must be by cell, not by cycle." Cycles of one cell are near-duplicates.

**An artifact-hunting signal engineer:**
- "File length is capacity." A charge or discharge file of a weaker cell is shorter. So every window has fixed length in a fixed state-of-charge band, and duration is never in UBM's input.
- "Resolution and interpolation are lab fingerprints." HUST logs every 5 s and Aalborg every 1 s. So both labs are resampled to the same 64-point grid, with a 32-point re-run (K5).
- "The voltage level is just overpotential: IR grows with age and with C-rate." UBM's input is robust-scaled, which removes level, and a two-number LEVEL2 twin is reported (K3).
- "The end of the band runs into the top-of-charge knee earlier for a weak cell, which is duration in disguise." So the band is shifted away from the knee (K2).
- "5C against C/2 is a different experiment." So the Aalborg C/4 charge is re-run as a rate check (K1).

All of these are folded into the pre-registration (sections 3–8).

## 2. Boring twins and how the design rules each out

| Twin | Why it would fake a result | How it's ruled out |
|---|---|---|
| T1. Discharge or charge **duration / file length** encodes capacity | A weak cell's segment is shorter, so any model that sees length wins | Fixed-length windows over a fixed normalised-charge band, so length is constant by construction. HAND gets DUR in raw seconds, and UBM must beat it (H2, H4) |
| T2. **Cycle count**: capacity fades with use, and anything that drifts with use predicts SOH | Within-lab ρ is inflated | The headline is cross-lab, where cycle counts aren't comparable. CYC baseline and within-cell partial correlation (K4) |
| T3. **Voltage level / resistance growth** | A simple level shift predicts SOH | UBM input is robust-scaled, LEVEL2 twin (K3), HAND includes level |
| T4. **Knee proximity** at the end of the band | A weak cell's voltage climbs sooner near full | Band shift to [0.05, 0.45] (K2) |
| T5. **Lab fingerprint** (resolution, noise, C-rate) | The cross-lab score becomes an offset rather than a ranking | Rank metric (Spearman), common grid, 32-point re-run (K5), C/4 re-run (K1) |
| T6. **Any random network** works | "Foundation model" adds nothing | PERM best-of-3 (H1, H3) |

## 3. Premortem: it's tomorrow morning and this failed. Five likeliest reasons, ranked

1. **Rate and protocol mismatch kills transfer for every method.** HUST charges at 5C and Aalborg at C/2. The curve shapes differ in kind (overpotential, heat), so no probe trained on HUST ranks Aalborg checkups. *Kill test K1* (C/4 re-run) and *gate S1* (within-lab must work first) separate "nothing transfers" from "UBM is useless".
2. **HAND and LIN-RAW simply win.** A ridge on 64 raw voltages already captures the dV/dq shifts that track capacity loss in LFP, and UBM's robust scaling throws away the level information that carries most of the signal. *Tested directly* by H2/H4 and the LIN-RAW baseline, and K3 shows whether level is the carrier.
3. **Aalborg's SOH range is too narrow, or too few cells.** With 3 cells and maybe 100% down to 90% capacity, ρ is noisy and dominated by between-cell offsets. *Mitigation*: block bootstrap, per-cell ρ required to agree, AUC at 0.90 reported only if both classes exist. No kill test can fix this, so it's reported as a limitation.
4. **Hidden duration leak.** The window drops out for low-SOH cycles (selection), or the band end touches the knee. *Kill test K2* (band shift, partial correlation controlling for DUR) and dropped-window counts by SOH bin.
5. **The official processor's 0.1 Hz high-pass and robust scaling erase the slow V(q) trend.** The model only sees tiny wiggles, which are dominated by interpolation detail. *Kill test K5* (32-point grid). HAND's raw-curve features tell us whether the information was in the trend.

Others considered:
- PERM happens to be strong because a random transformer on a smooth curve is a fine feature extractor. That's covered by H1/H3 being the confirmatory comparison.
- HUST's multi-stage discharge protocols differ per cell, which makes the label noisy. The label is a discharge capacity, and protocol-dependent capacity is real variation, so it's reported.
