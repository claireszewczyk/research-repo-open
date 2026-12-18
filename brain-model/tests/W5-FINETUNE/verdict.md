**NULL.** Lightly fine-tuning UBM-tiny (its last transformer block, final norm and a linear head; 444k
trainable parameters, 3 seeds) on sleep staging made the encoder better on its own: +0.027 κ over the frozen
encoder across labs, +0.12 over the same fine-tuning from scrambled (PERM) weights and +0.05 over a scratch CNN
of matched size, both twins beaten after Holm. But it still doesn't add to an expert baseline in a lab it has
never seen. Pre-registered primary, leave-one-lab-out over 4 labs (112 nights, 8,171 stage-stratified epochs):
fine-tuned UBM stacked on a tuned GBM over HAND+HANDz gives κ 0.655 vs GBM alone 0.647. That's Δ +0.007 with a
random-effects HKSJ 95% CI of −0.015 to +0.029, Holm p 0.20. The gain is positive in 2 of 4 labs and falls to
+0.001 without HMC, the same lab, and again mostly its 128-Hz-filter half, that carried the only gain in W3.
On top of HAND, fine-tuning adds +0.004 over what the frozen encoder already adds. N1 and REM F1 don't move.
The fine-tuned features identify the lab exactly as well as frozen ones (0.84 vs HAND 0.75). Within a lab
(secondary), the stack gains +0.011, but a frozen-UBM stack gains +0.007 and a scratch-CNN stack +0.006, so
that is mostly ensembling with a second model. Encoder size (secondary): xtiny +0.006, tiny +0.007, small
+0.014 (one seed, CI −0.006 to +0.033, no twins), but frozen small already gets most of that, and fine-tuning
small adds about +0.005 over it. Fine-tuning was the last lever on this question, and it doesn't
change the answer: UBM's sleep information is real, but on these labs and at this scale it's redundant with
handcrafted features across labs. **Another round? No.** Not on this question with these small encoders and four
labs. The only thing that could move it is many more labs (NSRR cohorts, which need registration and a data-use
agreement) or full fine-tuning of base on a GPU, and neither fits the $0 CPU rules.
