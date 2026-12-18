# Dinner version

We asked whether Meta's brain-wave AI, which was trained only on human EEG, can tell the three kinds of killer whale apart by their calls. The three kinds are the fish-eating residents, the mammal-hunting transients and the offshore whales. We turned each call into 16 wiggly lines, one per pitch band, and fed them in as if they were brain waves.

It does a bit better than a coin flip, and a bit better than the same AI with its knowledge scrambled. But the tools whale scientists already use (pitch tracks, call length, MFCCs) do better. A cheat sheet of just three numbers, "how long is the call and how high is it", does about as well as the brain model. Some of what looked like whale differences turned out to be recorder differences.

We also tried a resident-call detector on a different hydrophone network. The test data had a trap: most "no whale" clips came from different hydrophones than the "resident" clips. Any detector could look good just by recognising the hydrophone, so we can't learn anything from that part.

Bottom line: no sign the brain model hears anything about orcas that ordinary audio features miss. Killed, and not worth another round.
