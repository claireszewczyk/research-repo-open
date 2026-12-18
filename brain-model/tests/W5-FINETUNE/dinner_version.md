# The dinner version

We have a big AI model of brain waves from Meta. In every earlier test we left it untouched and just read what
it says about sleep. It knew real things about sleep, but nothing a sleep expert's hand-built measurements didn't
already capture, especially once the recordings came from a different sleep lab.

People kept saying: you never actually trained it on sleep. So this time we did, lightly. We retrained the top
layer of the smallest versions, on a normal laptop-class computer, using sleep recordings from four labs in four
countries. Then we tested on a lab the model had never seen.

Training helped the model itself. It got a bit better at sleep stages, and it clearly beat two "boring"
look-alikes: the same model starting from scrambled settings, and a small network trained from scratch. So its
earlier training on brain data does matter.

But the real question was whether it helps the expert's measurements, and it doesn't. Combined with them, it
scored 0.655 against the expert measurements' 0.647 alone, and that small edge came almost entirely from one
lab. That lab was also the only one that showed a gain last time. The retrained model still recognises which lab
a recording came from just as easily as before.

Bottom line: retraining the top of the model didn't change the story. For telling sleep stages apart in a new
lab, the expert's hand-built measurements still do the job, and the AI adds nothing we can measure.
