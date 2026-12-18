# Dinner version

We asked whether Meta's brain model thinks mathematical chaos looks like an epileptic seizure. Seizures are rhythmic and look a bit "deterministic," and chaotic equations like the Lorenz attractor are deterministic too. So if the model has learned something deeper than the frequency content of brain waves, it might file chaos next to seizures.

First we taught a simple readout on top of the model to spot seizures in real brain recordings from epilepsy surgery patients at five hospitals. It did well on patients it had never seen, about as well as the hand-built features a signal engineer would use, and better at one hospital.

Then we fed it chaos, the digits of pi, random numbers and pink noise, along with a "scrambled" twin of each signal that keeps exactly the same frequency content but destroys the chaotic structure. The model gave chaos and its scrambled twin the same seizure score. The hand-built features told them apart easily. Which synthetic signal looked most seizure-like depended on which hospital trained the readout, and a version of the model with shuffled weights produced the same rankings.

So the answer is no. For this question the model reads the frequency content and not much else. Scrambling real seizure recordings the same way only cost it about 3% of its seizure-spotting accuracy.
