# Deviations

Each entry is logged before looking at the affected results.

- D-0 (note, not a change): label-free feature caching started at ~03:45 UTC, before the pre-registration hash, to save wall time (as in W6/S2). Two pre-flight units (zan sub-02, surrey sub-001) were built by a separate one-thread process; the batch runner skips existing units. No metric existed before the hash.
- D-1 (before any metric): to finish caching sooner, a third one-thread build stream processed the Surrey list in reverse from ~05:05 UTC. It and stream B both built surrey sub-024 at the same time; saves are atomic (same deterministic recipe), so one copy simply replaced the other. No effect on any number.
- D-2 (POST HOC, logged ~06:30 UTC after reading the primary and kill results; cannot change the verdict): `code/posthoc.py`
  tries to explain the pattern. kNN-UBM\* over-predicts Wake (25-30% predicted vs 9-32% true) and N3 in BOAS. The
  hypothesis is that per-night z makes a frozen-space neighbour vote fragile when a night's stage mix differs from the
  archive's. (a) Per target night (all 67, L0 LOLO): Spearman of κ(kNN-UBM\*) − κ(BEST_SUP) against the night's true
  Wake fraction and against the total-variation distance between the night's stage mix and the archive's. (b) S2-pair
  replication: Surrey → BOAS with S2's exact cross-lab normalisation (global standardisation fitted on the union) and
  S2's comparator (LR-HANDz), on this session's BOAS persons. This asks whether S2's 0.69 vs 0.53 depends on which
  BOAS people were used or on the normalisation. (c) Per-night κ spread for kNN-UBM\* vs BEST_SUP.
- D-3 (reporting only): the stage-distribution table in tables.md lists every supervised arm that was BEST_SUP in any
  lab (NaN where not applicable).
- D-4 (POST HOC, logged ~07:45 UTC, AFTER all results had been read; it cannot change the verdict). Two parent-session
  messages (sent 05:37 and 05:48 UTC) reached this session only after the write-up was finished. They report that HMC
  (Alvarez2022Haaglanden) is in UBM's self-supervised EEG pretraining set. Verified here from the installed package:
  `universal_brain/configs/eeg.yaml` line 106 lists `Alvarez2022Haaglanden` under "overnight sleep (PSG ...)" in the
  EEG corpus-scaling additions, with no holdout. BOAS ds005555, Surrey ds005207 and ZAN ds007181 do not appear in any
  universal_brain config (this agrees with the A1 audit). The hashed primary is unchanged. `code/posthoc_unseen.py`
  adds the requested split: (a) an unseen-only analysis with HMC removed from the archive AND as a target (archive = the
  other two unseen labs; targets BOAS, Surrey, ZAN; same arms, same night bootstrap, swap test, Holm over 3, label
  null, PERM, 4-class no-Wake check); (b) HMC reported separately as the only seen target.
