# Dinner version

Last time, one trick looked promising: take the AI brain model's summary of each 30-second chunk of sleep, and rescale it for each person before guessing their sleep stage. It looked like it beat simple hand-made measurements. But we found it after the fact, on one dataset, so we tested it properly. We wrote down the rules first and tried it on two new sleep labs.

It didn't hold. In the bigger lab (59 nights) the trick did nothing at all. In the smaller lab (19 nights) it helped a bit, but not clearly more than luck could. So the answer is no, at least not as a general thing.

Two side lessons. Rescaling does make the AI model's own output better, and the scrambled copy of the model never gets the benefit, so the model is learning something real. But what it adds overlaps with what the eye and chin sensors on a normal sleep recording already tell you. Simple measurements plus those sensors stay the thing to beat.
