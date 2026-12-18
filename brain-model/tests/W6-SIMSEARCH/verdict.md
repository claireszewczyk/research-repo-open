NULL (by the pre-registered rule), but the closest thing to a hit this project has produced. With no training at all,
other-subject nearest-neighbour retrieval in frozen UBM-base space (per-channel pooled, z-scored per recording, chosen on HMC sleep and
then frozen) matched brain state more often than the best label-free handcrafted features. On ds007181 sleep the macro precision@5 was
0.628 vs 0.565 (Δ +0.063, CI +0.048 to +0.080). On ds004148 eyes closed/open it was 0.950 vs 0.904 (Δ +0.046, CI +0.028 to +0.066).
Both had Holm p = 0.02, were 0.12–0.33 above scrambled weights, and survived CSLS and mutual-NN re-scoring. Motor imagery was at chance
for everyone, and the 4-way cognitive-state set gave a non-significant +0.014. Those 2 of 4 passes were then removed by the
pre-registered amplitude kill test, so the mechanical call is NULL (0 of 4 after kills; 3 needed). Post hoc, that kill test was
mis-specified: it residualised only UBM on amplitude. With both sides residualised, UBM still leads by +0.053 to +0.065. Cross-lab sleep
retrieval (HMC ↔ ds007181) also favoured UBM: +0.073 and +0.037, with bootstrap CIs above zero. The main unresolved danger is that
most of the sleep gain comes from Wake epochs, where artifact texture could be what UBM recognises. **Deserves another round: yes.** Run
a pre-registered confirmation with a symmetric amplitude control, an artifact twin and non-Wake stages, on new labs.
