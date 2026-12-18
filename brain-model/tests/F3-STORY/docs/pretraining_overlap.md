# Was Narratives (ds002345) in UBM's pretraining? No. Checked 2026-12-18 ~05:45Z

This check came after the hash and was asked for by the parent session. It changes no part of the pre-registered analysis and was done before any real retrieval result existed.

## Evidence (universal_brain 0.1.1 as installed; HF checkpoint facebook/universal-brain-small, snapshot 06466d94…)
- configs/grids/scaling.yaml line 16: the released `small` run trained on `dataset: extended` with `stim: fused`.
- configs/fmri.yaml (sha256 64bcc726…) lists every fMRI pretraining study.
  - base: Bellec2024Mario, Bellec2024Shinobi, Li2022Petit (Le Petit Prince, a spoken story), Shen2019Deep, Wen2018Neural, Chang2019Bold5000, StLaurent2025Cneuromod.
  - extended adds Hanke2016StudyForrest (ds000113), Chopra2024Transdiagnostic (ds005237) and Poldrack2016Phenome (ds000030).
  - It also adds an explicit list of 46 OpenNeuro IDs: Ds000003 … Ds007857. **ds002345 is not on it.**
- None of these name Narratives, Nastase, ds002345, prettymouth, merlin or pieman:
  - a grep of every universal_brain config;
  - a grep of every neuralfetch study class;
  - a grep of neuraltrain and neuralbench.
  - The only "nastase" string on disk is a synthetic timing scenario in `neuralset/test_segment_benchmark.py`. It is a unit test, not training data.
- Stimulus stream: the checkpoint's feature specs carry `stim_time_positions` (a fused stimulus stream). The only spoken-story fMRI study in pretraining is Li2022Petit, which does have a stimulus stream (aligned text + audio features). No Narratives stimulus is in it. In any case, our encoder calls feed fMRI only, with no stimulus input.

## Residual caveats
- I can't prove that the released YAML equals the exact training run. The checkpoint's own config.json stores no study list.
- The same *kind* of data (people listening to spoken stories in fMRI: Le Petit Prince) was in pretraining. So UBM has seen story-listening BOLD, just not these people or stories. That is a fair "in-domain" advantage, not leakage.
- Narratives stories never appear in NeuralBench's fMRI holdouts either, so there is no test-set overlap through that route.
