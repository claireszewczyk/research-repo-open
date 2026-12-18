# Dinner version

I wanted to know whether Meta's brain model helps most with sleep EEG that looks unusual, like babies or people over 65. The idea was that hand-tuned sleep features are built around young adults, so a model trained on lots of varied EEG might pick up what they miss.

I couldn't test babies, because there's no public, properly licensed baby sleep data with expert stage labels that I could reach. For older adults I found two groups, 22 people in one lab and 12 in another. In both, adding the model to good handcrafted features made sleep staging a bit more accurate, and the usual checks (scrambled model, signal size, eye and muscle signals, time of night, one odd person) didn't explain it away.

But it helped young adults in the same labs about as much. In one lab, half of the older-adult gain came from deep sleep in two people, and that was partly a side effect of how I normalised the hand features. So the model's small sleep advantage is real, and it isn't bigger at the edges of life.
