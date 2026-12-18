# Premortem: it's tomorrow and #77 failed. Why?

Ranked by how likely I think each is. Every row has a kill test in the pre-registration, apart from #5, which is a stop rule.

| Rank | Failure | Why it's likely | Kill test |
|---|---|---|---|
| 1 | **HAND wins.** High-gamma (65-175 Hz) and beta desynchronisation separate movement from rest better than UBM, which only sees up to ~90 Hz after resampling to 200 Hz. | Every wave-1 run died this way. HG is the best-known ECoG movement marker and UBM can't see most of it. | T3/T4 (UBM vs HAND, UBM+HAND vs HAND), plus BETA-only and HG-only probes (K4) |
| 2 | **It's the run, not the movement.** Macaque rest is a separate run, usually recorded first in the session, and the monkey is idle rather than working for food. Any detector learns "task run vs rest run". | The design confounds label with run, time of day and attention. | K1 within-run (movement vs inter-trial windows of the same run), and K3 rest-before-task order |
| 3 | **It's chewing and EMG.** Reaching for food means the monkey eats, and the wireless implant picks up muscle. | No accelerometer exists (EXT01 is flat), so there's no direct motion gate. | K2a EMG-band (150-300 Hz) gate, K2b EMG-matched windows |
| 4 | **The human side is too weak or too different.** Keypresses in sEEG (few contacts on hand cortex) and 1-s-rounded finger-tap markers in children give a noisy movement label. The probe learns subject or centre quirks (e.g. ds004770 rest is a separate recording). | sEEG coverage of hand cortex is sparse. The WSU marker resolution is 1 s. | Gate S1 (human leave-one-subject-out UBM ≥ 0.70); the second-dataset test (each centre alone) |
| 5 | **Montage mapping carries it.** The grid-to-10-20 slot choice is arbitrary and one mapping happens to work. | Positions feed the encoder directly. | K5, 20 random remaps |
| (6) | Pipeline bugs: window misalignment, unit errors, a PERM that isn't scrambled | Always possible | Synthetic dry run, PERM checked for different outputs, a label-count sanity table |
