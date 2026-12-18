# The dinner version

Meta released a big "brain model" that turns brain recordings into numbers a computer can learn from. Earlier, on one sleep study, adding its numbers to the classic hand-made sleep measurements that experts use helped a computer score sleep stages a little better.

This time I asked the fair question: does that still work when the computer is tested on a sleep lab it has never seen? I took 329 nights of sleep recordings from four labs in Spain, the Netherlands, China and England. I trained on three labs and tested on the fourth, round-robin.

It didn't hold up. The expert measurements alone scored a bit *better* than expert measurements plus the brain model. The brain model only helped inside a single lab. As soon as the lab changed, the help vanished, and it slightly got in the way. The likely reason: the model's numbers are very good at telling which lab a recording came from (about 9 times in 10), so a lot of what it "knows" is each lab's equipment and habits rather than sleep itself. A bigger version of the model behaved the same way. Scientists studying mice found exactly the same thing in a parallel test.

Bottom line: for scoring sleep in a new place, the decades-old expert measurements are still as good or better. I wouldn't spend another round on this approach without changing how the model is used.
