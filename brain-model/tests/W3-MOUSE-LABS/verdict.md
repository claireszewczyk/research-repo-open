# Verdict

**KILLED.** Trained on mice from four labs and tested on mice from a fifth, frozen UBM does not add to a fair handcrafted sleep-scoring set for 3-state mouse sleep. The pre-registered headline looks like a huge hit: UBM+HAND beats HAND by +0.261 kappa (Holm p = 0.0015, 92 mice), beats its scrambled-weight twin by +0.247, clears the 200-rep shuffled-label null (p = 0.005), and stays positive at all 8 made-up electrode positions. The mechanical rule calls it WEAK, failing only because the gain disappears when the best lab is dropped (+0.011, CI −0.010 to +0.029). I am overriding that to KILLED because the pre-registered boring twin T3 (lab gain calibration) explains it fully:
- The gain sits almost entirely in lab_3 (+0.73), where the pre-registered HAND's raw-amplitude features collapse to kappa 0.03 on that lab's quiet recordings.
- With those same features z-scored per recording (HANDz, a pre-registered secondary), HAND alone scores 0.728 and **adding UBM lowers it to 0.600 (−0.128, CI −0.174 to −0.087)**.
- With a tuned gradient-boosted HAND, adding UBM also lowers kappa (−0.056).
- The gain swings by 0.15 across made-up positions.
- UBM's features identify the lab at 0.81 balanced accuracy (scrambled twin 0.40).

Exploratory follow-ups show what is real. Within a lab, UBM adds +0.020 to +0.031 (with EMG) and +0.062 (EEG only), and beats its scrambled twin, matching the CHECK scorecard. Across labs, with UBM also normalised per recording, it adds −0.016 (with EMG) and +0.003 (EEG only). The second dataset (16 rats, movement-proxy labels, mouse-trained) is directionally positive but not significant (+0.025 AUC, p = 0.07) and no better than the scrambled twin. So UBM's extra sleep information is local to a lab and does not transfer. The headline number was HAND breaking, not UBM helping.

**Another round?** No, not for this question. The only follow-up worth a small run is a site-robust readout check: a per-lab-normalised or domain-adversarial probe on these same cached embeddings, about 1 hour of CPU. Run it only if the wave-3 cross-lab human sleep session finds the same within-lab-only pattern.
