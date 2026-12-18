# Verdict

**NULL.** The preregistered stack scored Δκ = −0.042 [−0.074, −0.010] against tuned GBM-HAND across 4 labs. The stack is the adversarial attention head on frozen UBM-base tokens, combined with GBM-HAND by a learned stacker. It lost in every lab (Holm p = 1.0), so the primary failed in the wrong direction. Two findings shape how to read that.

First, most of the loss belongs to the stacker I preregistered, not to UBM. A balanced-class LR stacker loses 0.036 even when it stacks GBM with nothing else. With fairer combiners, UBM adds +0.000 [−0.023, +0.024] (unbalanced stacker) or −0.006 [−0.042, +0.030] (equal-weight average), and it cannot be told apart from the same head on permuted weights. These combiner numbers are post-hoc and exploratory.

Second, the gradient-reversal adversary was inert. Lab ID from the head's representation was 0.878 without it and 0.877 with it, so "lab-blind" was never achieved. This run tested a trained attention readout, not a lab-blind one.

On its own, the UBM head beats PERM by about 0.10 κ (0.506 vs 0.393), but it stays below the HAND-MLP (0.607). The label null passes (p = 0.01). Together with W3 (−0.007) and W4 (null), this is a third independent null for "UBM-base tokens add cross-lab sleep-staging information beyond hand-crafted features".

**Another round?** No, not on this line. Only one narrow follow-up could change the conclusion: a stronger adversary checked to actually cut lab ID, scored with the equal-weight combiner. With the non-adversarial head already at +0.005, I'd put its odds of clearing +0.02 κ below 10%, so I would not prioritise it.
