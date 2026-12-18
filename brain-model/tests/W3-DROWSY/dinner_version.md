# Dinner version

We asked whether Meta's brain model could tell, from 30 seconds of brainwaves, that a driver in a
long simulated drive was about to drift out of their lane, better than the usual fatigue signs like
blinking and slow brain rhythms.

It couldn't. Adding the brain model to the usual signs made the prediction very slightly worse, and
a scrambled copy of the model did just as well. The same held on a second set of drivers.

The bigger lesson is about the test itself. In this driving simulator the car gets shoved sideways
every so often, and almost every lane departure came right after a shove the driver didn't fix in
time. Knowing when the shoves happened predicts departures almost perfectly, so there's very little
room left for drowsiness to explain anything. The brain model did notice something in the brainwaves
before departures, but it seems to be the brain reacting to the shove, which the shove's timestamp
already tells you.

So it's a clean null, and the study design rather than the model is the main reason. We wouldn't run
it again on this data.
