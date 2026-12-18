# Verdict

**NULL.** Frozen UBM features don't help predict lane departures in long simulated drives once a
fatigue expert's handcrafted features are in the model. With 22 drivers each held out whole, the
handcrafted set scored 0.845 AUC and adding UBM-small lowered it to 0.833 (−0.012, CI −0.028 to
+0.001). The bigger base encoder did the same (−0.011), the sleep probe's N1 score added nothing
(+0.001), and scrambled-weight encoders lost about as much as the real ones. Neither result passed
the Holm-corrected test, the shuffled-label null put the UBM gain at p 0.74, and the second dataset
(20 Calibration drives from other people) showed no gain either (+0.000). The reason is mostly in the
task. In this simulator 99.7% of departures follow a lateral push the driver didn't correct, so the
timing of the push alone scores 0.843, and drowsiness has little left to explain. UBM did find
something in the EEG that blink, alpha and theta features miss (+0.07 AUC over eye and EEG features
alone, beating its scrambled twin, and +0.05 on the second dataset), but it's spread over the whole
30 s and adds nothing once the push timing is known, so it looks like the brain and muscle response to
the push. **Another round?** No. This dataset can't separate drowsy drifting from failed corrections,
because almost no departure happens without a push.
