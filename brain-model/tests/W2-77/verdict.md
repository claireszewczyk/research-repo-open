# Verdict

**NULL.**
- **The human side.** A probe on frozen UBM features barely learns movement vs rest from human intracranial recordings. Two centres were used (OHSU sEEG keypresses, WSU ECoG finger taps), and held-out-subject AUC was 0.59 against a pre-registered bar of 0.70.
- **The macaque.** Applied zero-shot to 29 days of wireless ECoG from two macaques, it scores 0.587. That doesn't beat a shuffled-label null (p = 0.31), scrambled weights (PERM 0.615) or an expert handcrafted set (HAND 0.813; UBM − HAND = −0.23, 95% CI [−0.31, −0.15]). Adding UBM to HAND makes it worse.
- **Second dataset and kill tests.** It doesn't replicate: OHSU-only reads the monkey backwards at 0.41. It also fails every kill test: within-run 0.40, EMG-matched 0.51.
- **The dangerous by-product.** The handcrafted "win" is itself mostly an artefact: the monkeys' reward-eating after each movement carries far more high-gamma and EMG-band power than the movement does.
- **The only marker that behaves like movement.** A single beta-desynchronisation number does (0.92 across runs, 0.58-0.64 within runs). No foundation model is needed for that.
- **What was missing.** Neither human set has reach or grasp labels, and the macaque set has no accelerometer.

**Another round?** No, not for #77 as posed. The only version worth running would need a human motor-mapping ECoG set with clean within-run rest, such as Miller's motor-basic or Utrecht's grasp data. Neither is on OpenNeuro's S3.
