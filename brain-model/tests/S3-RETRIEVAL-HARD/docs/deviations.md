# Deviations

Each entry is logged before looking at the affected results.

- D-1 (note, not a change): label-free feature caching (`code/run_build.sh`) started at about 03:52 UTC, before the
  pre-registration hash, to save wall time. W6 and S2 did the same. No retrieval metric existed before the hash.

- D-2 (added analysis, logged 2026-12-18 ~05:50 UTC, before any retrieval metric was computed): **pretraining-overlap split.**
  The parent session reported that other tests' datasets were in UBM's own self-supervised pretraining. The primary
  analysis and pass rule stay exactly as hashed. Added: every result is also reported split by "in UBM pretraining" vs
  "not", and the pass rule is re-evaluated on the not-in-pretraining labs only, as a prominent secondary.
  Evidence (installed packages universal-brain 0.1.1, neuralbench/neuralfetch 0.5.0):
  - `universal_brain/configs/grids/scaling.yaml`: the released sizes (incl. `base`) were trained with `dataset: extended`.
    The README adds that the v0.1 checkpoints used "a subset of the pretraining studies" (which subset is not stated).
  - `universal_brain/configs/eeg.yaml`, `extended` → "overnight sleep (PSG...)": **Alvarez2022Haaglanden (HMC) is listed**.
    Also `neuralbench/plots/_models.py::_PT_UNIVERSAL_BRAIN` (529 studies, all devices) contains Alvarez2022Haaglanden.
  - Neither list contains Ds007181, Ds005185 (EESM19), Ds005305, Ds007823, nor any study class in neuralfetch whose
    URL points to those accessions (grep). The large corpora in the list (TUEG, PEERS ds004395, TDBRAIN, NMT) are other data.
  - NeuralBench holds its test subjects out of pretraining. Replicating the HMC sleep_stage split (SklearnSplit by
    subject, test 0.2, seed 33, 151 subjects) puts SN026, SN029, SN031, SN040 of my 20 HMC nights in the test split;
    the other 16 were probably seen. This replication is unverified (pre-split cropping could shift it), and 4 nights
    are too few for a within-lab split, so HMC is treated as in-pretraining as a whole.
  Classification: **HMC = in pretraining (likely, ~16/20 nights); ZAN, EESM19, FRANCE, CUBA = not in pretraining.**
  Secondary rule (not-in-pretraining only): P-NW ≥ +0.02 in both ZAN and EESM19 AND P-ALL ≥ +0.03 in ≥3 of
  {ZAN, EESM19, FRANCE, CUBA}, same Holm family and kills as the primary.
