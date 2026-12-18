# A1 verdict: how pretraining overlap affects the two positive results

**P-B fMRI task decoding: no overlap.** All of the evidence comes from AOMIC PIOP1 (ds002785) and PIOP2 (ds002790). Neither is in UBM's released configs (universal-brain@8bb91c7 = pip 0.1.1, `configs/fmri.yaml`). Neither is in NeuralBench's full list of the 526 studies in UBM pretraining (`neuralbench/plots/_models.py` L437-557). Neither is a NeuralBench dataset. So 0% of the P-B evidence rests on recordings the model saw. A reviewer can still ask about task-fMRI familiarity in general: UBM pretrained on about 6.5k h of fMRI, including UCLA CNP, StudyForrest, TCP and 46 other OpenNeuro datasets. That's a generalisation question, not leakage. F2's design (ds000009, ds001242, ds001748, all absent from the list, native fsLR CIFTI) is already the clean replication. The only addition I'd make is to state this audit in its write-up.

**Label-free EEG retrieval: the confirming evidence is clean, the discovery stage is partly contaminated.**
- **S2** (the STRONG confirmation): BOAS ds005555, Surrey ds005207, Arizona ds003478. None is in pretraining, so 0% of S2's evidence rests on seen data.
- **W6** (the discovery, NULL by rule):
  - It chose and froze the UBM* readout on HMC. HMC **is** in pretraining: eeg.yaml L106, Alvarez2022Haaglanden. It's only a NeuralBench secondary dataset, so every night went in with nothing held out.
  - Its two passing labs, ds007181 and ds004148, are clean.
  - Its motor-imagery arm, ds004362 (EEGMMI = Schalk2004Bci2000), is in pretraining, but it was at chance anyway.
  - Its cross-lab HMC↔ds007181 numbers involve a seen dataset.
- So the contamination touches the choice of readout and the cross-lab side result, not the confirming labs. A readout tuned on seen data and then frozen can't inflate scores on unseen labs. If anything, it biases against them.
- **Running sessions:** S3 and S4 include HMC as one of their labs. Their HMC numbers should be reported as "seen in pretraining" and left out of any generalisation claim, or the verdict recomputed without HMC.
- **A clean replication needs:**
  - only absent labs: BOAS, Surrey, ds007181, EESM19 ds005185, EESM17 ds004348, ds006695;
  - for rest: ds004148, ds003478, ds005305, ds007823, plus ds005385, which NeuralBench names as a primary left out of pretraining;
  - the readout re-frozen on one of those labs instead of HMC;
  - ideally one "named" left-out set, such as Sleep-EDF via a mirror the project owner approves, since physionet.org is blocked.

**Side correction for W6 heard-speech:** both its datasets were seen whole, with their speech stimulus streams. ds004408 is Broderick2018 (eeg.yaml L58). ds004718 is Momenian2024PetitEeg (eeg.yaml L59), only a NeuralBench secondary, so its block 3 is **not** held out. I confirmed this by running UBM's own `neuralbench_test_steps`.
