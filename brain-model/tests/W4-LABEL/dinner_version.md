# Dinner version

Foundation models are supposed to shine when you have hardly any labelled examples. So we asked: if you only have sleep, eyes-open or imagined-movement recordings labelled for one, two or four people, does Meta's brain model help more than it does when you have dozens?

It doesn't. With a handful of people it adds nothing, and for imagined movement it slightly hurts. It only starts paying off once you have 30 to 70 labelled people. The reason is mundane: bolting hundreds of extra numbers onto a small training set costs about as much as the model's knowledge gives back. Random numbers of the same size cost even more.

The thing that did matter with tiny training sets was boring: rescaling each person's features to their own average. That alone was worth far more than the brain model. One loose end, found after the fact, is that applying the same per-person rescaling to the brain model's output helped sleep scoring. It needs its own proper test before anyone believes it.
