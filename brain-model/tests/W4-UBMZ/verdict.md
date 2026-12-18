# Verdict

**NULL.** The W4 post-hoc lead, that z-scoring UBM embeddings per night helps sleep staging, did not replicate on new data. In a pre-registered, night-held-out test in two new adult PSG labs, adding UBMz-base to level-free handcrafted features (HANDz) changed 5-stage kappa by **−0.007 in ds007181** (59 nights; CI −0.022 to +0.007) and **+0.035 in Surrey ds005207** (19 nights; CI +0.014 to +0.060, Holm p = 0.001). Surrey's gain sat at p = 0.060 against the pre-registered 200-rep shuffled-label null, which is just short. The primary required both labs, so it fails in either case. What did hold up:

- z-scoring helps UBM itself in both labs (UBMz alone beats raw UBM by +0.016 and +0.039).
- Scrambled weights never get the gain (PERMz below HANDz by about 0.05).
- The feared stage-mix leak is not the explanation: the first-hour z-score kill did not fire. But first-hour statistics cost every arm 0.10–0.14 kappa, so that variant is not usable in practice.
- The gain disappears once ordinary EOG/EMG features are added (−0.037 and +0.019 n.s.).

In ds007181, UBM, raw or z-scored, adds nothing on top of HANDz at all. Across labs, UBMz repairs most of raw UBM's damage but still loses to HANDz alone.

**Another round?** No. UBMz is not a general add-on; at most it is a lab-dependent gain that eye and muscle channels already cover. One thing should carry forward as a default rather than a round: whenever UBM embeddings are used, z-score them per night with label-free whole-night statistics. Don't use the label-balanced sample W4 used, which inflates every z-scored arm by about 0.01–0.02.
