# Dinner version

We've spent 43 tests on the EEG side of Meta's brain model. It kept tying with simple handcrafted features. This was the first time we tried its fMRI side.

The question: show it 20 seconds of someone's brain scan, a person it has never seen, and ask which of four tasks they were doing. Resting, a memory task, matching faces, and so on.

The standard approach, averaging activity in 379 brain regions and looking at how they move together, got it right about 6 times in 10 (chance is 2.5 in 10). Adding the model's features pushed that to about 7 in 10, in both of the two datasets we tried. The same network with its weights scrambled added nothing, so it's what it learned from other brains that helps. Head movement, the scanner's global drift and where in the scan the window fell don't explain it. It still helps when you only have 2 to 8 people to train on.

That's a much bigger jump than anything we saw on the EEG side, where the best gains were a few hundredths. The scores aren't measured the same way, but the gap is large.

The catch: both datasets come from the same Dutch lab and scanner. Each task was its own scan, so something about the scans themselves could in principle give the answer away. And our handcrafted baseline mostly summarised each 20-second window instead of following it moment to moment, which is exactly what the model does. So it's the first result worth chasing, not yet a settled one.
