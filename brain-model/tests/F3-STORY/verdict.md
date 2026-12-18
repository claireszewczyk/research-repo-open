WEAK. Frozen UBM-fMRI embeddings (small encoder, readout "time" chosen on story 1 and then frozen) beat the best handcrafted parcel features at finding the same 20-s story moment in another single person's brain, with no training:
- prettymouth: top-5 0.335 vs 0.209 (+0.126, CI 0.117 to 0.137, 40/40 people);
- merlin: 0.209 vs 0.105 (+0.103, CI 0.095 to 0.112, 36/36 people);
- both pass Holm and the time-shift null.

No kill test fired:
- shuffled weights: +0.198 / +0.122;
- auditory cortex removed: +0.142;
- motion, its derivative and global signal regressed out and re-embedded: +0.091 (the kill line was +0.03);
- edge windows dropped: +0.133 / +0.108;
- people: positive in 100%, with no leave-one-out sign flip.

UBM did not beat handcrafted features when matching against the average of the other people (−0.014 and −0.019, both fail), so the verdict is WEAK, not STRONG.

An exploratory check, logged before it was run and not part of the verdict, shrinks the claim further. Handcrafted parcels weighted by inter-subject correlation from the other story close most of UBM's pairwise lead on prettymouth (+0.02 to +0.04 left) and part of it on merlin (+0.07 left), and they beat UBM by 0.10 to 0.14 in the averaged setup. The honest reading is that UBM helps clean up one noisy person's window, mostly by weighting the right areas. It doesn't reveal story content that parcels miss.

Narratives was not in UBM's pretraining.
