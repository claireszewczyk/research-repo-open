# Dinner version

We'd only ever tested Meta's brain model on EEG. It also reads MEG, the magnetic version, with many more sensors. So we asked whether it helps on MEG.

We gave it two classic MEG tasks: telling faces from scrambled faces, and spotting the odd shape out in a stream of shapes. We compared it with a strong hand-built toolkit a MEG researcher would use, always testing on people the system had never seen.

The answer is the same as for EEG. The model does pick up real brain signal (it clearly beats a scrambled copy of itself). But the hand-built features already have that information and more. On faces they scored 0.80 against the model's 0.68, and adding the model on top changed nothing (−0.002). On the odd-shape task everything was barely above chance, and the model's small extra (+0.008) didn't clear the bar we set in advance. It also looks partly explained by every volunteer having seen the same sequence.

And this was the model's best case: it had already seen these exact recordings during training, just without the answers.
