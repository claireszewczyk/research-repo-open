# Verdict

**NULL.** The pooled gain from adding frozen UBM-base to the strong baseline is +0.028 kappa, which matches every earlier estimate. But the labs disagree, so the result isn't confirmed. The baseline is handcrafted sleep features, raw plus per-night z-scored, each with ±2-epoch context.

I tested five labs, each within lab with people held out: 188 nights from BOAS, ZAN (ds007181), HMC, Surrey and EESM19. The random-effects CI is −0.013 to +0.070 (Hartung–Knapp; DL-z −0.002 to +0.058), and heterogeneity is large (I² 66%). The gain is clear in Surrey (+0.063) and HMC (+0.054). In BOAS it is +0.037, but that is mostly two people whose baseline had collapsed. It is absent in EESM19 (+0.003) and ZAN (−0.013).

Two pre-registered kill tests would also fire:
- **Scrambled weights.** Learned weights beat scrambled ones by only +0.018 (CI −0.012 to +0.049), because scrambled weights alone add +0.02 in Surrey and HMC.
- **A tuned gradient-boosted model.** On the same handcrafted features, it gains +0.064 by itself, more than twice UBM's contribution, and UBM adds just +0.008 on top of it.

The gain isn't N3, isn't EOG/EMG, isn't time of night, and isn't one lab. Where it exists it is spread over wake, N1 and N2. Per-night z-scoring of UBM (UBMz) slightly hurt (−0.013), and base was no better than small.

The data can't call the gain zero either: the 90% CI reaches +0.06, and power at +0.015 was only about 0.35.

**Another round?** No. Another five-lab confirmation would need about three times the labs to settle a lab-dependent +0.03, and a better-tuned handcrafted model already beats it. The only lead worth a cheap exploratory look, on these cached features, is that UBM's biggest wins come on nights where the handcrafted features break down.
