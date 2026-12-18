# Dinner version

Last time, Meta's brain model (UBM) seemed to help sleep scoring only a little, and the help vanished once we added the eye and chin-muscle channels a sleep lab records. That suggested UBM was mostly spotting eye movements and muscle tone in the brain signal. If so, it should shine on a sleep headband, which records one or two forehead channels and no eye or muscle channels at all.

So I took two sleep labs' recordings (78 people) and threw away everything except one frontal EEG channel. Then I asked whether UBM adds anything to a strong set of hand-built sleep features: spindles, slow waves, band powers and so on. Both sides got the same view of the neighbouring 30-second epochs.

**It didn't.**
- **One channel:** in the bigger lab, adding UBM made scoring slightly *worse* (−0.03 kappa); in the smaller lab it changed nothing (+0.001).
- **Full sleep-lab setup:** UBM helped a little (+0.01 and +0.06).
- **A real consumer-style headband** (60 people): nothing (+0.002).

So the idea had it backwards. UBM is a bit more useful with more channels, not fewer.

UBM isn't empty. Its real weights always beat a scrambled copy of itself, and on the headband it matched the hand-built features on its own. But on one channel it says the same things the hand-built features already say, in 3,840 numbers instead of 41.

Not worth another round.
