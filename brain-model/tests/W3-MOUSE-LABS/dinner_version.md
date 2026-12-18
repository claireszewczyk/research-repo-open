# The dinner version

Labs score mouse sleep (awake, deep sleep, dreaming sleep) from two wires: one on the skull for brain waves, one in the neck muscle. We asked whether Meta's brain model, trained on human brain waves, helps a simple, standard mouse sleep-scoring recipe when the model is trained on mice from four labs and tested on mice from a fifth lab it has never seen. We used 92 mice from 5 labs.

At first it looked like a big win. Adding the brain model lifted the agreement score from 0.48 to 0.75 (1.0 is perfect). That is ten times bigger than anything this project has seen, and that was the warning sign.

The win came from one lab. The labs' amplifiers record at very different volumes. The simple recipe included "how loud is the signal", so on the one lab with very quiet recordings it fell apart (score 0.03), and the brain model, which ignores loudness, papered over the hole. When we simply measured loudness relative to each recording instead, the simple recipe scored 0.73 on its own. Adding the brain model then made it *worse*, not better (0.60). A more flexible version of the simple recipe also got worse when the brain model was added.

Inside a single lab the brain model does help a little (about +0.02 to +0.03, and about +0.06 when there is no muscle wire). That matches what earlier checks found. It just doesn't carry over to a new lab. The model's features also recognise which lab a recording came from almost as well as the loudness features do.

So the answer to "does the brain model add to the standard recipe when you move to a new lab?" is no. The big number was the recipe breaking, not the model helping. The model's small within-lab help is real but local.
