# Dinner version

We asked whether an AI model of the human brain, shown only people's brain signals while they press buttons or tap a screen, could tell when a monkey is moving its hand. No monkey examples were used for training.

It couldn't. It hardly learned the job on people in the first place. On the monkeys it did no better than the same model with its weights shuffled into nonsense, and far worse than the simple measures an engineer would use.

The twist is that those simple measures look great (about 80% right), but mostly for the wrong reason. After each reach or press the monkey eats or drinks its reward, and the chewing muscles light up the electrodes. Watch only the "high-frequency" signal and you'd think you were reading movement when you're really reading lunch. The one number that really tracks movement is the old textbook one, a dip in the brain's beta rhythm. It beat everything, AI included.

Verdict: NULL. Not worth another round unless someone puts a proper human hand-movement ECoG dataset where we can reach it.
