# S5 premortem (written before any real metric)

## What a skeptical reviewer would insist on (and how it is folded in)

1. "Prove UBM never saw it." ds005385 is a NeuralBench *primary* (age/sex), and the paper says primary datasets are
   left out of pretraining whole (A1). The P2 reference labs are absent from all UBM sources (A1). Folded in: the
   dataset choice itself; stated in the write-up.
2. "Eye state is easy; you'll be at ceiling." Folded in: macro P@5 plus mAP and P@1/P@20 reported; scaling curve
   with small piles (10/30/60 people), where ceilings bite less.
3. "Compare against the strongest handcrafted arm, not a weak one." Primary comparator is HAND+ART+AMP (the arm that
   dented BOAS in S2), not HAND\*.
4. "One person per query, no self-retrieval." Neighbours from other people only; asserted in the self-test.
5. "No forking paths." Recipe frozen from S2; the only adaptation (unit = the person's EC+EO pair) is forced by the
   file layout and written here before data; subject draw is seeded and stored.
6. "Multiple tests." Holm over P1 and P2; kills are pass/fail, not cherry-picked.
7. "Lab fingerprint." P2 pile comes only from two other labs; z is computed within each lab's units.

## What an artifact-hunting signal engineer would insist on

1. **EC and EO are different files.** Any file-level property (length, line noise on that run, electrode drift,
   impedance settling, amplifier state) is perfectly confounded with the label. Folded in: FILE twin as an arm and as
   residualisation; equal-count subsampling (EO and EC files differ slightly in length); TIME twin (position in file).
2. **Blinks.** EO windows contain blinks, EC windows almost none. A model can win by "seeing blinks" better than
   handcrafted spectra. Folded in: blink rate + blink amplitude added to ART; ART is a kill as an arm and as a
   residualisation, and is inside the primary comparator.
3. **EMG / high-frequency.** Folded in: 20-30 and 30-45 Hz power per channel in ART; AMP residualisation.
4. **Sampling-rate / filter mismatch across labs (1000 vs 500 Hz)** in P2. UBM's processor resamples; HAND
   resamples to 200 Hz. Reported per reference lab.
5. **Header timestamps leak.** EDF start times are conversion stamps with EO always earlier: excluded from all features.
6. **Normalisation leaks.** z per unit over ALL windows, never class-aware.

## Boring twins (could a dull explanation produce a UBM win?)

| twin | how tested |
|---|---|
| amplitude / line noise | AMP arm; symmetric residualisation of both arms (kill 1) |
| eye/muscle artifact incl. blink rate | ART arm (kill 2a), residualisation (kill 2b), inside HAA |
| time in recording | TIME arm and residualisation (kill 3) |
| file identity / recording block | FILE arm and residualisation (kill 4); equal-count (kill 7) |
| hubness | CSLS and mutual-NN (kill 5) |
| one class drives it | leave-one-class-out (kill 6) |
| a few people drive it | leave-one-subject-out (kill 8); per-person sign test |
| session order (EO before EC or the reverse) | **untestable**: true order is not in the data (header times are conversion stamps). Partial cover: TIME twin, FILE twin. Listed as a limitation and a next test (acq-pre vs acq-post blocks). |

## Premortem: "it is six weeks later and S5 failed / misled us. Why?"

1. **Ceiling.** Both arms near 0.95, Δ squeezed below +0.03 → WEAK/NULL by arithmetic, not biology. Watch the
   scaling curve and mAP.
2. **ART-with-blinks matches UBM** (kill 2a). Then UBM's edge may just be good blink detection. Would mean KILLED.
3. **HAA's concatenation is dominated by HAND (477 of 601 dims)**, so it is effectively HANDz. If UBM beats HAA but
   ART alone is better than HAA, kill 2a fires anyway; the verdict rule handles it.
4. **P2 fails from lab fingerprinting** (ds004148 Chinese lab, ds003478 US lab, Getzmann German lab): both arms
   transfer badly, Δ2 noisy. Would give WEAK even if P1 is real.
5. **Bug in the pair-unit z**: e.g. one file much longer so its windows dominate the mean. Mitigated: equal-count
   kill and Spearman vs window-count difference.
6. **A file-level artifact (e.g. 50-Hz level differs between EO and EC runs).** FILE twin catches what it measures;
   it cannot catch unmeasured file properties. Untested residual risk stated in the write-up.

## Kill thresholds (copied from preregistration.md §5)

AMP residualised CI ≤ 0; ART\*/TIME\*/FILE\* ≥ UBM\* − 0.01; ART/TIME/FILE residualised CI ≤ 0; CSLS or mutual-NN Δ ≤ 0;
leave-one-class-out Δ ≤ 0.01; equal-count Δ < 0.03; LOSO min Δ < 0.03.
