# Dinner version

Several earlier runs kept finding the same small thing. When you add Meta's brain model to good handcrafted sleep features, sleep-stage scoring gets about 3% better (in kappa) within one lab. This time I tried to nail that down properly. I wrote down the rules first, then tested 188 people's nights from five sleep labs in Spain, China, the Netherlands, the UK and Denmark.

The average came out the same, about +0.03, but the labs didn't agree. Two labs (the UK and the Netherlands) showed a clear gain. One (Spain) showed a gain that came almost entirely from two people whose nights the handcrafted features had badly mis-scored. Two (China and Denmark) showed nothing. With that much disagreement, five labs can't tell "a small real gain" from "no gain".

Two checks also went against it. A scrambled copy of the model, with no learned knowledge, picked up part of the same gain. And simply using a better-tuned classifier on the handcrafted features gained twice as much as adding the brain model did.

So it's not our first solid positive. The brain model seems to help most when the ordinary features break down on an unusual night, but it isn't a reliable improvement in general.
